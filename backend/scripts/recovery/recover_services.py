"""Service Recovery Script for HODOS Marketing.

Brings services back online in the correct order after a disaster.
Handles dependencies and validates each service before proceeding.
"""

import argparse
import asyncio
import logging
import sys
import time
from pathlib import Path
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.config import settings
from core.database import db_manager
from core.disaster_recovery import disaster_recovery
from core.failover import failover_system
from core.health_monitor import health_monitor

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


class ServiceRecoveryError(Exception):
    """Custom exception for service recovery errors."""


class ServiceRecovery:
    """Service recovery orchestrator."""

    def __init__(self):
        self.recovery_steps = [
            {"name": "database", "func": self._recover_database, "timeout": 60},
            {"name": "redis", "func": self._recover_redis, "timeout": 30},
            {"name": "failover", "func": self._recover_failover, "timeout": 45},
            {"name": "monitoring", "func": self._recover_monitoring, "timeout": 30},
            {
                "name": "disaster_recovery",
                "func": self._recover_disaster_recovery,
                "timeout": 30,
            },
            {"name": "application", "func": self._recover_application, "timeout": 60},
        ]

    async def recover_all_services(
        self, skip_services: list[str] | None = None
    ) -> bool:
        """Recover all services in the correct order.

        Args:
            skip_services: List of service names to skip

        Returns:
            True if all services recovered successfully

        """
        skip_services = skip_services or []
        failed_services = []

        logger.info("Starting service recovery process")

        for step in self.recovery_steps:
            service_name = step["name"]

            if service_name in skip_services:
                logger.info(f"Skipping service recovery: {service_name}")
                continue

            logger.info(f"Recovering service: {service_name}")

            try:
                success = await asyncio.wait_for(
                    step["func"](),
                    timeout=step["timeout"],
                )

                if success:
                    logger.info(f"✅ Service recovered successfully: {service_name}")
                else:
                    logger.error(f"❌ Service recovery failed: {service_name}")
                    failed_services.append(service_name)

            except TimeoutError:
                logger.error(f"❌ Service recovery timed out: {service_name}")
                failed_services.append(service_name)
            except Exception as e:
                logger.error(f"❌ Service recovery error: {service_name} - {e}")
                failed_services.append(service_name)

        if failed_services:
            logger.error(f"Service recovery completed with failures: {failed_services}")
            return False
        else:
            logger.info("✅ All services recovered successfully")
            return True

    async def _recover_database(self) -> bool:
        """Recover database service."""
        try:
            logger.info("Initializing database connection")

            # Initialize database manager
            await db_manager.initialize()

            # Test connection
            is_healthy = await db_manager.health_check()

            if not is_healthy:
                logger.error("Database health check failed")
                return False

            # Test basic operations
            async with db_manager.get_session() as session:
                from sqlalchemy import text

                result = await session.execute(text("SELECT 1"))
                if result.scalar() != 1:
                    logger.error("Database basic operation test failed")
                    return False

            logger.info("Database service recovered successfully")
            return True

        except Exception as e:
            logger.error(f"Database recovery failed: {e}")
            return False

    async def _recover_redis(self) -> bool:
        """Recover Redis service."""
        try:
            import redis.asyncio as redis

            logger.info("Testing Redis connection")

            # Test Redis connection
            r = await redis.from_url(settings.REDIS_URL, socket_timeout=5)
            await r.ping()

            # Test basic operations
            await r.set("recovery_test", "ok", ex=60)
            result = await r.get("recovery_test")

            if result != b"ok":
                logger.error("Redis basic operation test failed")
                await r.close()
                return False

            await r.delete("recovery_test")
            await r.close()

            logger.info("Redis service recovered successfully")
            return True

        except Exception as e:
            logger.error(f"Redis recovery failed: {e}")
            return False

    async def _recover_failover(self) -> bool:
        """Recover failover system."""
        try:
            logger.info("Initializing failover system")

            await failover_system.initialize()

            # Test failover system status
            status = failover_system.get_status()

            if not status.get("initialized"):
                logger.error("Failover system initialization failed")
                return False

            logger.info("Failover system recovered successfully")
            return True

        except Exception as e:
            logger.error(f"Failover system recovery failed: {e}")
            return False

    async def _recover_monitoring(self) -> bool:
        """Recover health monitoring system."""
        try:
            logger.info("Initializing health monitoring")

            await health_monitor.start_monitoring()

            # Wait a bit for initial checks
            await asyncio.sleep(5)

            # Check monitoring status
            report = await health_monitor.get_health_report()

            if not report.get("monitoring_status", {}).get("running"):
                logger.error("Health monitoring startup failed")
                return False

            logger.info("Health monitoring recovered successfully")
            return True

        except Exception as e:
            logger.error(f"Health monitoring recovery failed: {e}")
            return False

    async def _recover_disaster_recovery(self) -> bool:
        """Recover disaster recovery system."""
        try:
            logger.info("Initializing disaster recovery system")

            await disaster_recovery.start_automated_backups()

            # Test disaster recovery status
            status = await disaster_recovery.get_backup_status()

            if not status.get("system_running"):
                logger.error("Disaster recovery system startup failed")
                return False

            logger.info("Disaster recovery system recovered successfully")
            return True

        except Exception as e:
            logger.error(f"Disaster recovery system recovery failed: {e}")
            return False

    async def _recover_application(self) -> bool:
        """Recover application-specific services."""
        try:
            logger.info("Checking application services")

            # Test critical modules
            critical_modules = [
                "core.config",
                "core.database",
                "core.disaster_recovery",
                "core.health_monitor",
                "core.failover",
            ]

            for module_name in critical_modules:
                try:
                    __import__(module_name)
                    logger.debug(f"Module loaded successfully: {module_name}")
                except Exception as e:
                    logger.error(f"Failed to load module {module_name}: {e}")
                    return False

            # Test application configuration
            if not settings.SECRET_KEY:
                logger.error("Application configuration incomplete: SECRET_KEY missing")
                return False

            logger.info("Application services recovered successfully")
            return True

        except Exception as e:
            logger.error(f"Application recovery failed: {e}")
            return False

    async def get_service_status(self) -> dict[str, str]:
        """Get current status of all services.

        Returns:
            Dictionary mapping service names to their status

        """
        status = {}

        # Database
        try:
            is_healthy = await db_manager.health_check()
            status["database"] = "healthy" if is_healthy else "unhealthy"
        except Exception:
            status["database"] = "offline"

        # Redis
        try:
            import redis.asyncio as redis

            r = await redis.from_url(settings.REDIS_URL, socket_timeout=2)
            await r.ping()
            await r.close()
            status["redis"] = "healthy"
        except Exception:
            status["redis"] = "offline"

        # Failover
        try:
            failover_status = failover_system.get_status()
            status["failover"] = (
                "healthy" if failover_status.get("initialized") else "offline"
            )
        except Exception:
            status["failover"] = "offline"

        # Monitoring
        try:
            monitoring_report = await health_monitor.get_health_report()
            status["monitoring"] = (
                "healthy"
                if monitoring_report.get("monitoring_status", {}).get("running")
                else "offline"
            )
        except Exception:
            status["monitoring"] = "offline"

        # Disaster Recovery
        try:
            dr_status = await disaster_recovery.get_backup_status()
            status["disaster_recovery"] = (
                "healthy" if dr_status.get("system_running") else "offline"
            )
        except Exception:
            status["disaster_recovery"] = "offline"

        return status


