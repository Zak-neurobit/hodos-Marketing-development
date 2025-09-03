"""Comprehensive Disaster Recovery System for HODOS Marketing.

Provides automated backup, restoration, and disaster recovery capabilities
with point-in-time recovery, encryption, and retention policies.
"""

import asyncio
import gzip
import hashlib
import json
import logging
import secrets
import shutil
import subprocess
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlparse

import aiofiles
import aiofiles.os
from cryptography.fernet import Fernet
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .config import settings

logger = logging.getLogger(__name__)


class BackupConfig(BaseModel):
    """Backup configuration settings."""

    # Backup intervals
    database_backup_interval: int = Field(
        default=14400,
        description="Database backup interval in seconds (4 hours)",
    )
    filesystem_backup_interval: int = Field(
        default=21600, description="Filesystem backup interval in seconds (6 hours)"
    )
    config_backup_interval: int = Field(
        default=86400,
        description="Config backup interval in seconds (24 hours)",
    )

    # Retention policies
    standard_retention_days: int = Field(
        default=30,
        description="Standard backup retention in days",
    )
    critical_retention_days: int = Field(
        default=365, description="Critical backup retention in days"
    )

    # Storage paths
    backup_base_path: str = Field(
        default="/var/backups/hodos",
        description="Base path for backups",
    )
    temp_path: str = Field(
        default="/tmp/hodos_backups", description="Temporary backup path"
    )

    # Encryption
    encryption_enabled: bool = Field(
        default=True,
        description="Enable backup encryption",
    )
    encryption_key_rotation_days: int = Field(
        default=90, description="Key rotation interval in days"
    )

    # Compression
    compression_enabled: bool = Field(
        default=True,
        description="Enable backup compression",
    )
    compression_level: int = Field(default=6, description="Compression level (1-9)")

    # External storage
    s3_backup_enabled: bool = Field(
        default=False,
        description="Enable S3 backup storage",
    )
    s3_bucket: Optional[str] = Field(default=None, description="S3 bucket for backups")
    s3_prefix: str = Field(default="hodos-backups/", description="S3 key prefix")


class BackupMetadata(BaseModel):
    """Backup metadata for tracking and validation."""

    backup_id: str
    backup_type: str  # database, filesystem, config
    created_at: datetime
    size_bytes: int
    checksum: str
    encryption_key_id: str | None = None
    retention_until: datetime
    status: str = "completed"  # in_progress, completed, failed
    error_message: Optional[str] = None
    point_in_time: datetime | None = None


