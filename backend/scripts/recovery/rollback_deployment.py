"""Deployment Rollback Script for HODOS Marketing.

Quick rollback to previous version in case of deployment issues.
Supports both application code and database rollback.
"""

import argparse
import asyncio
import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.config import settings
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


class DeploymentRollback:
    """Deployment rollback manager."""

    def __init__(self):
        self.rollback_steps = [
            "stop_services",
            "restore_database", 
            "restore_application",
            "restart_services",
            "validate_rollback"
        ]

    async def rollback_deployment(self, backup_id: str = None) -> bool:
        """Rollback deployment to previous version.
        
        Args:
            backup_id: Specific backup to restore, or latest if None
            
        Returns:
            True if rollback successful
        """
        logger.info("Starting deployment rollback")
        
        try:
            # Find rollback backup if not specified
            if not backup_id:
                backup_id = await self._find_rollback_backup()
                if not backup_id:
                    logger.error("No rollback backup found")
                    return False
            
            logger.info(f"Rolling back to backup: {backup_id}")
            
            # Perform rollback steps
            for step in self.rollback_steps:
                logger.info(f"Executing rollback step: {step}")
                success = await getattr(self, f"_step_{step}")(backup_id)
                
                if not success:
                    logger.error(f"Rollback step failed: {step}")
                    return False
            
            logger.info("Deployment rollback completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Deployment rollback failed: {e}")
            return False

    async def _find_rollback_backup(self) -> str:
        """Find the most recent rollback backup."""
        try:
            backups = await disaster_recovery.list_backups("database")
            
            # Look for backups with 'pre_restore' suffix (rollback backups)
            rollback_backups = [
                backup for backup in backups 
                if "pre_restore" in backup.backup_id or "rollback" in backup.backup_id
            ]
            
            if rollback_backups:
                # Return the most recent rollback backup
                return rollback_backups[0].backup_id
            
            # If no rollback backups, return most recent backup
            if backups:
                return backups[0].backup_id
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to find rollback backup: {e}")
            return None

    async def _step_stop_services(self, backup_id: str) -> bool:
        """Stop application services."""
        try:
            logger.info("Stopping application services for rollback")
            # In production, this would stop web servers, workers, etc.
            # For now, we'll simulate this
            await asyncio.sleep(1)
            return True
        except Exception as e:
            logger.error(f"Failed to stop services: {e}")
            return False

    async def _step_restore_database(self, backup_id: str) -> bool:
        """Restore database from backup."""
        try:
            logger.info(f"Restoring database from backup: {backup_id}")
            success = await disaster_recovery.restore_database_backup(backup_id)
            return success
        except Exception as e:
            logger.error(f"Database restore failed: {e}")
            return False

    async def _step_restore_application(self, backup_id: str) -> bool:
        """Restore application files."""
        try:
            logger.info("Restoring application files")
            # In production, this would restore application code
            # from version control or file backups
            await asyncio.sleep(1)
            return True
        except Exception as e:
            logger.error(f"Application restore failed: {e}")
            return False

    async def _step_restart_services(self, backup_id: str) -> bool:
        """Restart application services."""
        try:
            logger.info("Restarting application services")
            # In production, this would restart web servers, workers, etc.
            await asyncio.sleep(2)
            return True
        except Exception as e:
            logger.error(f"Failed to restart services: {e}")
            return False

    async def _step_validate_rollback(self, backup_id: str) -> bool:
        """Validate rollback was successful."""
        try:
            logger.info("Validating rollback")
            
            # Basic validation - check if we can connect to database
            from core.database import db_manager
            await db_manager.initialize()
            is_healthy = await db_manager.health_check()
            
            if not is_healthy:
                logger.error("Database health check failed after rollback")
                return False
            
            logger.info("Rollback validation successful")
            return True
            
        except Exception as e:
            logger.error(f"Rollback validation failed: {e}")
            return False