async def main():
    """Main function for service recovery."""
    parser = argparse.ArgumentParser(
        description="Recover HODOS Marketing services after disaster",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Recover all services
  python recover_services.py

  # Check service status only
  python recover_services.py --status-only
  
  # Skip specific services
  python recover_services.py --skip redis monitoring

  # Force recovery without confirmation
  python recover_services.py --force
        """,
    )

    parser.add_argument(
        "--status-only",
        action="store_true",
        help="Only check and display service status",
    )

    parser.add_argument(
        "--skip",
        nargs="*",
        default=[],
        help="Skip recovery of specified services",
    )

    parser.add_argument(
        "--force",
        action="store_true",
        help="Force recovery without confirmation prompts",
    )

    parser.add_argument(
        "--wait-for-healthy",
        type=int,
        default=0,
        help="Wait up to N seconds for all services to become healthy",
    )

    args = parser.parse_args()

    recovery = ServiceRecovery()

    try:
        if args.status_only:
            logger.info("Checking service status...")
            status = await recovery.get_service_status()

            print("\nService Status:")
            print("=" * 50)
            for service, service_status in status.items():
                status_icon = "✅" if service_status == "healthy" else "❌"
                print(f"{status_icon} {service:<20} {service_status}")

            # Count healthy services
            healthy_count = sum(1 for s in status.values() if s == "healthy")
            total_count = len(status)

            print(f"\nHealthy Services: {healthy_count}/{total_count}")

            return 0 if healthy_count == total_count else 1

        # Confirmation prompt (unless --force is used)
        if not args.force:
            print("\n⚠️  WARNING: Service Recovery")
            print("This will attempt to recover all HODOS Marketing services.")

            if args.skip:
                print(f"Skipping services: {', '.join(args.skip)}")

            confirmation = input("\nProceed with service recovery? (yes/no): ")
            if confirmation.lower() not in ["yes", "y"]:
                print("Operation cancelled.")
                return 0

        # Perform service recovery
        print("\n🔄 Starting service recovery...")
        success = await recovery.recover_all_services(skip_services=args.skip)

        if success:
            print("\n✅ All services recovered successfully!")

            # Wait for services to become healthy if requested
            if args.wait_for_healthy > 0:
                print(
                    f"\n⏳ Waiting up to {args.wait_for_healthy} seconds for services to become healthy...",
                )

                start_time = time.time()
                while time.time() - start_time < args.wait_for_healthy:
                    status = await recovery.get_service_status()
                    healthy_count = sum(1 for s in status.values() if s == "healthy")
                    total_count = len(status)

                    if healthy_count == total_count:
                        print("✅ All services are healthy!")
                        break

                    print(
                        f"Services healthy: {healthy_count}/{total_count}, waiting...",
                    )
                    await asyncio.sleep(5)
                else:
                    print("⚠️  Timeout waiting for all services to become healthy")
                    return 1

            return 0
        else:
            print("\n❌ Service recovery failed!")

            # Show current status
            print("\nCurrent service status:")
            status = await recovery.get_service_status()
            for service, service_status in status.items():
                status_icon = "✅" if service_status == "healthy" else "❌"
                print(f"  {status_icon} {service}: {service_status}")

            return 1

    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        print(f"\n❌ Unexpected error: {e}")
        return 1
    finally:
        # Cleanup would go here if needed
        pass


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