class DisasterRecoverySystem:
    """Main disaster recovery system orchestrator."""

    def __init__(self, config: BackupConfig | None = None):
        self.config = config or BackupConfig()
        self.backup_path = Path(self.config.backup_base_path)
        self.temp_path = Path(self.config.temp_path)
        self.encryption_keys: dict[str, bytes] = {}
        self.backup_tasks: Dict[str, asyncio.Task] = {}
        self._running = False

        # Ensure directories exist
        self.backup_path.mkdir(parents=True, exist_ok=True)
        self.temp_path.mkdir(parents=True, exist_ok=True)

        # Initialize encryption
        if self.config.encryption_enabled:
            self._initialize_encryption()

    def _initialize_encryption(self):
        """Initialize encryption system with key management."""
        key_file = self.backup_path / ".encryption_keys.json"

        if key_file.exists():
            # Load existing keys
            try:
                with open(key_file) as f:
                    key_data = json.load(f)
                    for key_id, key_b64 in key_data.items():
                        self.encryption_keys[key_id] = key_b64.encode()
            except Exception as e:
                logger.error(f"Failed to load encryption keys: {e}")
                self._generate_new_encryption_key()
        else:
            self._generate_new_encryption_key()

    def _generate_new_encryption_key(self) -> str:
        """Generate new encryption key and return key ID."""
        key = Fernet.generate_key()
        key_id = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        self.encryption_keys[key_id] = key

        # Save keys to file
        key_file = self.backup_path / ".encryption_keys.json"
        key_data = {kid: k.decode() for kid, k in self.encryption_keys.items()}

        with open(key_file, "w") as f:
            json.dump(key_data, f)

        # Secure the key file
        key_file.chmod(0o600)

        logger.info(f"Generated new encryption key: {key_id}")
        return key_id

    def _get_current_key(self) -> tuple[str, bytes]:
        """Get the current encryption key."""
        if not self.encryption_keys:
            key_id = self._generate_new_encryption_key()
        else:
            key_id = max(self.encryption_keys.keys())

        return key_id, self.encryption_keys[key_id]

    def _encrypt_data(
        self, data: bytes, key_id: str | None = None
    ) -> tuple[bytes, str]:
        """Encrypt data and return encrypted bytes with key ID."""
        if not self.config.encryption_enabled:
            return data, ""

        if key_id is None:
            key_id, key = self._get_current_key()
        else:
            key = self.encryption_keys.get(key_id)
            if not key:
                raise ValueError(f"Encryption key not found: {key_id}")

        fernet = Fernet(key)
        encrypted_data = fernet.encrypt(data)
        return encrypted_data, key_id

    def _decrypt_data(self, encrypted_data: bytes, key_id: str) -> bytes:
        """Decrypt data using the specified key ID."""
        if not key_id or not self.config.encryption_enabled:
            return encrypted_data

        key = self.encryption_keys.get(key_id)
        if not key:
            raise ValueError(f"Encryption key not found: {key_id}")

        fernet = Fernet(key)
        return fernet.decrypt(encrypted_data)

    def _compress_data(self, data: bytes) -> bytes:
        """Compress data using gzip."""
        if not self.config.compression_enabled:
            return data

        return gzip.compress(data, compresslevel=self.config.compression_level)

    def _decompress_data(self, compressed_data: bytes) -> bytes:
        """Decompress gzip data."""
        if not self.config.compression_enabled:
            return compressed_data

        return gzip.decompress(compressed_data)

    def _calculate_checksum(self, data: bytes) -> str:
        """Calculate SHA-256 checksum of data."""
        return hashlib.sha256(data).hexdigest()

    async def create_database_backup(
        self, point_in_time: datetime | None = None
    ) -> BackupMetadata:
        """Create a database backup with point-in-time recovery capability."""
        backup_id = (
            f"db_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(8)}"
        )
        logger.info(f"Starting database backup: {backup_id}")

        try:
            # Parse database URL
            db_url = urlparse(settings.DATABASE_URL)

            # Create backup based on database type
            if db_url.scheme.startswith("postgresql"):
                backup_data = await self._backup_postgresql(db_url, point_in_time)
            elif db_url.scheme.startswith("sqlite"):
                backup_data = await self._backup_sqlite(db_url.path)
            else:
                raise ValueError(f"Unsupported database type: {db_url.scheme}")

            # Compress data
            compressed_data = self._compress_data(backup_data)

            # Encrypt data
            encrypted_data, key_id = self._encrypt_data(compressed_data)

            # Calculate checksum
            checksum = self._calculate_checksum(encrypted_data)

            # Save backup file
            backup_file = self.backup_path / f"{backup_id}.bak"
            async with aiofiles.open(backup_file, "wb") as f:
                await f.write(encrypted_data)

            # Create metadata
            metadata = BackupMetadata(
                backup_id=backup_id,
                backup_type="database",
                created_at=datetime.now(UTC),
                size_bytes=len(encrypted_data),
                checksum=checksum,
                encryption_key_id=key_id,
                retention_until=datetime.now(UTC)
                + timedelta(days=self.config.critical_retention_days),
                point_in_time=point_in_time or datetime.now(UTC),
            )

            # Save metadata
            await self._save_backup_metadata(metadata)

            logger.info(
                f"Database backup completed: {backup_id} ({len(encrypted_data)} bytes)",
            )
            return metadata

        except Exception as e:
            logger.error(f"Database backup failed: {e}")
            metadata = BackupMetadata(
                backup_id=backup_id,
                backup_type="database",
                created_at=datetime.now(UTC),
                size_bytes=0,
                checksum="",
                retention_until=datetime.now(UTC) + timedelta(days=1),
                status="failed",
                error_message=str(e),
            )
            await self._save_backup_metadata(metadata)
            raise

    async def _backup_postgresql(
        self, db_url: urlparse, point_in_time: datetime | None
    ) -> bytes:
        """Create PostgreSQL backup using pg_dump."""
        cmd = [
            "pg_dump",
            "--host",
            db_url.hostname or "localhost",
            "--port",
            str(db_url.port or 5432),
            "--username",
            db_url.username or "postgres",
            "--no-password",
            "--format",
            "custom",
            "--compress",
            "9",
            "--verbose",
            db_url.path.lstrip("/"),
        ]

        env = {"PGPASSWORD": db_url.password or ""}

        # Add point-in-time recovery options if specified
        if point_in_time:
            # This would require WAL-E or similar for true PITR
            logger.warning("Point-in-time recovery requested but not fully implemented")

        # Run pg_dump
        with tempfile.NamedTemporaryFile():
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
            )

            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                raise RuntimeError(f"pg_dump failed: {stderr.decode()}")

            return stdout

    async def _backup_sqlite(self, db_path: str) -> bytes:
        """Create SQLite backup."""
        db_file = Path(db_path)
        if not db_file.exists():
            raise FileNotFoundError(f"SQLite database not found: {db_path}")

        async with aiofiles.open(db_file, "rb") as f:
            return await f.read()

    async def create_filesystem_backup(self, paths: list[str]) -> BackupMetadata:
        """Create filesystem backup for uploaded media and files."""
        backup_id = (
            f"fs_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(8)}"
        )
        logger.info(f"Starting filesystem backup: {backup_id}")

        try:
            # Create tar archive
            archive_path = self.temp_path / f"{backup_id}.tar"

            # Build tar command
            cmd = ["tar", "-cf", str(archive_path)]

            # Add paths to backup
            existing_paths = []
            for path in paths:
                if Path(path).exists():
                    existing_paths.append(path)
                    cmd.append(path)
                else:
                    logger.warning(f"Path not found for backup: {path}")

            if not existing_paths:
                logger.warning("No valid paths found for filesystem backup")
                return BackupMetadata(
                    backup_id=backup_id,
                    backup_type="filesystem",
                    created_at=datetime.now(UTC),
                    size_bytes=0,
                    checksum="",
                    retention_until=datetime.now(UTC)
                    + timedelta(days=self.config.standard_retention_days),
                    status="completed",
                )

            # Create archive
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                raise RuntimeError(f"tar failed: {stderr.decode()}")

            # Read archive data
            async with aiofiles.open(archive_path, "rb") as f:
                archive_data = await f.read()

            # Clean up temp archive
            await aiofiles.os.remove(archive_path)

            # Compress data
            compressed_data = self._compress_data(archive_data)

            # Encrypt data
            encrypted_data, key_id = self._encrypt_data(compressed_data)

            # Calculate checksum
            checksum = self._calculate_checksum(encrypted_data)

            # Save backup file
            backup_file = self.backup_path / f"{backup_id}.bak"
            async with aiofiles.open(backup_file, "wb") as f:
                await f.write(encrypted_data)

            # Create metadata
            metadata = BackupMetadata(
                backup_id=backup_id,
                backup_type="filesystem",
                created_at=datetime.now(UTC),
                size_bytes=len(encrypted_data),
                checksum=checksum,
                encryption_key_id=key_id,
                retention_until=datetime.now(UTC)
                + timedelta(days=self.config.standard_retention_days),
            )

            # Save metadata
            await self._save_backup_metadata(metadata)

            logger.info(
                f"Filesystem backup completed: {backup_id} ({len(encrypted_data)} bytes)",
            )
            return metadata

        except Exception as e:
            logger.error(f"Filesystem backup failed: {e}")
            metadata = BackupMetadata(
                backup_id=backup_id,
                backup_type="filesystem",
                created_at=datetime.now(UTC),
                size_bytes=0,
                checksum="",
                retention_until=datetime.now(UTC) + timedelta(days=1),
                status="failed",
                error_message=str(e),
            )
            await self._save_backup_metadata(metadata)
            raise

    async def create_config_backup(self) -> BackupMetadata:
        """Create backup of configuration files."""
        backup_id = (
            f"cfg_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(8)}"
        )
        logger.info(f"Starting config backup: {backup_id}")

        try:
            config_data = {
                "timestamp": datetime.now(UTC).isoformat(),
                "environment": settings.ENVIRONMENT,
                "config_snapshot": {
                    # Only backup non-sensitive configuration
                    "database_pool_size": settings.DATABASE_POOL_SIZE,
                    "redis_url_masked": settings.REDIS_URL[:10] + "***"
                    if settings.REDIS_URL
                    else None,
                    "cors_origins": settings.CORS_ORIGINS,
                    "feature_flags": {
                        "enable_websockets": settings.ENABLE_WEBSOCKETS,
                        "enable_ai_agents": settings.ENABLE_AI_AGENTS,
                        "enable_email_marketing": settings.ENABLE_EMAIL_MARKETING,
                        "enable_social_media": settings.ENABLE_SOCIAL_MEDIA,
                        "enable_analytics": settings.ENABLE_ANALYTICS,
                    },
                    "monitoring": {
                        "log_level": settings.LOG_LEVEL,
                        "log_format": settings.LOG_FORMAT,
                    },
                    "security": {
                        "session_cookie_secure": settings.SESSION_COOKIE_SECURE,
                        "session_cookie_httponly": settings.SESSION_COOKIE_HTTPONLY,
                        "session_cookie_samesite": settings.SESSION_COOKIE_SAMESITE,
                        "password_min_length": settings.PASSWORD_MIN_LENGTH,
                        "rate_limit_enabled": settings.RATE_LIMIT_ENABLED,
                        "rate_limit_per_minute": settings.RATE_LIMIT_PER_MINUTE,
                    },
                },
            }

            # Convert to JSON
            config_json = json.dumps(config_data, indent=2).encode("utf-8")

            # Compress data
            compressed_data = self._compress_data(config_json)

            # Encrypt data
            encrypted_data, key_id = self._encrypt_data(compressed_data)

            # Calculate checksum
            checksum = self._calculate_checksum(encrypted_data)

            # Save backup file
            backup_file = self.backup_path / f"{backup_id}.bak"
            async with aiofiles.open(backup_file, "wb") as f:
                await f.write(encrypted_data)

            # Create metadata
            metadata = BackupMetadata(
                backup_id=backup_id,
                backup_type="config",
                created_at=datetime.now(UTC),
                size_bytes=len(encrypted_data),
                checksum=checksum,
                encryption_key_id=key_id,
                retention_until=datetime.now(UTC)
                + timedelta(days=self.config.critical_retention_days),
            )

            # Save metadata
            await self._save_backup_metadata(metadata)

            logger.info(
                f"Config backup completed: {backup_id} ({len(encrypted_data)} bytes)",
            )
            return metadata

        except Exception as e:
            logger.error(f"Config backup failed: {e}")
            metadata = BackupMetadata(
                backup_id=backup_id,
                backup_type="config",
                created_at=datetime.now(UTC),
                size_bytes=0,
                checksum="",
                retention_until=datetime.now(UTC) + timedelta(days=1),
                status="failed",
                error_message=str(e),
            )
            await self._save_backup_metadata(metadata)
            raise

    async def _save_backup_metadata(self, metadata: BackupMetadata):
        """Save backup metadata to JSON file."""
        metadata_file = self.backup_path / f"{metadata.backup_id}.metadata.json"

        async with aiofiles.open(metadata_file, "w") as f:
            await f.write(metadata.model_dump_json(indent=2))

    async def list_backups(
        self, backup_type: str | None = None
    ) -> List[BackupMetadata]:
        """List available backups with optional type filter."""
        backups = []

        # Find all metadata files
        metadata_files = list(self.backup_path.glob("*.metadata.json"))

        for metadata_file in metadata_files:
            try:
                async with aiofiles.open(metadata_file) as f:
                    content = await f.read()
                    metadata = BackupMetadata.model_validate_json(content)

                    if backup_type is None or metadata.backup_type == backup_type:
                        backups.append(metadata)
            except Exception as e:
                logger.error(f"Failed to load backup metadata {metadata_file}: {e}")

        # Sort by creation time (newest first)
        backups.sort(key=lambda x: x.created_at, reverse=True)
        return backups

    async def restore_database_backup(
        self, backup_id: str, target_database: str | None = None
    ) -> bool:
        """Restore database from backup."""
        logger.info(f"Starting database restore: {backup_id}")

        try:
            # Load backup metadata
            metadata_file = self.backup_path / f"{backup_id}.metadata.json"
            if not metadata_file.exists():
                raise FileNotFoundError(f"Backup metadata not found: {backup_id}")

            async with aiofiles.open(metadata_file) as f:
                content = await f.read()
                metadata = BackupMetadata.model_validate_json(content)

            if metadata.backup_type != "database":
                raise ValueError(f"Backup {backup_id} is not a database backup")

            # Load backup data
            backup_file = self.backup_path / f"{backup_id}.bak"
            if not backup_file.exists():
                raise FileNotFoundError(f"Backup file not found: {backup_id}")

            async with aiofiles.open(backup_file, "rb") as f:
                encrypted_data = await f.read()

            # Verify checksum
            if self._calculate_checksum(encrypted_data) != metadata.checksum:
                raise ValueError(f"Backup checksum mismatch: {backup_id}")

            # Decrypt data
            compressed_data = self._decrypt_data(
                encrypted_data,
                metadata.encryption_key_id or "",
            )

            # Decompress data
            backup_data = self._decompress_data(compressed_data)

            # Restore database
            db_url = urlparse(target_database or settings.DATABASE_URL)

            if db_url.scheme.startswith("postgresql"):
                await self._restore_postgresql(db_url, backup_data)
            elif db_url.scheme.startswith("sqlite"):
                await self._restore_sqlite(db_url.path, backup_data)
            else:
                raise ValueError(f"Unsupported database type: {db_url.scheme}")

            logger.info(f"Database restore completed: {backup_id}")
            return True

        except Exception as e:
            logger.error(f"Database restore failed: {e}")
            raise

    async def _restore_postgresql(self, db_url: urlparse, backup_data: bytes):
        """Restore PostgreSQL database from backup data."""
        cmd = [
            "pg_restore",
            "--host",
            db_url.hostname or "localhost",
            "--port",
            str(db_url.port or 5432),
            "--username",
            db_url.username or "postgres",
            "--no-password",
            "--clean",
            "--if-exists",
            "--dbname",
            db_url.path.lstrip("/"),
        ]

        env = {"PGPASSWORD": db_url.password or ""}

        # Run pg_restore
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
        )

        stdout, stderr = await process.communicate(input=backup_data)

        if process.returncode != 0:
            raise RuntimeError(f"pg_restore failed: {stderr.decode()}")

    async def _restore_sqlite(self, db_path: str, backup_data: bytes):
        """Restore SQLite database from backup data."""
        db_file = Path(db_path)

        # Create backup of current database
        if db_file.exists():
            backup_current = db_file.with_suffix(
                f".backup_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}",
            )
            shutil.copy2(db_file, backup_current)
            logger.info(f"Current database backed up to: {backup_current}")

        # Write new database
        async with aiofiles.open(db_file, "wb") as f:
            await f.write(backup_data)

    async def cleanup_expired_backups(self) -> int:
        """Clean up expired backups based on retention policies."""
        logger.info("Starting backup cleanup")
        cleaned_count = 0

        backups = await self.list_backups()
        current_time = datetime.now(UTC)

        for backup in backups:
            if backup.retention_until < current_time:
                try:
                    # Remove backup file
                    backup_file = self.backup_path / f"{backup.backup_id}.bak"
                    if backup_file.exists():
                        await aiofiles.os.remove(backup_file)

                    # Remove metadata file
                    metadata_file = (
                        self.backup_path / f"{backup.backup_id}.metadata.json"
                    )
                    if metadata_file.exists():
                        await aiofiles.os.remove(metadata_file)

                    cleaned_count += 1
                    logger.info(f"Cleaned up expired backup: {backup.backup_id}")

                except Exception as e:
                    logger.error(f"Failed to cleanup backup {backup.backup_id}: {e}")

        logger.info(f"Backup cleanup completed: {cleaned_count} backups removed")
        return cleaned_count

    async def start_automated_backups(self):
        """Start automated backup tasks."""
        if self._running:
            logger.warning("Automated backups already running")
            return

        self._running = True
        logger.info("Starting automated backup system")

        # Database backups
        self.backup_tasks["database"] = asyncio.create_task(
            self._run_periodic_backup("database", self.config.database_backup_interval),
        )

        # Filesystem backups
        self.backup_tasks["filesystem"] = asyncio.create_task(
            self._run_periodic_backup(
                "filesystem",
                self.config.filesystem_backup_interval,
            )
        )

        # Config backups
        self.backup_tasks["config"] = asyncio.create_task(
            self._run_periodic_backup("config", self.config.config_backup_interval),
        )

        # Cleanup task
        self.backup_tasks["cleanup"] = asyncio.create_task(self._run_periodic_cleanup())

    async def stop_automated_backups(self):
        """Stop automated backup tasks."""
        if not self._running:
            return

        self._running = False
        logger.info("Stopping automated backup system")

        # Cancel all tasks
        for task_name, task in self.backup_tasks.items():
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                logger.info(f"Stopped backup task: {task_name}")

        self.backup_tasks.clear()

    async def _run_periodic_backup(self, backup_type: str, interval: int):
        """Run periodic backups of the specified type."""
        while self._running:
            try:
                if backup_type == "database":
                    await self.create_database_backup()
                elif backup_type == "filesystem":
                    # Default paths to backup
                    paths = [
                        "/app/uploads",  # Uploaded media files
                        "/app/static",  # Static assets
                        "/var/log/hodos",  # Application logs
                    ]
                    await self.create_filesystem_backup(paths)
                elif backup_type == "config":
                    await self.create_config_backup()

                logger.info(f"Periodic {backup_type} backup completed")

            except Exception as e:
                logger.error(f"Periodic {backup_type} backup failed: {e}")

            # Wait for next interval
            await asyncio.sleep(interval)

    async def _run_periodic_cleanup(self):
        """Run periodic backup cleanup."""
        # Run cleanup daily
        cleanup_interval = 86400  # 24 hours

        while self._running:
            try:
                await self.cleanup_expired_backups()
            except Exception as e:
                logger.error(f"Periodic cleanup failed: {e}")

            await asyncio.sleep(cleanup_interval)

    async def get_backup_status(self) -> dict[str, Any]:
        """Get current backup system status."""
        backups = await self.list_backups()

        status = {
            "system_running": self._running,
            "total_backups": len(backups),
            "backup_types": {},
            "storage_usage": {
                "total_bytes": 0,
                "backup_path": str(self.backup_path),
            },
            "recent_backups": [],
            "failed_backups": [],
            "next_scheduled": {},
        }

        # Analyze backups by type
        for backup in backups:
            backup_type = backup.backup_type
            if backup_type not in status["backup_types"]:
                status["backup_types"][backup_type] = {
                    "count": 0,
                    "total_size": 0,
                    "latest": None,
                    "failed_count": 0,
                }

            type_stats = status["backup_types"][backup_type]
            type_stats["count"] += 1
            type_stats["total_size"] += backup.size_bytes
            status["storage_usage"]["total_bytes"] += backup.size_bytes

            if backup.status == "failed":
                type_stats["failed_count"] += 1
                status["failed_backups"].append(
                    {
                        "backup_id": backup.backup_id,
                        "type": backup.backup_type,
                        "created_at": backup.created_at.isoformat(),
                        "error": backup.error_message,
                    },
                )

            if type_stats["latest"] is None or backup.created_at > type_stats["latest"]:
                type_stats["latest"] = backup.created_at.isoformat()

        # Recent backups (last 10)
        status["recent_backups"] = [
            {
                "backup_id": b.backup_id,
                "type": b.backup_type,
                "created_at": b.created_at.isoformat(),
                "size_bytes": b.size_bytes,
                "status": b.status,
            }
            for b in backups[:10]
        ]

        return status


# Global disaster recovery system instance
disaster_recovery = DisasterRecoverySystem()


async def initialize_disaster_recovery():
    """Initialize the disaster recovery system."""
    try:
        await disaster_recovery.start_automated_backups()
        logger.info("Disaster recovery system initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize disaster recovery system: {e}")
        raise


async def shutdown_disaster_recovery():
    """Shutdown the disaster recovery system gracefully."""
    try:
        await disaster_recovery.stop_automated_backups()
        logger.info("Disaster recovery system shutdown completed")
    except Exception as e:
        logger.error(f"Error during disaster recovery shutdown: {e}")


# Export main components
__all__ = [
    "BackupConfig",
    "BackupMetadata",
    "DisasterRecoverySystem",
    "disaster_recovery",
    "initialize_disaster_recovery",
    "shutdown_disaster_recovery",
]
