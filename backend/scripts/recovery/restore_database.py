"""Database Restore Script for HODOS Marketing.

Restores database from backup with validation and rollback capability.
Supports both PostgreSQL and SQLite database restoration.
"""

import argparse
import asyncio
import logging
import sys
from pathlib import Path
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.config import settings
from core.database import db_manager
from core.disaster_recovery import disaster_recovery

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("/var/log/hodos/recovery.log", mode="a"),
    ],
)
logger = logging.getLogger(__name__)


class DatabaseRestoreError(Exception):
    """Custom exception for database restore errors."""


async def validate_backup(backup_id: str) -> bool:
    """Validate backup integrity before restoration.

    Args:
        backup_id: ID of the backup to validate

    Returns:
        True if backup is valid, False otherwise

    """
    try:
        logger.info(f"Validating backup: {backup_id}")

        # List available backups
        backups = await disaster_recovery.list_backups("database")

        # Find the specified backup
        backup_metadata = None
        for backup in backups:
            if backup.backup_id == backup_id:
                backup_metadata = backup
                break

        if not backup_metadata:
            logger.error(f"Backup not found: {backup_id}")
            return False

        if backup_metadata.status != "completed":
            logger.error(f"Backup is not in completed status: {backup_metadata.status}")
            return False

        # Check if backup files exist
        backup_path = disaster_recovery.backup_path
        backup_file = backup_path / f"{backup_id}.bak"
        metadata_file = backup_path / f"{backup_id}.metadata.json"

        if not backup_file.exists():
            logger.error(f"Backup file not found: {backup_file}")
            return False

        if not metadata_file.exists():
            logger.error(f"Metadata file not found: {metadata_file}")
            return False

        # Verify file integrity (size check)
        actual_size = backup_file.stat().st_size
        if actual_size != backup_metadata.size_bytes:
            logger.error(
                f"Backup file size mismatch: expected {backup_metadata.size_bytes}, got {actual_size}",
            )
            return False

        logger.info(f"Backup validation successful: {backup_id}")
        return True

    except Exception as e:
        logger.error(f"Backup validation failed: {e}")
        return False


async def create_pre_restore_backup(suffix: str = "pre_restore") -> str | None:
    """Create backup before restoration for rollback purposes.

    Args:
        suffix: Suffix to add to backup ID

    Returns:
        Backup ID if successful, None otherwise

    """
    try:
        logger.info("Creating pre-restore backup for rollback capability")

        # Create backup with current timestamp
        backup_metadata = await disaster_recovery.create_database_backup()
        backup_id = backup_metadata.backup_id

        # Rename backup to include suffix
        backup_path = disaster_recovery.backup_path
        old_backup_file = backup_path / f"{backup_id}.bak"
        old_metadata_file = backup_path / f"{backup_id}.metadata.json"

        new_backup_id = f"{backup_id}_{suffix}"
        new_backup_file = backup_path / f"{new_backup_id}.bak"
        new_metadata_file = backup_path / f"{new_backup_id}.metadata.json"

        # Rename files
        old_backup_file.rename(new_backup_file)
        old_metadata_file.rename(new_metadata_file)

        # Update metadata
        backup_metadata.backup_id = new_backup_id
        await disaster_recovery._save_backup_metadata(backup_metadata)

        logger.info(f"Pre-restore backup created: {new_backup_id}")
        return new_backup_id

    except Exception as e:
        logger.error(f"Failed to create pre-restore backup: {e}")
        return None


async def test_database_connection() -> bool:
    """Test database connection after restoration.

    Returns:
        True if connection is successful, False otherwise

    """
    try:
        logger.info("Testing database connection")

        # Initialize database manager
        await db_manager.initialize()

        # Test connection
        is_healthy = await db_manager.health_check()

        if is_healthy:
            logger.info("Database connection test successful")
        else:
            logger.error("Database connection test failed")

        return is_healthy

    except Exception as e:
        logger.error(f"Database connection test failed: {e}")
        return False


async def validate_restored_data() -> bool:
    """Validate restored data integrity.

    Returns:
        True if validation passes, False otherwise

    """
    try:
        logger.info("Validating restored data")

        async with db_manager.get_session() as session:
            from sqlalchemy import text

            # Test basic functionality
            result = await session.execute(
                text("SELECT COUNT(*) FROM information_schema.tables"),
            )
            table_count = result.scalar()

            if table_count == 0:
                logger.error("No tables found in restored database")
                return False

            logger.info(f"Found {table_count} tables in restored database")

            # Add more specific validation checks here based on your schema
            # For example, check critical tables exist and have data

            logger.info("Data validation successful")
            return True

    except Exception as e:
        logger.error(f"Data validation failed: {e}")
        return False


