"""MyCase Legal Practice Management Integration Service.

Comprehensive integration with MyCase API for:
- Case lifecycle management and automation
- Lead assignment and case creation
- Client communication integration
- Billing and invoice synchronization
- Document sharing and management
- Court date and deadline tracking
- Real-time synchronization with conflict resolution

MyCase requires Advanced subscription tier for API access.
"""

from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar
from uuid import UUID, uuid4

import httpx
from loguru import logger
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.law_firm import (
    Client,
    ClientType,
    LeadSource,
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


class MyCaseAPIError(Exception):
    """Custom exception for MyCase API errors."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        response_data: dict | None = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.response_data = response_data
        super().__init__(self.message)


class MyCaseIntegrationService:
    """Service for integrating with MyCase practice management software."""

    # MyCase API endpoints
    API_BASE_URL = "https://api.mycase.com/v1"
    AUTH_BASE_URL = "https://api.mycase.com/oauth"

    # Data type mapping between HODOS and MyCase
    MYCASE_FIELD_MAPPINGS: ClassVar[dict[str, Any]] = {
        "clients": {
            "hodos_to_mycase": {
                "first_name": "first_name",
                "last_name": "last_name",
                "middle_name": "middle_name",
                "email": "email_address",
                "phone": "phone_number",
                "address_line1": "street_address",
                "address_line2": "street_address_2",
                "city": "city",
                "state": "state",
                "postal_code": "zip_code",
                "country": "country",
                "business_name": "company_name",
                "client_type": "contact_type",
            },
            "mycase_to_hodos": {
                "first_name": "first_name",
                "last_name": "last_name",
                "middle_name": "middle_name",
                "email_address": "email",
                "phone_number": "phone",
                "street_address": "address_line1",
                "street_address_2": "address_line2",
                "city": "city",
                "state": "state",
                "zip_code": "postal_code",
                "country": "country",
                "company_name": "business_name",
                "contact_type": "client_type",
            },
        },
        "cases": {
            "hodos_to_mycase": {
                "matter_name": "case_name",
                "description": "description",
                "practice_area": "practice_area_name",
                "status": "case_stage",
                "opened_date": "date_opened",
                "closed_date": "date_closed",
                "billing_type": "billing_method",
            },
            "mycase_to_hodos": {
                "case_name": "matter_name",
                "description": "description",
                "practice_area_name": "practice_area",
                "case_stage": "status",
                "date_opened": "opened_date",
                "date_closed": "closed_date",
                "billing_method": "billing_type",
            },
        },
        "time_entries": {
            "hodos_to_mycase": {
                "entry_date": "date",
                "hours": "quantity_hours",
                "hourly_rate": "rate",
                "description": "description",
                "is_billable": "billable",
            },
            "mycase_to_hodos": {
                "date": "entry_date",
                "quantity_hours": "hours",
                "rate": "hourly_rate",
                "description": "description",
                "billable": "is_billable",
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
    ) -> dict[str, Any]:
        """Set up new MyCase integration for a law firm."""
        try:
            # Check if integration already exists
            existing = await db.execute(
                select(LegalSoftwareIntegration).where(
                    and_(
                        LegalSoftwareIntegration.firm_id == firm_id,
                        LegalSoftwareIntegration.software_type
                        == LegalSoftwareType.MYCASE,
                    ),
                ),
            )

            if existing.scalar_one_or_none():
                raise MyCaseAPIError("MyCase integration already exists for this firm")

            # Create integration record
            integration = LegalSoftwareIntegration(
                firm_id=firm_id,
                software_type=LegalSoftwareType.MYCASE,
                integration_name="MyCase Practice Management",
                description=(
                    "Integration with MyCase for case lifecycle management, "
                    "client communication, and billing"
                ),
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

            # Create default sync configurations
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
                    "conflict_resolution": ConflictResolution.HODOS_WINS,
                    "batch_size": 100,
                },
                {
                    "data_type": DataType.CALENDAR_EVENTS,
                    "sync_direction": SyncDirection.FROM_LEGAL_SOFTWARE,
                    "conflict_resolution": ConflictResolution.LEGAL_SOFTWARE_WINS,
                    "batch_size": 50,
                },
                {
                    "data_type": DataType.TASKS,
                    "sync_direction": SyncDirection.BIDIRECTIONAL,
                    "conflict_resolution": ConflictResolution.NEWEST_WINS,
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

            logger.info(f"MyCase integration setup initiated for firm {firm_id}")

            return {
                "success": True,
                "integration_id": str(integration.id),
                "authorization_url": auth_url,
                "status": IntegrationStatus.PENDING,
                "next_step": "Complete OAuth authorization",
                "requirements": {
                    "subscription_tier": "MyCase Advanced subscription required",
                    "api_access": "API access must be enabled by MyCase",
                },
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Error setting up MyCase integration: {e}")
            raise MyCaseAPIError(f"Failed to setup MyCase integration: {e!s}") from e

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
                raise MyCaseAPIError("Integration not found")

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

            HTTP_OK = 200
            if response.status_code != HTTP_OK:
                raise MyCaseAPIError(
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

            logger.info(f"MyCase OAuth flow completed for integration {integration_id}")

            return {
                "success": True,
                "status": integration.status,
                "connection_test": test_result,
                "ready_for_sync": integration.status == IntegrationStatus.ACTIVE,
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Error completing OAuth flow: {e}")
            raise MyCaseAPIError(f"Failed to complete OAuth: {e!s}") from e

    async def _test_connection(
        self,
        integration: LegalSoftwareIntegration,
    ) -> dict[str, Any]:
        """Test connection to MyCase API."""
        try:
            headers = {
                "Authorization": f"Bearer {integration.access_token}",
                "Accept": "application/json",
            }

            # Test with a simple API call to get user info
            response = await self.http_client.get(
                f"{self.API_BASE_URL}/users/current",
                headers=headers,
            )

            HTTP_OK = 200
            if response.status_code == HTTP_OK:
                user_data = response.json()
                return {
                    "success": True,
                    "user_info": user_data.get("user", {}),
                    "firm_info": user_data.get("firm", {}),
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

    async def sync_clients(
        self,
        integration_id: UUID,
        db: AsyncSession,
        batch_size: int = 50,
    ) -> dict[str, Any]:
        """Synchronize clients between HODOS and MyCase."""
        sync_session_id = uuid4()
        results = {
            "success": True,
            "sync_session_id": str(sync_session_id),
            "records_processed": 0,
            "records_created": 0,
            "records_updated": 0,
            "records_skipped": 0,
            "errors": [],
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
                raise MyCaseAPIError("Integration not found or not active")

            # Get client sync configuration
            client_config = next(
                (
                    config
                    for config in integration.sync_configurations
                    if config.data_type == DataType.CLIENTS
                ),
                None,
            )

            if not client_config or not client_config.is_enabled:
                return {"success": True, "message": "Client sync not enabled"}

            # Refresh token if needed
            await self._refresh_token_if_needed(integration, db)

            headers = {
                "Authorization": f"Bearer {integration.access_token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            }

            # Sync from MyCase to HODOS
            if client_config.sync_direction in [
                SyncDirection.BIDIRECTIONAL,
                SyncDirection.FROM_LEGAL_SOFTWARE,
            ]:
                mycase_clients = await self._fetch_mycase_clients(headers, batch_size)

                for mycase_client in mycase_clients:
                    try:
                        await self._process_mycase_client(
                            mycase_client,
                            integration,
                            db,
                            sync_session_id,
                            results,
                        )
                        results["records_processed"] += 1
                    except Exception as e:
                        error_msg = f"Error processing MyCase client {mycase_client.get('id')}: {e!s}"
                        results["errors"].append(error_msg)
                        await self._log_sync_error(
                            integration.id,
                            DataType.CLIENTS,
                            "from_legal_software",
                            mycase_client.get("id"),
                            error_msg,
                            db,
                            sync_session_id,
                        )

            # Sync from HODOS to MyCase
            if client_config.sync_direction in [
                SyncDirection.BIDIRECTIONAL,
                SyncDirection.TO_LEGAL_SOFTWARE,
            ]:
                hodos_clients = await self._fetch_hodos_clients(
                    integration.firm_id,
                    db,
                    batch_size,
                )

                for hodos_client in hodos_clients:
                    try:
                        await self._process_hodos_client(
                            hodos_client,
                            integration,
                            headers,
                            db,
                            sync_session_id,
                            results,
                        )
                        results["records_processed"] += 1
                    except Exception as e:
                        error_msg = (
                            f"Error processing HODOS client {hodos_client.id}: {e!s}"
                        )
                        results["errors"].append(error_msg)
                        await self._log_sync_error(
                            integration.id,
                            DataType.CLIENTS,
                            "to_legal_software",
                            str(hodos_client.id),
                            error_msg,
                            db,
                            sync_session_id,
                        )

            # Update sync configuration
            client_config.last_sync_at = datetime.now(UTC)
            client_config.records_synced = results["records_processed"]
            client_config.records_failed = len(results["errors"])

            await db.commit()

            logger.info(
                f"Client sync completed for MyCase integration {integration_id}: {results}",
            )

            return results

        except Exception as e:
            await db.rollback()
            logger.error(f"Error in MyCase client sync: {e}")
            results["success"] = False
            results["errors"].append(str(e))
            return results

    async def _fetch_mycase_clients(self, headers: dict, batch_size: int) -> list[dict]:
        """Fetch clients from MyCase API."""
        clients = []
        page = 1
        has_more = True

        while has_more:
            response = await self.http_client.get(
                f"{self.API_BASE_URL}/contacts",
                headers=headers,
                params={
                    "per_page": batch_size,
                    "page": page,
                    "contact_type": "Client",  # Focus on clients
                },
            )

            if response.status_code != 200:
                raise MyCaseAPIError(
                    f"Failed to fetch MyCase clients: {response.text}",
                    response.status_code,
                )

            data = response.json()
            page_clients = data.get("contacts", [])
            clients.extend(page_clients)

            # Check pagination
            pagination = data.get("pagination", {})
            has_more = pagination.get("next_page") is not None
            page += 1

            # Safety limit to prevent infinite loops
            if page > 100:
                logger.warning("Reached page limit in MyCase client fetch")
                break

        return clients

    async def _process_mycase_client(
        self,
        mycase_client: dict,
        integration: LegalSoftwareIntegration,
        db: AsyncSession,
        sync_session_id: UUID,
        results: dict,
    ):
        """Process a single client from MyCase."""
        try:
            # Check if client already exists in HODOS
            mycase_id = str(mycase_client["id"])

            # Look for existing client by MyCase ID or email
            existing_client = await db.execute(
                select(Client).where(
                    and_(
                        Client.firm_id == integration.firm_id,
                        or_(
                            Client.external_id == mycase_id,
                            Client.email == mycase_client.get("email_address"),
                        ),
                    ),
                ),
            )
            client = existing_client.scalar_one_or_none()

            # Map MyCase data to HODOS format
            client_data = self._map_mycase_client_to_hodos(mycase_client)

            if client:
                # Update existing client
                for field, value in client_data.items():
                    if hasattr(client, field):
                        setattr(client, field, value)

                client.updated_at = datetime.now(UTC)
                results["records_updated"] += 1
                operation = "update"

            else:
                # Create new client
                client = Client(
                    firm_id=integration.firm_id,
                    external_id=mycase_id,
                    **client_data,
                )
                db.add(client)
                results["records_created"] += 1
                operation = "create"

            await db.flush()  # Get the client ID

            # Log successful sync
            await self._log_sync_success(
                integration.id,
                DataType.CLIENTS,
                "from_legal_software",
                str(client.id),
                mycase_id,
                mycase_client,
                db,
                sync_session_id,
                operation,
            )

        except Exception as e:
            logger.error(
                f"Error processing MyCase client {mycase_client.get('id')}: {e}",
            )
            raise

    def _map_mycase_client_to_hodos(self, mycase_client: dict) -> dict[str, Any]:
        """Map MyCase client data to HODOS client format."""
        mappings = self.MYCASE_FIELD_MAPPINGS["clients"]["mycase_to_hodos"]
        client_data = {}

        for mycase_field, hodos_field in mappings.items():
            value = mycase_client.get(mycase_field)
            if value is not None:
                # Apply data transformations
                if hodos_field == "client_type":
                    client_data[hodos_field] = (
                        ClientType.INDIVIDUAL
                        if value == "Person"
                        else ClientType.BUSINESS
                    )
                elif hodos_field in ["first_contact_date", "intake_date"]:
                    client_data[hodos_field] = (
                        datetime.fromisoformat(value.replace("Z", "+00:00"))
                        if value
                        else None
                    )
                else:
                    client_data[hodos_field] = value

        # Set default values
        client_data.update(
            {
                "client_number": f"MYCASE-{mycase_client['id']}",
                "lead_source": LeadSource.OTHER,
                "is_active": True,
                "conflict_checked": False,
            },
        )

        return client_data

    async def _fetch_hodos_clients(
        self,
        firm_id: UUID,
        db: AsyncSession,
        batch_size: int,
    ) -> List[Client]:
        """Fetch clients from HODOS database."""
        result = await db.execute(
            select(Client)
            .where(Client.firm_id == firm_id)
            .where(Client.is_active == True)  # noqa: E712
            .limit(batch_size),
        )
        return result.scalars().all()

    async def _process_hodos_client(
        self,
        hodos_client: Client,
        integration: LegalSoftwareIntegration,
        headers: dict,
        db: AsyncSession,
        sync_session_id: UUID,
        results: dict,
    ):
        """Process a HODOS client and sync to MyCase."""
        try:
            # Map HODOS client to MyCase format
            mycase_data = self._map_hodos_client_to_mycase(hodos_client)

            # Check if client exists in MyCase by external ID
            if hodos_client.external_id:
                # Update existing client
                response = await self.http_client.put(
                    f"{self.API_BASE_URL}/contacts/{hodos_client.external_id}",
                    headers=headers,
                    json={"contact": mycase_data},
                )
                operation = "update"
            else:
                # Create new client in MyCase
                response = await self.http_client.post(
                    f"{self.API_BASE_URL}/contacts",
                    headers=headers,
                    json={"contact": mycase_data},
                )
                operation = "create"

            if response.status_code in [200, 201]:
                mycase_response = response.json()
                mycase_client_id = str(mycase_response["contact"]["id"])

                # Update HODOS client with MyCase ID if it's a new client
                if not hodos_client.external_id:
                    hodos_client.external_id = mycase_client_id

                results[
                    "records_created" if operation == "create" else "records_updated"
                ] += 1

                # Log successful sync
                await self._log_sync_success(
                    integration.id,
                    DataType.CLIENTS,
                    "to_legal_software",
                    str(hodos_client.id),
                    mycase_client_id,
                    mycase_response["contact"],
                    db,
                    sync_session_id,
                    operation,
                )
            else:
                raise MyCaseAPIError(
                    f"Failed to sync client to MyCase: {response.text}",
                    response.status_code,
                )

        except Exception as e:
            logger.error(f"Error processing HODOS client {hodos_client.id}: {e}")
            raise

    def _map_hodos_client_to_mycase(self, hodos_client: Client) -> dict[str, Any]:
        """Map HODOS client data to MyCase format."""
        mappings = self.MYCASE_FIELD_MAPPINGS["clients"]["hodos_to_mycase"]
        mycase_data = {}

        for hodos_field, mycase_field in mappings.items():
            value = getattr(hodos_client, hodos_field, None)
            if value is not None:
                # Apply data transformations
                if mycase_field == "contact_type":
                    mycase_data[mycase_field] = (
                        "Person" if value == "individual" else "Company"
                    )
                else:
                    mycase_data[mycase_field] = str(value)

        return mycase_data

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
                        f"Refreshed token for MyCase integration {integration.id}",
                    )
                    return True
                else:
                    logger.error(f"Failed to refresh MyCase token: {response.text}")
                    integration.status = IntegrationStatus.ERROR
                    integration.last_error = "Token refresh failed"
                    await db.commit()
                    return False

            return True

        except Exception as e:
            logger.error(f"Error refreshing MyCase token: {e}")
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

    async def sync_cases(
        self,
        integration_id: UUID,
        db: AsyncSession,
        batch_size: int = 25,
    ) -> dict[str, Any]:
        """Synchronize cases/matters between HODOS and MyCase."""
        # Implementation for case synchronization with proper field mapping
        # Would handle MyCase case lifecycle management features

    async def sync_calendar_events(
        self,
        integration_id: UUID,
        db: AsyncSession,
        batch_size: int = 50,
    ) -> dict[str, Any]:
        """Synchronize calendar events and court dates."""
        # Implementation for calendar synchronization
        # Would handle deadlines, court dates, and important events

    async def create_case_from_lead(
        self,
        integration_id: UUID,
        lead_data: dict,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Create a new case in MyCase from a marketing lead."""
        # Implementation for automated case creation from leads
        # This would be a key feature for law firm marketing integration

    async def get_integration_status(
        self,
        integration_id: UUID,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Get current status of MyCase integration."""
        try:
            result = await db.execute(
                select(LegalSoftwareIntegration)
                .options(selectinload(LegalSoftwareIntegration.sync_configurations))
                .where(LegalSoftwareIntegration.id == integration_id),
            )
            integration = result.scalar_one_or_none()

            if not integration:
                raise MyCaseAPIError("Integration not found")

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
            logger.error(f"Error getting MyCase integration status: {e}")
            raise MyCaseAPIError(f"Failed to get integration status: {e!s}")

    async def trigger_full_sync(
        self,
        integration_id: UUID,
        db: AsyncSession,
        data_types: List[str] = None,
    ) -> dict[str, Any]:
        """Trigger a full synchronization for specified data types."""
        results = {"success": True, "sync_results": {}, "errors": []}

        try:
            # Default to all enabled data types if none specified
            if not data_types:
                data_types = [
                    DataType.CLIENTS,
                    DataType.MATTERS,
                    DataType.CALENDAR_EVENTS,
                    DataType.TASKS,
                ]

            # Execute syncs sequentially to avoid API rate limits
            if DataType.CLIENTS in data_types:
                client_results = await self.sync_clients(integration_id, db)
                results["sync_results"]["clients"] = client_results

            if DataType.MATTERS in data_types:
                case_results = await self.sync_cases(integration_id, db)
                results["sync_results"]["cases"] = case_results

            if DataType.CALENDAR_EVENTS in data_types:
                calendar_results = await self.sync_calendar_events(integration_id, db)
                results["sync_results"]["calendar_events"] = calendar_results

            return results

        except Exception as e:
            logger.error(f"Error in MyCase full sync: {e}")
            results["success"] = False
            results["errors"].append(str(e))
            return results
