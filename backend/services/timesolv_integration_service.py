"""TimeSolv Legal Time Tracking & Billing Integration Service.

Comprehensive integration with TimeSolv for:
- Time tracking and billing optimization
- Billable hour analysis and recommendations
- Project profitability tracking
- Resource allocation optimization
- Invoice automation and payment tracking
- Client profitability analysis
- Advanced reporting and analytics
- Integration with accounting systems

TimeSolv offers REST API access for custom integrations.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any, List
from uuid import UUID, uuid4

import httpx
from loguru import logger
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.law_firm import (
    FirmUser,
    Matter,
    TimeEntry,
)
from models.legal_software_integration import (
    ConflictResolution,
    DataType,
    IntegrationStatus,
    LegalSoftwareIntegration,
    LegalSoftwareSyncConfig,
    LegalSoftwareSyncLog,
    LegalSoftwareType,
    SyncDirection,
)
from services.notification_service import NotificationService


class TimeSolvAPIException(Exception):
    """Custom exception for TimeSolv API errors."""

    def __init__(
        self, message: str, status_code: int | None = None, response_data: dict = None
    ):
        self.message = message
        self.status_code = status_code
        self.response_data = response_data
        super().__init__(self.message)


class TimeSolvIntegrationService:
    """Service for integrating with TimeSolv time tracking and billing software."""

    # TimeSolv API endpoints
    API_BASE_URL = "https://api.timesolv.com/v1"
    AUTH_BASE_URL = "https://api.timesolv.com/oauth"
    APPS_PORTAL = "https://apps.timesolv.com"

    # Data type mapping between HODOS and TimeSolv
    TIMESOLV_FIELD_MAPPINGS = {
        "clients": {
            "hodos_to_timesolv": {
                "first_name": "first_name",
                "last_name": "last_name",
                "middle_name": "middle_name",
                "email": "email",
                "phone": "phone",
                "address_line1": "address1",
                "address_line2": "address2",
                "city": "city",
                "state": "state",
                "postal_code": "zip",
                "country": "country",
                "business_name": "company",
            },
            "timesolv_to_hodos": {
                "first_name": "first_name",
                "last_name": "last_name",
                "middle_name": "middle_name",
                "email": "email",
                "phone": "phone",
                "address1": "address_line1",
                "address2": "address_line2",
                "city": "city",
                "state": "state",
                "zip": "postal_code",
                "country": "country",
                "company": "business_name",
            },
        },
        "matters": {
            "hodos_to_timesolv": {
                "matter_name": "name",
                "description": "description",
                "matter_number": "number",
                "opened_date": "date_opened",
                "closed_date": "date_closed",
                "billing_type": "billing_type",
                "hourly_rate": "default_rate",
            },
            "timesolv_to_hodos": {
                "name": "matter_name",
                "description": "description",
                "number": "matter_number",
                "date_opened": "opened_date",
                "date_closed": "closed_date",
                "billing_type": "billing_type",
                "default_rate": "hourly_rate",
            },
        },
        "time_entries": {
            "hodos_to_timesolv": {
                "entry_date": "date",
                "hours": "hours",
                "hourly_rate": "rate",
                "description": "description",
                "is_billable": "billable",
                "task_category": "activity_code",
                "start_time": "start_time",
                "end_time": "end_time",
            },
            "timesolv_to_hodos": {
                "date": "entry_date",
                "hours": "hours",
                "rate": "hourly_rate",
                "description": "description",
                "billable": "is_billable",
                "activity_code": "task_category",
                "start_time": "start_time",
                "end_time": "end_time",
            },
        },
        "invoices": {
            "hodos_to_timesolv": {
                "invoice_number": "number",
                "invoice_date": "date",
                "due_date": "due_date",
                "total_amount": "total",
                "status": "status",
                "payment_terms": "terms",
            },
            "timesolv_to_hodos": {
                "number": "invoice_number",
                "date": "invoice_date",
                "due_date": "due_date",
                "total": "total_amount",
                "status": "status",
                "terms": "payment_terms",
            },
        },
    }

    def __init__(self):
        self.http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10),
        )
        self.notification_service = NotificationService()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.http_client.aclose()

    async def setup_integration(
        self,
        firm_id: UUID,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        db: AsyncSession,
        created_by: UUID | None = None,
    ) -> Dict[str, Any]:
        """Setup new TimeSolv integration for a law firm."""
        try:
            # Check if integration already exists
            existing = await db.execute(
                select(LegalSoftwareIntegration).where(
                    and_(
                        LegalSoftwareIntegration.firm_id == firm_id,
                        LegalSoftwareIntegration.software_type
                        == LegalSoftwareType.TIMESOLV,
                    ),
                ),
            )

            if existing.scalar_one_or_none():
                raise TimeSolvAPIException(
                    "TimeSolv integration already exists for this firm",
                )

            # Create integration record
            integration = LegalSoftwareIntegration(
                firm_id=firm_id,
                software_type=LegalSoftwareType.TIMESOLV,
                integration_name="TimeSolv Time Tracking & Billing",
                description="Integration with TimeSolv for advanced time tracking, billing optimization, and profitability analysis",
                api_base_url=self.API_BASE_URL,
                api_version="v1",
                auth_type="oauth2",
                client_id=client_id,
                client_secret=client_secret,
                scope="read write",
                status=IntegrationStatus.PENDING,
                created_by=created_by,
            )

            db.add(integration)
            await db.flush()

            # Create default sync configurations focused on time tracking and billing
            default_syncs = [
                {
                    "data_type": DataType.CLIENTS,
                    "sync_direction": SyncDirection.BIDIRECTIONAL,
                    "conflict_resolution": ConflictResolution.MANUAL_REVIEW,
                    "batch_size": 50,
                },
                {
                    "data_type": DataType.MATTERS,
                    "sync_direction": SyncDirection.BIDIRECTIONAL,
                    "conflict_resolution": ConflictResolution.NEWEST_WINS,
                    "batch_size": 25,
                },
                {
                    "data_type": DataType.TIME_ENTRIES,
                    "sync_direction": SyncDirection.BIDIRECTIONAL,
                    "conflict_resolution": ConflictResolution.TIMESOLV_MASTER,
                    "batch_size": 200,  # Higher batch for time entries
                },
                {
                    "data_type": DataType.INVOICES,
                    "sync_direction": SyncDirection.FROM_LEGAL_SOFTWARE,
                    "conflict_resolution": ConflictResolution.LEGAL_SOFTWARE_WINS,
                    "batch_size": 50,
                },
                {
                    "data_type": DataType.BILLING_RATES,
                    "sync_direction": SyncDirection.FROM_LEGAL_SOFTWARE,
                    "conflict_resolution": ConflictResolution.LEGAL_SOFTWARE_WINS,
                    "batch_size": 100,
                },
            ]

            for sync_config in default_syncs:
                config = LegalSoftwareSyncConfig(
                    integration_id=integration.id,
                    **sync_config,
                )
                db.add(config)

            # Generate OAuth authorization URL
            auth_url = (
                f"{self.AUTH_BASE_URL}/authorize?"
                f"response_type=code&"
                f"client_id={client_id}&"
                f"redirect_uri={redirect_uri}&"
                f"scope=read write"
            )

            await db.commit()

            logger.info(f"TimeSolv integration setup initiated for firm {firm_id}")

            return {
                "success": True,
                "integration_id": str(integration.id),
                "authorization_url": auth_url,
                "status": IntegrationStatus.PENDING,
                "next_step": "Complete OAuth authorization",
                "setup_instructions": {
                    "step_1": "Register app at https://apps.timesolv.com/App/RegisterApp.aspx",
                    "step_2": "Copy client_id and client_secret from registration",
                    "step_3": "Complete OAuth flow with provided authorization URL",
                },
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Error setting up TimeSolv integration: {e}")
            raise TimeSolvAPIException(f"Failed to setup TimeSolv integration: {e!s}")

    async def complete_oauth_flow(
        self,
        integration_id: UUID,
        authorization_code: str,
        redirect_uri: str,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Complete OAuth flow and store access tokens."""
        try:
            # Get integration record
            result = await db.execute(
                select(LegalSoftwareIntegration).where(
                    LegalSoftwareIntegration.id == integration_id,
                ),
            )
            integration = result.scalar_one_or_none()

            if not integration:
                raise TimeSolvAPIException("Integration not found")

            # Exchange authorization code for access token
            token_data = {
                "grant_type": "authorization_code",
                "code": authorization_code,
                "redirect_uri": redirect_uri,
                "client_id": integration.client_id,
                "client_secret": integration.client_secret,
            }

            response = await self.http_client.post(
                f"{self.AUTH_BASE_URL}/token",
                data=token_data,
            )

            if response.status_code != 200:
                raise TimeSolvAPIException(
                    f"OAuth token exchange failed: {response.text}",
                    response.status_code,
                )

            token_response = response.json()

            # Update integration with tokens
            integration.access_token = token_response["access_token"]
            integration.refresh_token = token_response.get("refresh_token")
            integration.token_expires_at = datetime.now(UTC) + timedelta(
                seconds=token_response.get("expires_in", 3600),
            )
            integration.status = IntegrationStatus.ACTIVE
            integration.last_connection_test = datetime.now(UTC)

            # Test the connection
            test_result = await self._test_connection(integration)
            if not test_result["success"]:
                integration.status = IntegrationStatus.ERROR
                integration.last_error = test_result["error"]

            await db.commit()

            logger.info(
                f"TimeSolv OAuth flow completed for integration {integration_id}",
            )

            return {
                "success": True,
                "status": integration.status,
                "connection_test": test_result,
                "ready_for_sync": integration.status == IntegrationStatus.ACTIVE,
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Error completing TimeSolv OAuth flow: {e}")
            raise TimeSolvAPIException(f"Failed to complete OAuth: {e!s}")

    async def _test_connection(
        self,
        integration: LegalSoftwareIntegration,
    ) -> Dict[str, Any]:
        """Test connection to TimeSolv API."""
        try:
            headers = {
                "Authorization": f"Bearer {integration.access_token}",
                "Accept": "application/json",
            }

            # Test with a simple API call to get user/account info
            response = await self.http_client.get(
                f"{self.API_BASE_URL}/user",
                headers=headers,
            )

            if response.status_code == 200:
                user_data = response.json()
                return {
                    "success": True,
                    "user_info": user_data.get("user", {}),
                    "account_info": user_data.get("account", {}),
                    "connection_time": datetime.now(UTC).isoformat(),
                }
            else:
                return {
                    "success": False,
                    "error": f"Connection test failed: {response.status_code} - {response.text}",
                    "status_code": response.status_code,
                }

        except Exception as e:
            return {"success": False, "error": f"Connection test error: {e!s}"}

    async def sync_time_entries(
        self,
        integration_id: UUID,
        db: AsyncSession,
        batch_size: int = 200,
    ) -> Dict[str, Any]:
        """Synchronize time entries between HODOS and TimeSolv."""
        sync_session_id = uuid4()
        results = {
            "success": True,
            "sync_session_id": str(sync_session_id),
            "records_processed": 0,
            "records_created": 0,
            "records_updated": 0,
            "records_skipped": 0,
            "errors": [],
            "billing_analysis": {},
        }

        try:
            # Get integration and sync config
            integration_result = await db.execute(
                select(LegalSoftwareIntegration)
                .options(selectinload(LegalSoftwareIntegration.sync_configurations))
                .where(LegalSoftwareIntegration.id == integration_id),
            )
            integration = integration_result.scalar_one_or_none()

            if not integration or integration.status != IntegrationStatus.ACTIVE:
                raise TimeSolvAPIException("Integration not found or not active")

            # Get time entry sync configuration
            time_config = next(
                (
                    config
                    for config in integration.sync_configurations
                    if config.data_type == DataType.TIME_ENTRIES
                ),
                None,
            )

            if not time_config or not time_config.is_enabled:
                return {"success": True, "message": "Time entry sync not enabled"}

            # Refresh token if needed
            await self._refresh_token_if_needed(integration, db)

            headers = {
                "Authorization": f"Bearer {integration.access_token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            }

            # Sync from TimeSolv to HODOS (primary direction for time tracking)
            if time_config.sync_direction in [
                SyncDirection.BIDIRECTIONAL,
                SyncDirection.FROM_LEGAL_SOFTWARE,
            ]:
                timesolv_entries = await self._fetch_timesolv_time_entries(
                    headers,
                    batch_size,
                    time_config.date_range_days,
                )

                for timesolv_entry in timesolv_entries:
                    try:
                        await self._process_timesolv_time_entry(
                            timesolv_entry,
                            integration,
                            db,
                            sync_session_id,
                            results,
                        )
                        results["records_processed"] += 1
                    except Exception as e:
                        error_msg = f"Error processing TimeSolv time entry {timesolv_entry.get('id')}: {e!s}"
                        results["errors"].append(error_msg)
                        await self._log_sync_error(
                            integration.id,
                            DataType.TIME_ENTRIES,
                            "from_legal_software",
                            timesolv_entry.get("id"),
                            error_msg,
                            db,
                            sync_session_id,
                        )

            # Generate billing analysis
            results["billing_analysis"] = await self._analyze_billing_data(
                integration.firm_id,
                db,
            )

            # Update sync configuration
            time_config.last_sync_at = datetime.now(UTC)
            time_config.records_synced = results["records_processed"]
            time_config.records_failed = len(results["errors"])

            await db.commit()

            logger.info(
                f"Time entry sync completed for TimeSolv integration {integration_id}: {results}",
            )

            return results

        except Exception as e:
            await db.rollback()
            logger.error(f"Error in TimeSolv time entry sync: {e}")
            results["success"] = False
            results["errors"].append(str(e))
            return results

    async def _fetch_timesolv_time_entries(
        self, headers: dict, batch_size: int, date_range_days: int
    ) -> List[Dict]:
        """Fetch time entries from TimeSolv API."""
        time_entries = []
        page = 1
        has_more = True

        # Calculate date range for filtering
        end_date = datetime.now(UTC).date()
        start_date = end_date - timedelta(days=date_range_days)

        while has_more:
            response = await self.http_client.get(
                f"{self.API_BASE_URL}/time_entries",
                headers=headers,
                params={
                    "page": page,
                    "per_page": batch_size,
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                    "include": "matter,client,user",  # Include related data
                },
            )

            if response.status_code != 200:
                raise TimeSolvAPIException(
                    f"Failed to fetch TimeSolv time entries: {response.text}",
                    response.status_code,
                )

            data = response.json()
            page_entries = data.get("time_entries", [])
            time_entries.extend(page_entries)

            # Check pagination
            pagination = data.get("pagination", {})
            has_more = pagination.get("has_more", False)
            page += 1

            # Safety limit
            if page > 200:
                logger.warning("Reached page limit in TimeSolv time entry fetch")
                break

        return time_entries

    async def _process_timesolv_time_entry(
        self,
        timesolv_entry: dict,
        integration: LegalSoftwareIntegration,
        db: AsyncSession,
        sync_session_id: UUID,
        results: dict,
    ):
        """Process a single time entry from TimeSolv."""
        try:
            # Check if time entry already exists in HODOS
            timesolv_id = str(timesolv_entry["id"])

            # Find the associated matter and user
            matter_external_id = str(timesolv_entry.get("matter", {}).get("id", ""))
            user_external_id = str(timesolv_entry.get("user", {}).get("id", ""))

            # Get HODOS matter and user
            matter_result = await db.execute(
                select(Matter).where(
                    and_(
                        Matter.firm_id == integration.firm_id,
                        Matter.external_id == matter_external_id,
                    ),
                ),
            )
            matter = matter_result.scalar_one_or_none()

            user_result = await db.execute(
                select(FirmUser).where(
                    and_(
                        FirmUser.firm_id == integration.firm_id,
                        FirmUser.external_id == user_external_id,
                    ),
                ),
            )
            user = user_result.scalar_one_or_none()

            if not matter or not user:
                results["records_skipped"] += 1
                return  # Skip if we can't find the associated matter or user

            # Look for existing time entry
            existing_entry = await db.execute(
                select(TimeEntry).where(
                    and_(
                        TimeEntry.firm_id == integration.firm_id,
                        TimeEntry.external_id == timesolv_id,
                    ),
                ),
            )
            time_entry = existing_entry.scalar_one_or_none()

            # Map TimeSolv data to HODOS format
            entry_data = self._map_timesolv_time_entry_to_hodos(timesolv_entry)

            if time_entry:
                # Update existing time entry
                for field, value in entry_data.items():
                    if hasattr(time_entry, field):
                        setattr(time_entry, field, value)

                time_entry.updated_at = datetime.now(UTC)
                results["records_updated"] += 1
                operation = "update"

            else:
                # Create new time entry
                time_entry = TimeEntry(
                    firm_id=integration.firm_id,
                    matter_id=matter.id,
                    user_id=user.id,
                    external_id=timesolv_id,
                    **entry_data,
                )
                db.add(time_entry)
                results["records_created"] += 1
                operation = "create"

            await db.flush()

            # Log successful sync
            await self._log_sync_success(
                integration.id,
                DataType.TIME_ENTRIES,
                "from_legal_software",
                str(time_entry.id),
                timesolv_id,
                timesolv_entry,
                db,
                sync_session_id,
                operation,
            )

        except Exception as e:
            logger.error(
                f"Error processing TimeSolv time entry {timesolv_entry.get('id')}: {e}",
            )
            raise

    def _map_timesolv_time_entry_to_hodos(self, timesolv_entry: dict) -> Dict[str, Any]:
        """Map TimeSolv time entry data to HODOS format."""
        mappings = self.TIMESOLV_FIELD_MAPPINGS["time_entries"]["timesolv_to_hodos"]
        entry_data = {}

        for timesolv_field, hodos_field in mappings.items():
            value = timesolv_entry.get(timesolv_field)
            if value is not None:
                # Apply data transformations
                if hodos_field == "entry_date":
                    entry_data[hodos_field] = datetime.fromisoformat(
                        value.replace("Z", "+00:00"),
                    ).date()
                elif hodos_field in ["start_time", "end_time"]:
                    if value:
                        entry_data[hodos_field] = datetime.fromisoformat(
                            value.replace("Z", "+00:00"),
                        )
                elif hodos_field == "hourly_rate":
                    entry_data[hodos_field] = Decimal(str(value))
                elif hodos_field == "hours":
                    entry_data[hodos_field] = Decimal(str(value))
                else:
                    entry_data[hodos_field] = value

        # Calculate billed amount
        if "hours" in entry_data and "hourly_rate" in entry_data:
            entry_data["billed_amount"] = (
                entry_data["hours"] * entry_data["hourly_rate"]
            )

        return entry_data

    async def _analyze_billing_data(
        self,
        firm_id: UUID,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Analyze billing data and provide insights."""
        # This would generate comprehensive billing analytics
        # Implementation would include:
        # - Billable hour utilization rates
        # - Revenue per matter/client
        # - Attorney productivity metrics
        # - Collection efficiency
        # - Profitability analysis

        # Placeholder implementation
        return {
            "total_billable_hours": 0,
            "average_hourly_rate": 0,
            "utilization_rate": 0,
            "collection_rate": 0,
            "top_performing_matters": [],
            "underperforming_areas": [],
            "recommendations": [],
        }

    async def generate_profitability_report(
        self, integration_id: UUID, db: AsyncSession, date_range: dict
    ) -> Dict[str, Any]:
        """Generate detailed profitability report."""
        # Implementation for profitability analysis

    async def optimize_billing_rates(
        self, integration_id: UUID, db: AsyncSession
    ) -> dict[str, Any]:
        """Analyze and recommend optimal billing rates."""
        # Implementation for billing rate optimization
        pass

    async def sync_invoices(
        self,
        integration_id: UUID,
        db: AsyncSession,
        batch_size: int = 50,
    ) -> Dict[str, Any]:
        """Synchronize invoices from TimeSolv."""
        # Implementation for invoice synchronization

    async def _refresh_token_if_needed(
        self,
        integration: LegalSoftwareIntegration,
        db: AsyncSession,
    ) -> bool:
        """Refresh OAuth token if it's expired or will expire soon."""
        try:
            if not integration.token_expires_at:
                return True

            # Refresh if token expires within 5 minutes
            expires_soon = integration.token_expires_at <= datetime.now(
                UTC,
            ) + timedelta(minutes=5)

            if expires_soon and integration.refresh_token:
                token_data = {
                    "grant_type": "refresh_token",
                    "refresh_token": integration.refresh_token,
                    "client_id": integration.client_id,
                    "client_secret": integration.client_secret,
                }

                response = await self.http_client.post(
                    f"{self.AUTH_BASE_URL}/token",
                    data=token_data,
                )

                if response.status_code == 200:
                    token_response = response.json()
                    integration.access_token = token_response["access_token"]
                    integration.token_expires_at = datetime.now(UTC) + timedelta(
                        seconds=token_response.get("expires_in", 3600),
                    )
                    if "refresh_token" in token_response:
                        integration.refresh_token = token_response["refresh_token"]

                    await db.commit()
                    logger.info(
                        f"Refreshed token for TimeSolv integration {integration.id}",
                    )
                    return True
                else:
                    logger.error(f"Failed to refresh TimeSolv token: {response.text}")
                    integration.status = IntegrationStatus.ERROR
                    integration.last_error = "Token refresh failed"
                    await db.commit()
                    return False

            return True

        except Exception as e:
            logger.error(f"Error refreshing TimeSolv token: {e}")
            return False

    async def _log_sync_success(
        self,
        integration_id: UUID,
        data_type: DataType,
        direction: str,
        hodos_record_id: str,
        legal_software_record_id: str,
        record_data: dict,
        db: AsyncSession,
        sync_session_id: UUID,
        operation: str,
    ):
        """Log successful sync operation."""
        log_entry = LegalSoftwareSyncLog(
            integration_id=integration_id,
            sync_session_id=sync_session_id,
            data_type=data_type,
            operation=operation,
            direction=direction,
            hodos_record_id=hodos_record_id,
            legal_software_record_id=legal_software_record_id,
            record_data=record_data,
            status="success",
        )
        db.add(log_entry)

    async def _log_sync_error(
        self,
        integration_id: UUID,
        data_type: DataType,
        direction: str,
        record_id: str,
        error_message: str,
        db: AsyncSession,
        sync_session_id: UUID,
    ):
        """Log sync error."""
        log_entry = LegalSoftwareSyncLog(
            integration_id=integration_id,
            sync_session_id=sync_session_id,
            data_type=data_type,
            operation="sync",
            direction=direction,
            legal_software_record_id=record_id,
            status="error",
            error_message=error_message,
        )
        db.add(log_entry)

    async def get_integration_status(
        self,
        integration_id: UUID,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Get current status of TimeSolv integration."""
        try:
            result = await db.execute(
                select(LegalSoftwareIntegration)
                .options(selectinload(LegalSoftwareIntegration.sync_configurations))
                .where(LegalSoftwareIntegration.id == integration_id),
            )
            integration = result.scalar_one_or_none()

            if not integration:
                raise TimeSolvAPIException("Integration not found")

            # Get recent sync activity
            recent_logs = await db.execute(
                select(LegalSoftwareSyncLog)
                .where(LegalSoftwareSyncLog.integration_id == integration_id)
                .order_by(LegalSoftwareSyncLog.created_at.desc())
                .limit(10),
            )

            return {
                "integration_id": str(integration.id),
                "status": integration.status,
                "last_successful_sync": integration.last_successful_sync.isoformat()
                if integration.last_successful_sync
                else None,
                "last_error": integration.last_error,
                "error_count": integration.error_count,
                "sync_configurations": [
                    {
                        "data_type": config.data_type,
                        "enabled": config.is_enabled,
                        "sync_direction": config.sync_direction,
                        "last_sync": config.last_sync_at.isoformat()
                        if config.last_sync_at
                        else None,
                        "records_synced": config.records_synced,
                        "records_failed": config.records_failed,
                    }
                    for config in integration.sync_configurations
                ],
                "recent_activity": [
                    {
                        "data_type": log.data_type,
                        "operation": log.operation,
                        "status": log.status,
                        "created_at": log.created_at.isoformat(),
                        "error_message": log.error_message,
                    }
                    for log in recent_logs.scalars().all()
                ],
            }

        except Exception as e:
            logger.error(f"Error getting TimeSolv integration status: {e}")
            raise TimeSolvAPIException(f"Failed to get integration status: {e!s}")

    async def trigger_full_sync(
        self, integration_id: UUID, db: AsyncSession, data_types: list[str] = None
    ) -> Dict[str, Any]:
        """Trigger a full synchronization for specified data types."""
        results = {"success": True, "sync_results": {}, "errors": []}

        try:
            # Default to TimeSolv's primary strengths if none specified
            if not data_types:
                data_types = [
                    DataType.TIME_ENTRIES,
                    DataType.INVOICES,
                    DataType.BILLING_RATES,
                    DataType.CLIENTS,
                    DataType.MATTERS,
                ]

            # Execute syncs sequentially to avoid API rate limits
            if DataType.TIME_ENTRIES in data_types:
                time_results = await self.sync_time_entries(integration_id, db)
                results["sync_results"]["time_entries"] = time_results

            if DataType.INVOICES in data_types:
                invoice_results = await self.sync_invoices(integration_id, db)
                results["sync_results"]["invoices"] = invoice_results

            return results

        except Exception as e:
            logger.error(f"Error in TimeSolv full sync: {e}")
            results["success"] = False
            results["errors"].append(str(e))
            return results
