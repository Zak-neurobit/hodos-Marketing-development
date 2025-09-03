"""Recovery Validation Script for HODOS Marketing.

Ensures system integrity after disaster recovery operations.
Performs comprehensive validation of all critical system components.
"""

import argparse
import asyncio
import logging
import sys
import time
from pathlib import Path
from typing import Any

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


class ValidationError(Exception):
    """Custom exception for validation errors."""


class RecoveryValidator:
    """Recovery validation orchestrator."""

    def __init__(self):
        self.validation_checks = [
            {
                "name": "configuration",
                "func": self._validate_configuration,
                "critical": True,
            },
            {"name": "database", "func": self._validate_database, "critical": True},
            {"name": "redis", "func": self._validate_redis, "critical": True},
            {
                "name": "file_system",
                "func": self._validate_file_system,
                "critical": True,
            },
            {"name": "network", "func": self._validate_network, "critical": False},
            {"name": "services", "func": self._validate_services, "critical": True},
            {
                "name": "monitoring",
                "func": self._validate_monitoring,
                "critical": False,
            },
            {"name": "backups", "func": self._validate_backups, "critical": False},
            {
                "name": "performance",
                "func": self._validate_performance,
                "critical": False,
            },
        ]

    async def validate_recovery(
        self,
        skip_non_critical: bool = False,
    ) -> dict[str, Any]:
        """Validate system integrity after recovery.

        Args:
            skip_non_critical: Skip non-critical validation checks

        Returns:
            Validation results dictionary

        """
        results = {
            "overall_status": "unknown",
            "validation_time": time.time(),
            "checks": {},
            "critical_failures": [],
            "warnings": [],
            "summary": {},
        }

        logger.info("Starting recovery validation")

        total_checks = 0
        passed_checks = 0
        failed_checks = 0
        skipped_checks = 0

        for check in self.validation_checks:
            check_name = check["name"]
            is_critical = check["critical"]

            if skip_non_critical and not is_critical:
                logger.info(f"Skipping non-critical check: {check_name}")
                skipped_checks += 1
                continue

            total_checks += 1
            logger.info(f"Running validation check: {check_name}")

            try:
                check_result = await check["func"]()
                results["checks"][check_name] = check_result

                if check_result["status"] == "pass":
                    passed_checks += 1
                    logger.info(f"✅ Validation passed: {check_name}")
                else:
                    failed_checks += 1
                    logger.error(
                        f"❌ Validation failed: {check_name} - {check_result.get('message', 'Unknown error')}",
                    )

                    if is_critical:
                        results["critical_failures"].append(
                            {
                                "check": check_name,
                                "message": check_result.get("message", "Unknown error"),
                                "details": check_result.get("details", {}),
                            },
                        )
                    else:
                        results["warnings"].append(
                            {
                                "check": check_name,
                                "message": check_result.get("message", "Unknown error"),
                                "details": check_result.get("details", {}),
                            },
                        )

            except Exception as e:
                failed_checks += 1
                error_msg = f"Validation check crashed: {e}"
                logger.error(f"❌ {check_name}: {error_msg}")

                results["checks"][check_name] = {
                    "status": "error",
                    "message": error_msg,
                    "details": {"exception": str(e)},
                }

                if is_critical:
                    results["critical_failures"].append(
                        {
                            "check": check_name,
                            "message": error_msg,
                            "details": {"exception": str(e)},
                        },
                    )

        # Determine overall status
        if results["critical_failures"]:
            results["overall_status"] = "critical_failure"
        elif failed_checks > 0:
            results["overall_status"] = "has_warnings"
        else:
            results["overall_status"] = "success"

        # Create summary
        results["summary"] = {
            "total_checks": total_checks,
            "passed": passed_checks,
            "failed": failed_checks,
            "skipped": skipped_checks,
            "critical_failures": len(results["critical_failures"]),
            "warnings": len(results["warnings"]),
            "success_rate": (passed_checks / total_checks * 100)
            if total_checks > 0
            else 0,
        }

        logger.info(f"Validation completed: {results['overall_status']}")
        return results

    async def _validate_configuration(self) -> dict[str, Any]:
        """Validate system configuration."""
        try:
            issues = []

            # Check critical settings
            if not settings.SECRET_KEY or len(settings.SECRET_KEY) < 32:
                issues.append("SECRET_KEY is not set or too short")

            if settings.ENVIRONMENT == "production":
                if settings.DEBUG:
                    issues.append("DEBUG should be False in production")

                if not settings.SESSION_COOKIE_SECURE:
                    issues.append("SESSION_COOKIE_SECURE should be True in production")

                if "sqlite" in settings.DATABASE_URL:
                    issues.append("SQLite not recommended for production")

            # Check API keys for enabled features
            if settings.ENABLE_AI_AGENTS and not settings.OPENAI_API_KEY:
                issues.append("OPENAI_API_KEY required when AI agents are enabled")

            if settings.ENABLE_EMAIL_MARKETING and not settings.SENDGRID_API_KEY:
                issues.append(
                    "SENDGRID_API_KEY required when email marketing is enabled",
                )

            if issues:
                return {
                    "status": "fail",
                    "message": f"Configuration issues found: {len(issues)}",
                    "details": {"issues": issues},
                }

            return {
                "status": "pass",
                "message": "Configuration validation successful",
                "details": {
                    "environment": settings.ENVIRONMENT,
                    "debug": settings.DEBUG,
                    "features_enabled": {
                        "ai_agents": settings.ENABLE_AI_AGENTS,
                        "email_marketing": settings.ENABLE_EMAIL_MARKETING,
                        "websockets": settings.ENABLE_WEBSOCKETS,
                    },
                },
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Configuration validation failed: {e}",
                "details": {"exception": str(e)},
            }

    async def _validate_database(self) -> dict[str, Any]:
        """Validate database connectivity and integrity."""
        try:
            # Test connection
            is_healthy = await db_manager.health_check()
            if not is_healthy:
                return {
                    "status": "fail",
                    "message": "Database health check failed",
                    "details": {},
                }

            # Test basic operations
            async with db_manager.get_session() as session:
                from sqlalchemy import text

                # Test SELECT
                result = await session.execute(text("SELECT 1"))
                if result.scalar() != 1:
                    return {
                        "status": "fail",
                        "message": "Database SELECT operation failed",
                        "details": {},
                    }

                # Get table count
                if "postgresql" in settings.DATABASE_URL:
                    result = await session.execute(
                        text(
                            "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public'",
                        )
                    )
                elif "sqlite" in settings.DATABASE_URL:
                    result = await session.execute(
                        text("SELECT COUNT(*) FROM sqlite_master WHERE type='table'"),
                    )
                else:
                    result = await session.execute(
                        text("SELECT COUNT(*) FROM information_schema.tables"),
                    )

                table_count = result.scalar()

                # Get pool status
                pool_status = await db_manager.get_pool_status()

            return {
                "status": "pass",
                "message": "Database validation successful",
                "details": {
                    "table_count": table_count,
                    "pool_status": pool_status,
                    "database_url": settings.DATABASE_URL.split("@")[-1]
                    if "@" in settings.DATABASE_URL
                    else "local",
                },
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Database validation failed: {e}",
                "details": {"exception": str(e)},
            }

    async def _validate_redis(self) -> dict[str, Any]:
        """Validate Redis connectivity and functionality."""
        try:
            import redis.asyncio as redis

            # Test connection
            r = await redis.from_url(settings.REDIS_URL, socket_timeout=5)
            await r.ping()

            # Test basic operations
            test_key = "validation_test"
            test_value = "recovery_validation"

            # SET operation
            await r.set(test_key, test_value, ex=60)

            # GET operation
            result = await r.get(test_key)
            if result != test_value.encode():
                await r.close()
                return {
                    "status": "fail",
                    "message": "Redis GET operation returned incorrect value",
                    "details": {"expected": test_value, "got": result},
                }

            # DELETE operation
            await r.delete(test_key)

            # Get Redis info
            info = await r.info()
            memory_usage_mb = info.get("used_memory", 0) / (1024 * 1024)
            connected_clients = info.get("connected_clients", 0)

            await r.close()

            return {
                "status": "pass",
                "message": "Redis validation successful",
                "details": {
                    "memory_usage_mb": round(memory_usage_mb, 2),
                    "connected_clients": connected_clients,
                    "redis_version": info.get("redis_version", "unknown"),
                },
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Redis validation failed: {e}",
                "details": {"exception": str(e)},
            }

    async def _validate_file_system(self) -> dict[str, Any]:
        """Validate file system accessibility and permissions."""
        try:
            import tempfile

            issues = []
            paths_checked = []

            # Critical paths to check
            critical_paths = [
                "/var/log/hodos",
                "/var/backups/hodos",
                "/tmp",
            ]

            for path in critical_paths:
                path_obj = Path(path)
                paths_checked.append(path)

                # Check if path exists or can be created
                try:
                    path_obj.mkdir(parents=True, exist_ok=True)
                except Exception as e:
                    issues.append(f"Cannot create/access {path}: {e}")
                    continue

                # Check read/write permissions
                test_file = path_obj / f"test_{int(time.time())}.tmp"
                try:
                    test_file.write_text("test")
                    content = test_file.read_text()
                    test_file.unlink()

                    if content != "test":
                        issues.append(f"File I/O test failed for {path}")
                except Exception as e:
                    issues.append(f"Cannot write to {path}: {e}")

            # Check disk space
            import shutil

            disk_usage = {}
            for path in paths_checked:
                try:
                    total, used, free = shutil.disk_usage(path)
                    free_gb = free / (1024**3)
                    usage_percent = (used / total) * 100

                    disk_usage[path] = {
                        "free_gb": round(free_gb, 2),
                        "usage_percent": round(usage_percent, 2),
                    }

                    if usage_percent > 95:
                        issues.append(
                            f"Disk usage critical for {path}: {usage_percent:.1f}%",
                        )
                    elif usage_percent > 90:
                        issues.append(
                            f"Disk usage high for {path}: {usage_percent:.1f}%",
                        )

                except Exception as e:
                    issues.append(f"Cannot check disk usage for {path}: {e}")

            if issues:
                return {
                    "status": "fail",
                    "message": f"File system issues found: {len(issues)}",
                    "details": {"issues": issues, "disk_usage": disk_usage},
                }

            return {
                "status": "pass",
                "message": "File system validation successful",
                "details": {"paths_checked": paths_checked, "disk_usage": disk_usage},
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"File system validation failed: {e}",
                "details": {"exception": str(e)},
            }

    async def _validate_network(self) -> dict[str, Any]:
        """Validate network connectivity."""
        try:
            import aiohttp

            # Test external connectivity
            test_urls = [
                "https://api.openai.com/v1/models",
                "https://api.sendgrid.com/v3/user/profile",
                "https://www.google.com",
            ]

            connectivity_results = {}

            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=10),
            ) as session:
                for url in test_urls:
                    try:
                        async with session.get(url) as response:
                            connectivity_results[url] = {
                                "status": response.status,
                                "reachable": True,
                                "response_time_ms": None,  # Could add timing here
                            }
                    except Exception as e:
                        connectivity_results[url] = {
                            "status": None,
                            "reachable": False,
                            "error": str(e),
                        }

            # Check if any critical services are unreachable
            unreachable_count = sum(
                1 for result in connectivity_results.values() if not result["reachable"]
            )

            return {
                "status": "pass" if unreachable_count < len(test_urls) else "fail",
                "message": f"Network connectivity check: {len(test_urls) - unreachable_count}/{len(test_urls)} endpoints reachable",
                "details": {"connectivity": connectivity_results},
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Network validation failed: {e}",
                "details": {"exception": str(e)},
            }

    async def _validate_services(self) -> dict[str, Any]:
        """Validate critical services are running."""
        try:
            services_status = {}
            failed_services = []

            # Check failover system
            try:
                failover_status = failover_system.get_status()
                services_status["failover"] = {
                    "initialized": failover_status.get("initialized", False),
                    "database_failover": failover_status.get(
                        "database_failover",
                        {},
                    ).get("enabled", False),
                    "redis_failover": failover_status.get("redis_failover", {}).get(
                        "enabled", False
                    ),
                }

                if not failover_status.get("initialized"):
                    failed_services.append("failover_not_initialized")

            except Exception as e:
                services_status["failover"] = {"error": str(e)}
                failed_services.append("failover_error")

            # Check monitoring system
            try:
                monitoring_report = await health_monitor.get_health_report()
                services_status["monitoring"] = {
                    "running": monitoring_report.get("monitoring_status", {}).get(
                        "running",
                        False,
                    ),
                    "active_alerts": monitoring_report.get("alert_summary", {}).get(
                        "total_active", 0
                    ),
                    "overall_status": monitoring_report.get(
                        "overall_status",
                        "unknown",
                    ),
                }

                if not monitoring_report.get("monitoring_status", {}).get("running"):
                    failed_services.append("monitoring_not_running")

            except Exception as e:
                services_status["monitoring"] = {"error": str(e)}
                failed_services.append("monitoring_error")

            # Check disaster recovery system
            try:
                dr_status = await disaster_recovery.get_backup_status()
                services_status["disaster_recovery"] = {
                    "running": dr_status.get("system_running", False),
                    "total_backups": dr_status.get("total_backups", 0),
                    "failed_backups": len(dr_status.get("failed_backups", [])),
                }

                if not dr_status.get("system_running"):
                    failed_services.append("disaster_recovery_not_running")

            except Exception as e:
                services_status["disaster_recovery"] = {"error": str(e)}
                failed_services.append("disaster_recovery_error")

            if failed_services:
                return {
                    "status": "fail",
                    "message": f"Service validation failed: {len(failed_services)} issues",
                    "details": {
                        "services_status": services_status,
                        "failed_services": failed_services,
                    },
                }

            return {
                "status": "pass",
                "message": "All critical services are running",
                "details": {"services_status": services_status},
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Service validation failed: {e}",
                "details": {"exception": str(e)},
            }

    async def _validate_monitoring(self) -> dict[str, Any]:
        """Validate monitoring system functionality."""
        try:
            # Get comprehensive health report
            report = await health_monitor.get_health_report()

            # Check if monitoring is active
            if not report.get("monitoring_status", {}).get("running"):
                return {
                    "status": "fail",
                    "message": "Health monitoring is not running",
                    "details": report,
                }

            # Check for critical alerts
            critical_alerts = report.get("alert_summary", {}).get("critical", 0)
            total_alerts = report.get("alert_summary", {}).get("total_active", 0)

            # Check service health
            service_checks = report.get("service_checks", {})
            unhealthy_services = [
                name
                for name, check in service_checks.items()
                if check.get("status") == "unhealthy"
            ]

            if critical_alerts > 0:
                return {
                    "status": "fail",
                    "message": f"Critical alerts detected: {critical_alerts}",
                    "details": {
                        "critical_alerts": critical_alerts,
                        "total_alerts": total_alerts,
                        "unhealthy_services": unhealthy_services,
                    },
                }

            return {
                "status": "pass",
                "message": "Monitoring system validation successful",
                "details": {
                    "total_alerts": total_alerts,
                    "service_checks": len(service_checks),
                    "overall_status": report.get("overall_status"),
                },
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Monitoring validation failed: {e}",
                "details": {"exception": str(e)},
            }

    async def _validate_backups(self) -> dict[str, Any]:
        """Validate backup system functionality."""
        try:
            # Get backup status
            status = await disaster_recovery.get_backup_status()

            if not status.get("system_running"):
                return {
                    "status": "fail",
                    "message": "Backup system is not running",
                    "details": status,
                }

            # Check for recent backups
            total_backups = status.get("total_backups", 0)
            failed_backups = len(status.get("failed_backups", []))

            # Check backup types
            backup_types = status.get("backup_types", {})
            missing_types = []

            expected_types = ["database", "filesystem", "config"]
            for backup_type in expected_types:
                if (
                    backup_type not in backup_types
                    or backup_types[backup_type]["count"] == 0
                ):
                    missing_types.append(backup_type)

            issues = []
            if failed_backups > 0:
                issues.append(f"{failed_backups} failed backups")
            if missing_types:
                issues.append(f"Missing backup types: {', '.join(missing_types)}")

            if issues:
                return {
                    "status": "fail",
                    "message": f"Backup validation issues: {'; '.join(issues)}",
                    "details": {
                        "total_backups": total_backups,
                        "failed_backups": failed_backups,
                        "backup_types": backup_types,
                        "missing_types": missing_types,
                    },
                }

            return {
                "status": "pass",
                "message": "Backup system validation successful",
                "details": {
                    "total_backups": total_backups,
                    "backup_types": list(backup_types.keys()),
                    "system_running": True,
                },
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Backup validation failed: {e}",
                "details": {"exception": str(e)},
            }

    async def _validate_performance(self) -> dict[str, Any]:
        """Validate system performance metrics."""
        try:
            # Get system metrics from health monitor
            report = await health_monitor.get_health_report()
            metrics = report.get("system_metrics")

            if not metrics:
                return {
                    "status": "fail",
                    "message": "No system metrics available",
                    "details": {},
                }

            # Check performance thresholds
            issues = []

            cpu_percent = metrics.get("cpu_percent", 0)
            memory_percent = metrics.get("memory_percent", 0)
            disk_percent = metrics.get("disk_percent", 0)

            if cpu_percent > 80:
                issues.append(f"High CPU usage: {cpu_percent:.1f}%")
            if memory_percent > 85:
                issues.append(f"High memory usage: {memory_percent:.1f}%")
            if disk_percent > 90:
                issues.append(f"High disk usage: {disk_percent:.1f}%")

            # Check load average if available
            load_average = metrics.get("load_average", [])
            if load_average and len(load_average) > 0:
                if load_average[0] > 4:  # Assuming reasonable threshold
                    issues.append(f"High load average: {load_average[0]:.2f}")

            if issues:
                return {
                    "status": "fail",
                    "message": f"Performance issues detected: {'; '.join(issues)}",
                    "details": {
                        "cpu_percent": cpu_percent,
                        "memory_percent": memory_percent,
                        "disk_percent": disk_percent,
                        "load_average": load_average,
                    },
                }

            return {
                "status": "pass",
                "message": "Performance validation successful",
                "details": {
                    "cpu_percent": cpu_percent,
                    "memory_percent": memory_percent,
                    "disk_percent": disk_percent,
                    "load_average": load_average,
                },
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Performance validation failed: {e}",
                "details": {"exception": str(e)},
            }