async def restore_database(
    backup_id: str,
    target_database: str | None = None,
    validate_data: bool = True,
    create_rollback_backup: bool = True,
) -> bool:
    """Restore database from backup with full validation.

    Args:
        backup_id: ID of the backup to restore
        target_database: Target database URL (optional)
        validate_data: Whether to validate data after restoration
        create_rollback_backup: Whether to create rollback backup

    Returns:
        True if restoration successful, False otherwise

    """
    rollback_backup_id = None

    try:
        logger.info(f"Starting database restoration from backup: {backup_id}")

        # Step 1: Validate backup
        if not await validate_backup(backup_id):
            raise DatabaseRestoreError("Backup validation failed")

        # Step 2: Create rollback backup if requested
        if create_rollback_backup:
            rollback_backup_id = await create_pre_restore_backup()
            if not rollback_backup_id:
                logger.warning("Failed to create rollback backup, continuing anyway")

        # Step 3: Perform restoration
        logger.info("Starting database restoration")
        success = await disaster_recovery.restore_database_backup(
            backup_id,
            target_database,
        )

        if not success:
            raise DatabaseRestoreError("Database restoration failed")

        # Step 4: Test database connection
        if not await test_database_connection():
            raise DatabaseRestoreError(
                "Database connection test failed after restoration",
            )

        # Step 5: Validate restored data
        if validate_data and not await validate_restored_data():
            raise DatabaseRestoreError("Data validation failed after restoration")

        logger.info(
            f"Database restoration completed successfully from backup: {backup_id}"
        )

        if rollback_backup_id:
            logger.info(f"Rollback backup available: {rollback_backup_id}")

        return True

    except Exception as e:
        logger.error(f"Database restoration failed: {e}")

        # If we created a rollback backup and restoration failed, offer to restore it
        if rollback_backup_id:
            logger.error(
                f"Restoration failed. Rollback backup available: {rollback_backup_id}",
            )
            logger.error("You can restore the previous state using:")
            logger.error(
                f"python restore_database.py --backup-id {rollback_backup_id} --no-rollback-backup",
            )

        return False


async def list_available_backups():
    """List all available database backups."""
    try:
        logger.info("Listing available database backups")

        backups = await disaster_recovery.list_backups("database")

        if not backups:
            print("No database backups found.")
            return

        print("\nAvailable Database Backups:")
        print("=" * 80)
        print(f"{'Backup ID':<40} {'Created':<20} {'Size':<12} {'Status'}")
        print("-" * 80)

        for backup in backups:
            size_mb = backup.size_bytes / (1024 * 1024)
            created = backup.created_at.strftime("%Y-%m-%d %H:%M:%S")
            print(
                f"{backup.backup_id:<40} {created:<20} {size_mb:>8.1f} MB {backup.status}",
            )

        print(f"\nTotal: {len(backups)} backups")

    except Exception as e:
        logger.error(f"Failed to list backups: {e}")


async def main():
    """Main function for database restoration."""
    parser = argparse.ArgumentParser(
        description="Restore HODOS Marketing database from backup",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List available backups
  python restore_database.py --list

  # Restore from specific backup
  python restore_database.py --backup-id db_20241201_143022_a1b2c3d4
  
  # Restore to different database
  python restore_database.py --backup-id db_20241201_143022_a1b2c3d4 --target-db "postgresql://user:pass@localhost/testdb"

  # Restore without creating rollback backup (use with caution)
  python restore_database.py --backup-id db_20241201_143022_a1b2c3d4 --no-rollback-backup
  
  # Restore without data validation (faster but less safe)
  python restore_database.py --backup-id db_20241201_143022_a1b2c3d4 --no-validate
        """,
    )

    parser.add_argument("--backup-id", type=str, help="ID of the backup to restore")

    parser.add_argument(
        "--target-db",
        type=str,
        help="Target database URL (defaults to current database)",
    )

    parser.add_argument("--list", action="store_true", help="List available backups")

    parser.add_argument(
        "--no-rollback-backup",
        action="store_true",
        help="Skip creating rollback backup (use with caution)",
    )

    parser.add_argument(
        "--no-validate",
        action="store_true",
        help="Skip data validation after restoration",
    )

    parser.add_argument(
        "--force",
        action="store_true",
        help="Force restoration without confirmation prompts",
    )

    args = parser.parse_args()

    try:
        # Initialize disaster recovery system
        await disaster_recovery.start_automated_backups()

        if args.list:
            await list_available_backups()
            return 0

        if not args.backup_id:
            parser.print_help()
            print("\nError: --backup-id is required unless using --list")
            return 1

        # Confirmation prompt (unless --force is used)
        if not args.force:
            print("\n⚠️  WARNING: Database Restoration")
            print(f"Backup ID: {args.backup_id}")
            print(f"Target DB: {args.target_db or settings.DATABASE_URL}")
            print(f"Rollback backup: {'No' if args.no_rollback_backup else 'Yes'}")
            print(f"Data validation: {'No' if args.no_validate else 'Yes'}")

            confirmation = input(
                "\nThis operation will replace your current database. Continue? (yes/no): ",
            )
            if confirmation.lower() not in ["yes", "y"]:
                print("Operation cancelled.")
                return 0

        # Perform restoration
        success = await restore_database(
            backup_id=args.backup_id,
            target_database=args.target_db,
            validate_data=not args.no_validate,
            create_rollback_backup=not args.no_rollback_backup,
        )

        if success:
            print("\n✅ Database restoration completed successfully!")
            return 0
        else:
            print("\n❌ Database restoration failed!")
            return 1

    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        print(f"\n❌ Unexpected error: {e}")
        return 1
    finally:
        # Cleanup
        try:
            await disaster_recovery.stop_automated_backups()
            await db_manager.close()
        except Exception as e:
            logger.warning(f"Cleanup error: {e}")


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
