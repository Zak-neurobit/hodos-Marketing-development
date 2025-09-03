"""Universal Legal Software Connector.

Standardized framework for integrating with any legal practice management software:
- Dynamic API discovery and adaptation
- Standardized data mapping protocols
- Real-time updates and conflict resolution
- Custom field mapping and data transformation
- Multi-platform dashboard and reporting
- Automated backup and data integrity checking
- Plugin architecture for new legal software systems
- Intelligent error handling and recovery

This connector provides a unified interface for all legal software integrations.
"""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import httpx
from loguru import logger
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.legal_software_integration import (
    DataType,
    IntegrationStatus,
    LegalSoftwareDataMap,
    LegalSoftwareIntegration,
    LegalSoftwareSyncLog,
    LegalSoftwareType,
)
from services.clio_integration_service import ClioIntegrationService
from services.mycase_integration_service import MyCaseIntegrationService
from services.notification_service import NotificationService
from services.practice_panther_integration_service import (
    PracticePantherIntegrationService,
)
from services.timesolv_integration_service import TimeSolvIntegrationService


class UniversalLegalConnectorException(Exception):
    """Custom exception for Universal Legal Connector errors."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        response_data: dict | None = None,
    ):
        self.message = message
        self.status_code = status_code
        self.response_data = response_data
        super().__init__(self.message)


class UniversalLegalConnector:
    """Universal connector for legal practice management software integration."""

    # Registry of supported legal software types and their service classes
    SUPPORTED_SOFTWARE = {
        LegalSoftwareType.CLIO: ClioIntegrationService,
        LegalSoftwareType.MYCASE: MyCaseIntegrationService,
        LegalSoftwareType.PRACTICE_PANTHER: PracticePantherIntegrationService,
        LegalSoftwareType.TIMESOLV: TimeSolvIntegrationService,
    }

    # Standard data types across all legal software systems
    UNIVERSAL_DATA_TYPES = [
        DataType.CLIENTS,
        DataType.MATTERS,
        DataType.TIME_ENTRIES,
        DataType.DOCUMENTS,
        DataType.CALENDAR_EVENTS,
        DataType.TASKS,
        DataType.INVOICES,
        DataType.EXPENSES,
        DataType.BILLING_RATES,
        DataType.COURT_DATES,
        DataType.DEADLINES,
    ]

    def __init__(self):
        self.http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(60.0),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20),
        )
        self.notification_service = NotificationService()
        self._service_instances = {}

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.http_client.aclose()
        # Clean up service instances
        for service in self._service_instances.values():
            if hasattr(service, "__aexit__"):
                await service.__aexit__(exc_type, exc_val, exc_tb)

    async def discover_legal_software(
        self,
        api_endpoint: str,
        auth_headers: dict,
    ) -> dict[str, Any]:
        """Automatically discover and analyze legal software capabilities."""
        try:
            # Attempt to identify the software type through API introspection
            discovery_results = {
                "software_detected": None,
                "api_version": None,
                "supported_endpoints": [],
                "data_types_available": [],
                "authentication_methods": [],
                "rate_limits": {},
                "capabilities": {},
            }

            # Test common API endpoints to identify software
            test_endpoints = [
                "/users/who_am_i",  # Clio
                "/users/current",  # MyCase
                "/user",  # PracticePanther/TimeSolv
                "/api/v1/user",  # Generic
                "/v1/user",  # Generic
            ]

            for endpoint in test_endpoints:
                try:
                    response = await self.http_client.get(
                        f"{api_endpoint.rstrip('/')}{endpoint}",
                        headers=auth_headers,
                        timeout=10.0,
                    )

                    if response.status_code == 200:
                        data = response.json()
                        software_type = self._identify_software_from_response(
                            data,
                            endpoint,
                        )
                        if software_type:
                            discovery_results["software_detected"] = software_type
                            discovery_results["api_version"] = (
                                self._extract_api_version(api_endpoint, data)
                            )
                            break

                except Exception:
                    continue

            # If software detected, get detailed capabilities
            if discovery_results["software_detected"]:
                discovery_results.update(
                    await self._analyze_software_capabilities(
                        api_endpoint,
                        auth_headers,
                        discovery_results["software_detected"],
                    ),
                )

            return discovery_results

        except Exception as e:
            logger.error(f"Error in legal software discovery: {e}")
            raise UniversalLegalConnectorException(
                f"Failed to discover legal software: {e!s}",
            )

    def _identify_software_from_response(
        self,
        response_data: dict,
        endpoint: str,
    ) -> LegalSoftwareType | None:
        """Identify legal software type from API response patterns."""
        # Clio identification patterns
        if (
            endpoint == "/users/who_am_i"
            and "data" in response_data
            and "etag" in response_data
        ):
            return LegalSoftwareType.CLIO

        # MyCase identification patterns
        if "user" in response_data and "firm" in response_data:
            return LegalSoftwareType.MYCASE

        # Check for specific field patterns that indicate software type
        if isinstance(response_data, dict):
            # PracticePanther patterns
            if "account" in response_data and "subscription" in response_data:
                return LegalSoftwareType.PRACTICE_PANTHER

            # TimeSolv patterns
            if "billing_settings" in response_data or "time_tracking" in response_data:
                return LegalSoftwareType.TIMESOLV

        return None

    def _extract_api_version(
        self,
        api_endpoint: str,
        response_data: dict,
    ) -> str | None:
        """Extract API version from endpoint URL or response."""
        # Try to extract from URL
        if "/v4/" in api_endpoint:
            return "v4"
        elif "/v3/" in api_endpoint:
            return "v3"
        elif "/v2/" in api_endpoint:
            return "v2"
        elif "/v1/" in api_endpoint:
            return "v1"

        # Try to extract from response
        if isinstance(response_data, dict):
            if "api_version" in response_data:
                return response_data["api_version"]
            elif "version" in response_data:
                return response_data["version"]

        return "v1"  # Default

    async def _analyze_software_capabilities(
        self,
        api_endpoint: str,
        auth_headers: dict,
        software_type: LegalSoftwareType,
    ) -> dict[str, Any]:
        """Analyze the capabilities of detected legal software."""
        capabilities = {
            "supported_endpoints": [],
            "data_types_available": [],
            "authentication_methods": ["oauth2", "api_key"],
            "rate_limits": {"requests_per_minute": 100, "requests_per_hour": 1000},
            "capabilities": {},
        }

        # Define common endpoints to test for each software type
        endpoint_tests = {
            LegalSoftwareType.CLIO: [
                "/contacts",
                "/matters",
                "/time_entries",
                "/documents",
                "/calendar_entries",
            ],
            LegalSoftwareType.MYCASE: [
                "/contacts",
                "/cases",
                "/time_entries",
                "/events",
                "/tasks",
            ],
            LegalSoftwareType.PRACTICE_PANTHER: [
                "/contacts",
                "/matters",
                "/time_entries",
                "/expenses",
                "/documents",
            ],
            LegalSoftwareType.TIMESOLV: [
                "/clients",
                "/matters",
                "/time_entries",
                "/invoices",
                "/reports",
            ],
        }

        test_endpoints = endpoint_tests.get(software_type, [])

        for endpoint in test_endpoints:
            try:
                response = await self.http_client.get(
                    f"{api_endpoint.rstrip('/')}{endpoint}",
                    headers=auth_headers,
                    params={"per_page": 1},  # Minimal request
                    timeout=10.0,
                )

                if response.status_code in [
                    200,
                    404,
                ]:  # 404 means endpoint exists but no data
                    capabilities["supported_endpoints"].append(endpoint)
                    # Map endpoint to data type
                    data_type = self._map_endpoint_to_data_type(endpoint)
                    if (
                        data_type
                        and data_type not in capabilities["data_types_available"]
                    ):
                        capabilities["data_types_available"].append(data_type)

            except Exception:
                continue

        # Extract rate limit information from headers if available
        # This would be implemented based on each software's rate limiting approach

        return capabilities

    def _map_endpoint_to_data_type(self, endpoint: str) -> DataType | None:
        """Map API endpoint to universal data type."""
        mapping = {
            "/contacts": DataType.CLIENTS,
            "/clients": DataType.CLIENTS,
            "/matters": DataType.MATTERS,
            "/cases": DataType.MATTERS,
            "/time_entries": DataType.TIME_ENTRIES,
            "/documents": DataType.DOCUMENTS,
            "/calendar_entries": DataType.CALENDAR_EVENTS,
            "/events": DataType.CALENDAR_EVENTS,
            "/tasks": DataType.TASKS,
            "/expenses": DataType.EXPENSES,
            "/invoices": DataType.INVOICES,
            "/court_dates": DataType.COURT_DATES,
            "/deadlines": DataType.DEADLINES,
        }
        return mapping.get(endpoint)

    async def setup_integration(
        self,
        firm_id: UUID,
        software_type: LegalSoftwareType,
        integration_config: dict,
        db: AsyncSession,
        created_by: UUID | None = None,
    ) -> dict[str, Any]:
        """Setup integration using the appropriate service for the software type."""
        try:
            if software_type not in self.SUPPORTED_SOFTWARE:
                raise UniversalLegalConnectorException(
                    f"Unsupported software type: {software_type}",
                )

            # Get the appropriate service class
            service_class = self.SUPPORTED_SOFTWARE[software_type]

            # Create service instance if not exists
            if software_type not in self._service_instances:
                self._service_instances[software_type] = service_class()

            service = self._service_instances[software_type]

            # Call the service's setup_integration method
            if hasattr(service, "setup_integration"):
                return await service.setup_integration(
                    firm_id=firm_id,
                    db=db,
                    created_by=created_by,
                    **integration_config,
                )
            else:
                raise UniversalLegalConnectorException(
                    f"Service for {software_type} does not support setup_integration",
                )

        except Exception as e:
            logger.error(f"Error setting up {software_type} integration: {e}")
            raise UniversalLegalConnectorException(
                f"Failed to setup {software_type} integration: {e!s}",
            )

    async def sync_all_integrations(
        self,
        firm_id: UUID,
        db: AsyncSession,
        data_types: list[str] | None = None,
    ) -> dict[str, Any]:
        """Synchronize all active integrations for a firm."""
        try:
            # Get all active integrations for the firm
            result = await db.execute(
                select(LegalSoftwareIntegration)
                .where(
                    and_(
                        LegalSoftwareIntegration.firm_id == firm_id,
                        LegalSoftwareIntegration.status == IntegrationStatus.ACTIVE,
                    ),
                )
                .options(selectinload(LegalSoftwareIntegration.sync_configurations)),
            )
            integrations = result.scalars().all()

            if not integrations:
                return {
                    "success": True,
                    "message": "No active integrations found",
                    "sync_results": {},
                }

            sync_results = {
                "success": True,
                "total_integrations": len(integrations),
                "sync_results": {},
                "errors": [],
            }

            # Sync each integration
            for integration in integrations:
                try:
                    software_type = LegalSoftwareType(integration.software_type)
                    if software_type in self.SUPPORTED_SOFTWARE:
                        # Get service instance
                        if software_type not in self._service_instances:
                            service_class = self.SUPPORTED_SOFTWARE[software_type]
                            self._service_instances[software_type] = service_class()

                        service = self._service_instances[software_type]

                        # Trigger full sync
                        if hasattr(service, "trigger_full_sync"):
                            integration_results = await service.trigger_full_sync(
                                integration.id,
                                db,
                                data_types,
                            )
                            sync_results["sync_results"][str(integration.id)] = (
                                integration_results
                            )
                        else:
                            sync_results["errors"].append(
                                f"Service for {software_type} does not support full sync",
                            )

                except Exception as e:
                    error_msg = f"Error syncing integration {integration.id}: {e!s}"
                    sync_results["errors"].append(error_msg)
                    logger.error(error_msg)

            return sync_results

        except Exception as e:
            logger.error(f"Error in sync_all_integrations: {e}")
            raise UniversalLegalConnectorException(
                f"Failed to sync all integrations: {e!s}",
            )

    async def get_integration_status(
        self,
        integration_id: UUID,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Get status for any integration using the appropriate service."""
        try:
            # Get integration
            result = await db.execute(
                select(LegalSoftwareIntegration).where(
                    LegalSoftwareIntegration.id == integration_id,
                ),
            )
            integration = result.scalar_one_or_none()

            if not integration:
                raise UniversalLegalConnectorException("Integration not found")

            software_type = LegalSoftwareType(integration.software_type)

            if software_type not in self.SUPPORTED_SOFTWARE:
                raise UniversalLegalConnectorException(
                    f"Unsupported software type: {software_type}",
                )

            # Get service instance
            if software_type not in self._service_instances:
                service_class = self.SUPPORTED_SOFTWARE[software_type]
                self._service_instances[software_type] = service_class()

            service = self._service_instances[software_type]

            # Get status from service
            if hasattr(service, "get_integration_status"):
                return await service.get_integration_status(integration_id, db)
            else:
                # Return basic status if service doesn't have detailed status
                return {
                    "integration_id": str(integration.id),
                    "software_type": integration.software_type,
                    "status": integration.status,
                    "last_successful_sync": integration.last_successful_sync.isoformat()
                    if integration.last_successful_sync
                    else None,
                    "last_error": integration.last_error,
                    "error_count": integration.error_count,
                }

        except Exception as e:
            logger.error(f"Error getting integration status: {e}")
            raise UniversalLegalConnectorException(
                f"Failed to get integration status: {e!s}",
            )

    async def create_data_mapping(
        self,
        software_type: LegalSoftwareType,
        api_version: str,
        data_type: DataType,
        field_mappings: dict,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Create or update data mapping for a legal software system."""
        try:
            # Check if mapping already exists
            existing_mapping = await db.execute(
                select(LegalSoftwareDataMap).where(
                    and_(
                        LegalSoftwareDataMap.software_type == software_type,
                        LegalSoftwareDataMap.api_version == api_version,
                        LegalSoftwareDataMap.data_type == data_type,
                    ),
                ),
            )
            data_map = existing_mapping.scalar_one_or_none()

            if data_map:
                # Update existing mapping
                data_map.field_mappings = field_mappings
                data_map.updated_at = datetime.now(UTC)
                operation = "updated"
            else:
                # Create new mapping
                data_map = LegalSoftwareDataMap(
                    software_type=software_type,
                    api_version=api_version,
                    data_type=data_type,
                    hodos_schema={},  # Would be populated with HODOS schema
                    software_schema={},  # Would be populated with external schema
                    field_mappings=field_mappings,
                    created_by="Universal Legal Connector",
                )
                db.add(data_map)
                operation = "created"

            await db.commit()

            logger.info(
                f"Data mapping {operation} for {software_type} {api_version} {data_type}",
            )

            return {
                "success": True,
                "operation": operation,
                "mapping_id": str(data_map.id),
                "software_type": software_type,
                "data_type": data_type,
                "field_count": len(field_mappings),
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Error creating data mapping: {e}")
            raise UniversalLegalConnectorException(
                f"Failed to create data mapping: {e!s}",
            )

    async def validate_data_integrity(
        self,
        integration_id: UUID,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Validate data integrity across integrated systems."""
        try:
            # Get integration
            result = await db.execute(
                select(LegalSoftwareIntegration).where(
                    LegalSoftwareIntegration.id == integration_id,
                ),
            )
            integration = result.scalar_one_or_none()

            if not integration:
                raise UniversalLegalConnectorException("Integration not found")

            # Get recent sync logs for analysis
            logs_result = await db.execute(
                select(LegalSoftwareSyncLog)
                .where(LegalSoftwareSyncLog.integration_id == integration_id)
                .order_by(LegalSoftwareSyncLog.created_at.desc())
                .limit(1000),  # Analyze last 1000 operations
            )
            logs = logs_result.scalars().all()

            validation_results = {
                "integration_id": str(integration_id),
                "validation_timestamp": datetime.now(UTC).isoformat(),
                "total_operations": len(logs),
                "success_rate": 0,
                "error_rate": 0,
                "data_consistency_issues": [],
                "recommendations": [],
            }

            if logs:
                successful_ops = sum(1 for log in logs if log.status == "success")
                validation_results["success_rate"] = successful_ops / len(logs) * 100
                validation_results["error_rate"] = (
                    (len(logs) - successful_ops) / len(logs) * 100
                )

                # Analyze for common issues
                error_logs = [log for log in logs if log.status == "error"]
                if error_logs:
                    common_errors = {}
                    for log in error_logs:
                        error_key = (
                            log.error_message[:100] if log.error_message else "Unknown"
                        )
                        common_errors[error_key] = common_errors.get(error_key, 0) + 1

                    # Add recommendations based on common errors
                    for error, count in sorted(
                        common_errors.items(),
                        key=lambda x: x[1],
                        reverse=True,
                    )[:5]:
                        validation_results["recommendations"].append(
                            {
                                "issue": error,
                                "occurrences": count,
                                "recommendation": self._get_error_recommendation(error),
                            },
                        )

            return validation_results

        except Exception as e:
            logger.error(f"Error validating data integrity: {e}")
            raise UniversalLegalConnectorException(
                f"Failed to validate data integrity: {e!s}",
            )

    def _get_error_recommendation(self, error_message: str) -> str:
        """Get recommendation based on error message pattern."""
        error_lower = error_message.lower()

        if "rate limit" in error_lower:
            return "Reduce sync frequency or implement exponential backoff"
        elif "timeout" in error_lower:
            return "Increase timeout values or reduce batch sizes"
        elif "authentication" in error_lower or "unauthorized" in error_lower:
            return "Check and refresh authentication tokens"
        elif "not found" in error_lower:
            return "Verify record existence before sync operations"
        elif "validation" in error_lower:
            return "Review field mappings and data transformation rules"
        else:
            return "Review integration configuration and error logs"

    async def generate_integration_report(
        self,
        firm_id: UUID,
        db: AsyncSession,
        date_range: dict | None = None,
    ) -> dict[str, Any]:
        """Generate comprehensive integration report for a firm."""
        try:
            if not date_range:
                end_date = datetime.now(UTC)
                start_date = end_date - timedelta(days=30)
            else:
                start_date = datetime.fromisoformat(date_range["start_date"])
                end_date = datetime.fromisoformat(date_range["end_date"])

            # Get all integrations for the firm
            integrations_result = await db.execute(
                select(LegalSoftwareIntegration)
                .where(LegalSoftwareIntegration.firm_id == firm_id)
                .options(selectinload(LegalSoftwareIntegration.sync_configurations)),
            )
            integrations = integrations_result.scalars().all()

            # Get sync logs for the period
            logs_result = await db.execute(
                select(LegalSoftwareSyncLog)
                .join(LegalSoftwareIntegration)
                .where(
                    and_(
                        LegalSoftwareIntegration.firm_id == firm_id,
                        LegalSoftwareSyncLog.created_at >= start_date,
                        LegalSoftwareSyncLog.created_at <= end_date,
                    ),
                ),
            )
            logs = logs_result.scalars().all()

            report = {
                "firm_id": str(firm_id),
                "report_period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                },
                "summary": {
                    "total_integrations": len(integrations),
                    "active_integrations": len(
                        [
                            i
                            for i in integrations
                            if i.status == IntegrationStatus.ACTIVE
                        ],
                    ),
                    "total_sync_operations": len(logs),
                    "successful_operations": len(
                        [l for l in logs if l.status == "success"],
                    ),
                    "failed_operations": len([l for l in logs if l.status == "error"]),
                },
                "integrations": [],
                "data_volume": {},
                "performance_metrics": {},
                "recommendations": [],
            }

            # Add integration details
            for integration in integrations:
                integration_logs = [
                    l for l in logs if l.integration_id == integration.id
                ]
                report["integrations"].append(
                    {
                        "integration_id": str(integration.id),
                        "software_type": integration.software_type,
                        "status": integration.status,
                        "sync_operations": len(integration_logs),
                        "success_rate": len(
                            [l for l in integration_logs if l.status == "success"],
                        )
                        / len(integration_logs)
                        * 100
                        if integration_logs
                        else 0,
                    },
                )

            # Calculate performance metrics
            if logs:
                avg_duration = sum(l.duration_ms or 0 for l in logs) / len(logs)
                report["performance_metrics"] = {
                    "average_sync_duration_ms": avg_duration,
                    "total_data_transferred": len(logs),  # Simplified metric
                    "peak_sync_hour": self._calculate_peak_sync_hour(logs),
                }

            return report

        except Exception as e:
            logger.error(f"Error generating integration report: {e}")
            raise UniversalLegalConnectorException(
                f"Failed to generate integration report: {e!s}",
            )

    def _calculate_peak_sync_hour(self, logs: List) -> int:
        """Calculate the hour with most sync activity."""
        hour_counts = {}
        for log in logs:
            hour = log.created_at.hour
            hour_counts[hour] = hour_counts.get(hour, 0) + 1

        return max(hour_counts.items(), key=lambda x: x[1])[0] if hour_counts else 0