async def main():
    """Main function for recovery validation."""
    parser = argparse.ArgumentParser(
        description="Validate HODOS Marketing system after disaster recovery",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run full validation
  python validate_recovery.py

  # Run only critical checks
  python validate_recovery.py --critical-only
  
  # Output results as JSON
  python validate_recovery.py --output json

  # Quiet mode (minimal output)
  python validate_recovery.py --quiet
        """,
    )

    parser.add_argument(
        "--critical-only",
        action="store_true",
        help="Run only critical validation checks",
    )

    parser.add_argument(
        "--output",
        choices=["text", "json"],
        default="text",
        help="Output format",
    )

    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Quiet mode - minimal output",
    )

    args = parser.parse_args()

    if args.quiet:
        logging.getLogger().setLevel(logging.ERROR)

    validator = RecoveryValidator()

    try:
        # Run validation
        results = await validator.validate_recovery(
            skip_non_critical=args.critical_only,
        )

        if args.output == "json":
            import json

            print(json.dumps(results, indent=2, default=str))
        else:
            # Text output
            print("\n🔍 Recovery Validation Results")
            print("=" * 60)
            print(f"Overall Status: {results['overall_status'].upper()}")
            print(
                f"Validation Time: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(results['validation_time']))}",
            )

            summary = results["summary"]
            print(f"Total Checks: {summary['total_checks']}")
            print(f"Passed: {summary['passed']} ({summary['success_rate']:.1f}%)")
            print(f"Failed: {summary['failed']}")
            if summary["skipped"] > 0:
                print(f"Skipped: {summary['skipped']}")

            # Show check details
            if not args.quiet:
                print("\n📋 Check Details:")
                print("-" * 60)
                for check_name, check_result in results["checks"].items():
                    status_icon = "✅" if check_result["status"] == "pass" else "❌"
                    print(f"{status_icon} {check_name:<20} {check_result['message']}")

            # Show critical failures
            if results["critical_failures"]:
                print("\n🚨 Critical Failures:")
                print("-" * 60)
                for failure in results["critical_failures"]:
                    print(f"❌ {failure['check']}: {failure['message']}")

            # Show warnings
            if results["warnings"] and not args.quiet:
                print("\n⚠️  Warnings:")
                print("-" * 60)
                for warning in results["warnings"]:
                    print(f"⚠️  {warning['check']}: {warning['message']}")

        # Return appropriate exit code
        if results["overall_status"] == "critical_failure":
            return 2
        elif results["overall_status"] == "has_warnings":
            return 1
        else:
            return 0

    except KeyboardInterrupt:
        print("\n\nValidation cancelled by user.")
        return 1
    except Exception as e:
        logger.error(f"Validation failed: {e}")
        print(f"\n❌ Validation failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