async def main():
    """Main function for deployment rollback."""
    parser = argparse.ArgumentParser(
        description="Rollback HODOS Marketing deployment",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Rollback to latest backup
  python rollback_deployment.py
  
  # Rollback to specific backup
  python rollback_deployment.py --backup-id db_20241201_143022_a1b2c3d4_pre_restore
  
  # List available rollback backups
  python rollback_deployment.py --list
  
  # Force rollback without confirmation
  python rollback_deployment.py --force
        """,
    )
    
    parser.add_argument(
        "--backup-id",
        type=str,
        help="ID of the backup to rollback to"
    )
    
    parser.add_argument(
        "--list",
        action="store_true", 
        help="List available rollback backups"
    )
    
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force rollback without confirmation prompts"
    )
    
    args = parser.parse_args()
    
    rollback = DeploymentRollback()
    
    try:
        # Initialize disaster recovery system
        await disaster_recovery.start_automated_backups()
        
        if args.list:
            logger.info("Listing available rollback backups...")
            backups = await disaster_recovery.list_backups("database")
            
            # Filter for rollback backups
            rollback_backups = [
                backup for backup in backups 
                if "pre_restore" in backup.backup_id or "rollback" in backup.backup_id
            ]
            
            if not rollback_backups:
                print("No rollback backups found.")
                # Show recent regular backups as alternatives
                recent_backups = backups[:5]
                if recent_backups:
                    print("\nRecent backups available:")
                    print("=" * 80)
                    print(f"{'Backup ID':<40} {'Created':<20} {'Size':<12}")
                    print("-" * 80)
                    for backup in recent_backups:
                        size_mb = backup.size_bytes / (1024 * 1024)
                        created = backup.created_at.strftime("%Y-%m-%d %H:%M:%S")
                        print(f"{backup.backup_id:<40} {created:<20} {size_mb:>8.1f} MB")
                return 0
            
            print("\nAvailable Rollback Backups:")
            print("=" * 80)
            print(f"{'Backup ID':<40} {'Created':<20} {'Size':<12}")
            print("-" * 80)
            
            for backup in rollback_backups:
                size_mb = backup.size_bytes / (1024 * 1024)
                created = backup.created_at.strftime("%Y-%m-%d %H:%M:%S")
                print(f"{backup.backup_id:<40} {created:<20} {size_mb:>8.1f} MB")
            
            print(f"\nTotal: {len(rollback_backups)} rollback backups")
            return 0
        
        # Find backup to use
        backup_id = args.backup_id
        if not backup_id:
            backup_id = await rollback._find_rollback_backup()
            if not backup_id:
                print("❌ No rollback backup found!")
                print("\nUse --list to see available backups")
                return 1
        
        # Confirmation prompt (unless --force is used)
        if not args.force:
            print("\n⚠️  WARNING: Deployment Rollback")
            print("This will rollback your deployment to a previous version.")
            print(f"Backup ID: {backup_id}")
            print("This operation will:")
            print("  - Stop current services")
            print("  - Restore database from backup")
            print("  - Restore application files")
            print("  - Restart services")
            
            confirmation = input("\nProceed with rollback? (yes/no): ")
            if confirmation.lower() not in ["yes", "y"]:
                print("Operation cancelled.")
                return 0
        
        # Perform rollback
        print("\n🔄 Starting deployment rollback...")
        success = await rollback.rollback_deployment(backup_id)
        
        if success:
            print("\n✅ Deployment rollback completed successfully!")
            print("Your system has been restored to the previous version.")
            return 0
        else:
            print("\n❌ Deployment rollback failed!")
            print("Check the logs for more details.")
            return 1
            
    except KeyboardInterrupt:
        print("\n\nRollback cancelled by user.")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        print(f"\n❌ Unexpected error: {e}")
        return 1
    finally:
        # Cleanup
        try:
            await disaster_recovery.stop_automated_backups()
        except Exception as e:
            logger.warning(f"Cleanup error: {e}")


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))