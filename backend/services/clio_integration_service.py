"""Clio Legal Practice Management Integration Service.

Comprehensive integration with Clio API for:
- Client and matter synchronization
- Time tracking and billing integration
- Document management connection
- Calendar and task synchronization
- Marketing attribution to case outcomes
- Real-time data synchronization with conflict resolution

Based on Clio API v4 with OAuth 2.0 authentication.
"""

from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar
from uuid import UUID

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


class ClioAPIError(Exception):
    """Custom exception for Clio API errors."""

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


class ClioIntegrationService:
    """Service for integrating with Clio practice management software."""

    # Clio API endpoints (v4)
    API_BASE_URL = "https://app.clio.com/api/v4"
    AUTH_BASE_URL = "https://app.clio.com/oauth"

    # Data type mapping between HODOS and Clio
    CLIO_FIELD_MAPPINGS: ClassVar[dict[str, Any]] = {
        "clients": {
            "hodos_to_clio": {
                "first_name": "first_name",
                "last_name": "last_name",
                "middle_name": "middle_name",
                "email": "primary_email_address",
                "phone": "primary_phone_number",
                "address_line1": "primary_address.street",
                "address_line2": "primary_address.street2",
                "city": "primary_address.city",
                "state": "primary_address.province",
                "postal_code": "primary_address.postal_code",
                "country": "primary_address.country",
                "business_name": "company",
                "client_type": "type",
            },
            "clio_to_hodos": {
                "first_name": "first_name",
                "last_name": "last_name",
                "middle_name": "middle_name",
                "primary_email_address": "email",
                "primary_phone_number": "phone",
                "primary_address.street": "address_line1",
                "primary_address.street2": "address_line2",
                "primary_address.city": "city",
                "primary_address.province": "state",
                "primary_address.postal_code": "postal_code",
                "primary_address.country": "country",
                "company": "business_name",
                "type": "client_type",
            },
        },
        "matters": {
            "hodos_to_clio": {
                "matter_name": "display_number",
                "description": "description",
                "practice_area": "practice_area",
                "status": "status",
                "opened_date": "open_date",
                "closed_date": "close_date",
                "billing_type": "billing_method",
            },
            "clio_to_hodos": {
                "display_number": "matter_name",
                "description": "description",
                "practice_area": "practice_area",
                "status": "status",
                "open_date": "opened_date",
                "close_date": "closed_date",
                "billing_method": "billing_type",
            },
        },
        "time_entries": {
            "hodos_to_clio": {
                "entry_date": "date",
                "hours": "quantity",
                "hourly_rate": "price",
                "description": "note",
                "is_billable": "billed",
            },
            "clio_to_hodos": {
                "date": "entry_date",
                "quantity": "hours",
                "price": "hourly_rate",
                "note": "description",
                "billed": "is_billable",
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
        """Set up new Clio integration for a law firm."""
        try:
            # Check if integration already exists
            existing = await db.execute(
                select(LegalSoftwareIntegration).where(
                    and_(
                        LegalSoftwareIntegration.firm_id == firm_id,
                        LegalSoftwareIntegration.software_type
                        == LegalSoftwareType.CLIO,
                    ),
                ),
            )

            if existing.scalar_one_or_none():
                raise ClioAPIError("Clio integration already exists for this firm")

            # Create integration record
            integration = LegalSoftwareIntegration(
                firm_id=firm_id,
                software_type=LegalSoftwareType.CLIO,
                integration_name="Clio Practice Management",
                description="Integration with Clio for client, matter, and time tracking synchronization",
                api_base_url=self.API_BASE_URL,
                api_version="v4",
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
                    "data_type": DataType.DOCUMENTS,
                    "sync_direction": SyncDirection.FROM_LEGAL_SOFTWARE,
                    "conflict_resolution": ConflictResolution.LEGAL_SOFTWARE_WINS,
                    "batch_size": 20,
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

            logger.info(f"Clio integration setup initiated for firm {firm_id}")

            return {
                "success": True,
                "integration_id": str(integration.id),
                "authorization_url": auth_url,
                "status": IntegrationStatus.PENDING,
                "next_step": "Complete OAuth authorization",
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Error setting up Clio integration: {e}")
            raise ClioAPIError(f"Failed to setup Clio integration: {e!s}")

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
                raise ClioAPIError("Integration not found")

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
                raise ClioAPIError(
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

            logger.info(f"Clio OAuth flow completed for integration {integration_id}")

            return {
                "success": True,
                "status": integration.status,
                "connection_test": test_result,
                "ready_for_sync": integration.status == IntegrationStatus.ACTIVE,
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Error completing OAuth flow: {e}")
            raise ClioAPIError(f"Failed to complete OAuth: {e!s}")

    async def _test_connection(
        self,
        integration: LegalSoftwareIntegration,
    ) -> dict[str, Any]:
        """Test connection to Clio API."""
        try:
            headers = {
                "Authorization": f"Bearer {integration.access_token}",
                "Accept": "application/json",
            }

            # Test with a simple API call to get user info
            response = await self.http_client.get(
                f"{self.API_BASE_URL}/users/who_am_i.json",
                headers=headers,
            )

            if response.status_code == 200:
                user_data = response.json()
                return {
                    "success": True,
                    "user_info": user_data.get("data", {}),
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
        """Synchronize clients between HODOS and Clio."""
        sync_session_id = UUID()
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
                raise ClioAPIError("Integration not found or not active")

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

            # Sync from Clio to HODOS
            if client_config.sync_direction in [
                SyncDirection.BIDIRECTIONAL,
                SyncDirection.FROM_LEGAL_SOFTWARE,
            ]:
                clio_clients = await self._fetch_clio_clients(headers, batch_size)

                for clio_client in clio_clients:
                    try:
                        await self._process_clio_client(
                            clio_client,
                            integration,
                            db,
                            sync_session_id,
                            results,
                        )
                        results["records_processed"] += 1
                    except Exception as e:
                        error_msg = f"Error processing Clio client {clio_client.get('id')}: {e!s}"
                        results["errors"].append(error_msg)
                        await self._log_sync_error(
                            integration.id,
                            DataType.CLIENTS,
                            "from_legal_software",
                            clio_client.get("id"),
                            error_msg,
                            db,
                            sync_session_id,
                        )

            # Sync from HODOS to Clio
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
                f"Client sync completed for integration {integration_id}: {results}",
            )

            return results

        except Exception as e:
            await db.rollback()
            logger.error(f"Error in client sync: {e}")
            results["success"] = False
            results["errors"].append(str(e))
            return results

    async def _fetch_clio_clients(self, headers: dict, batch_size: int) -> list[dict]:
        """Fetch clients from Clio API."""
        clients = []
        page = 1
        has_more = True

        while has_more:
            response = await self.http_client.get(
                f"{self.API_BASE_URL}/contacts.json",
                headers=headers,
                params={
                    "per_page": batch_size,
                    "page": page,
                    "type": "Person",  # Focus on individual clients
                },
            )

            if response.status_code != 200:
                raise ClioAPIError(
                    f"Failed to fetch Clio clients: {response.text}",
                    response.status_code,
                )

            data = response.json()
            page_clients = data.get("data", [])
            clients.extend(page_clients)

            # Check pagination
            meta = data.get("meta", {}).get("paging", {})
            has_more = meta.get("next") is not None
            page += 1

            # Safety limit to prevent infinite loops
            if page > 100:
                logger.warning("Reached page limit in Clio client fetch")
                break

        return clients

    async def _process_clio_client(
        self,
        clio_client: dict,
        integration: LegalSoftwareIntegration,
        db: AsyncSession,
        sync_session_id: UUID,
        results: dict,
    ):
        """Process a single client from Clio."""
        try:
            # Check if client already exists in HODOS
            clio_id = str(clio_client["id"])

            # Look for existing client by Clio ID or email
            existing_client = await db.execute(
                select(Client).where(
                    and_(
                        Client.firm_id == integration.firm_id,
                        or_(
                            Client.external_id == clio_id,
                            Client.email == clio_client.get("primary_email_address"),
                        ),
                    ),
                ),
            )
            client = existing_client.scalar_one_or_none()

            # Map Clio data to HODOS format
            client_data = self._map_clio_client_to_hodos(clio_client)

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
                    external_id=clio_id,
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
                clio_id,
                clio_client,
                db,
                sync_session_id,
                operation,
            )

        except Exception as e:
            logger.error(f"Error processing Clio client {clio_client.get('id')}: {e}")
            raise

    def _map_clio_client_to_hodos(self, clio_client: dict) -> dict[str, Any]:
        """Map Clio client data to HODOS client format."""
        mappings = self.CLIO_FIELD_MAPPINGS["clients"]["clio_to_hodos"]
        client_data = {}

        for clio_field, hodos_field in mappings.items():
            value = self._get_nested_value(clio_client, clio_field)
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
                "client_number": f"CLIO-{clio_client['id']}",
                "lead_source": LeadSource.OTHER,
                "is_active": True,
                "conflict_checked": False,
            },
        )

        return client_data

    def _get_nested_value(self, data: dict, path: str) -> Any:
        """Get value from nested dictionary using dot notation."""
        keys = path.split(".")
        value = data

        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return None

        return value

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
                        f"Refreshed token for Clio integration {integration.id}",
                    )
                    return True
                else:
                    logger.error(f"Failed to refresh token: {response.text}")
                    integration.status = IntegrationStatus.ERROR
                    integration.last_error = "Token refresh failed"
                    await db.commit()
                    return False

            return True

        except Exception as e:
            logger.error(f"Error refreshing token: {e}")
            return False

    async def sync_matters(
        self,
        integration_id: UUID,
        db: AsyncSession,
        batch_size: int = 25,
    ) -> dict[str, Any]:
        """Synchronize matters/cases between HODOS and Clio."""
        sync_session_id = UUID()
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
                raise ClioAPIError("Integration not found or not active")

            # Get matter sync configuration
            matter_config = next(
                (
                    config
                    for config in integration.sync_configurations
                    if config.data_type == DataType.MATTERS
                ),
                None,
            )

            if not matter_config or not matter_config.is_enabled:
                return {"success": True, "message": "Matter sync not enabled"}

            # Refresh token if needed
            await self._refresh_token_if_needed(integration, db)

            headers = {
                "Authorization": f"Bearer {integration.access_token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            }

            # Sync from Clio to HODOS
            if matter_config.sync_direction in [
                SyncDirection.BIDIRECTIONAL,
                SyncDirection.FROM_LEGAL_SOFTWARE,
            ]:
                clio_matters = await self._fetch_clio_matters(headers, batch_size)

                for clio_matter in clio_matters:
                    try:
                        await self._process_clio_matter(
                            clio_matter,
                            integration,
                            db,
                            sync_session_id,
                            results,
                        )
                        results["records_processed"] += 1
                    except Exception as e:
                        error_msg = f"Error processing Clio matter {clio_matter.get('id')}: {e!s}"
                        results["errors"].append(error_msg)
                        await self._log_sync_error(
                            integration.id,
                            DataType.MATTERS,
                            "from_legal_software",
                            clio_matter.get("id"),
                            error_msg,
                            db,
                            sync_session_id,
                        )

            # Update sync configuration
            matter_config.last_sync_at = datetime.now(UTC)
            matter_config.records_synced = results["records_processed"]
            matter_config.records_failed = len(results["errors"])

            await db.commit()

            logger.info(
                f"Matter sync completed for integration {integration_id}: {results}",
            )

            return results

        except Exception as e:
            await db.rollback()
            logger.error(f"Error in matter sync: {e}")
            results["success"] = False
            results["errors"].append(str(e))
            return results

    async def sync_time_entries(
        self,
        integration_id: UUID,
        db: AsyncSession,
        batch_size: int = 100,
    ) -> dict[str, Any]:
        """Synchronize time entries between HODOS and Clio."""
        sync_session_id = UUID()
        results = {
            "success": True,
            "sync_session_id": str(sync_session_id),
            "records_processed": 0,
            "records_created": 0,
            "records_updated": 0,
            "billable_hours_synced": 0,
            "total_billable_amount": 0,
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
                raise ClioAPIError("Integration not found or not active")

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

            # Sync from Clio to HODOS (last 30 days for time entries)
            if time_config.sync_direction in [
                SyncDirection.BIDIRECTIONAL,
                SyncDirection.FROM_LEGAL_SOFTWARE,
            ]:
                start_date = datetime.now(UTC) - timedelta(days=30)
                clio_time_entries = await self._fetch_clio_time_entries(
                    headers,
                    batch_size,
                    start_date,
                )

                for clio_entry in clio_time_entries:
                    try:
                        await self._process_clio_time_entry(
                            clio_entry,
                            integration,
                            db,
                            sync_session_id,
                            results,
                        )
                        results["records_processed"] += 1

                        # Track billable hours and amounts
                        if clio_entry.get("billed") and clio_entry.get("quantity"):
                            results["billable_hours_synced"] += float(
                                clio_entry["quantity"],
                            )
                            if clio_entry.get("price"):
                                results["total_billable_amount"] += float(
                                    clio_entry["price"],
                                ) * float(clio_entry["quantity"])

                    except Exception as e:
                        error_msg = f"Error processing Clio time entry {clio_entry.get('id')}: {e!s}"
                        results["errors"].append(error_msg)
                        await self._log_sync_error(
                            integration.id,
                            DataType.TIME_ENTRIES,
                            "from_legal_software",
                            clio_entry.get("id"),
                            error_msg,
                            db,
                            sync_session_id,
                        )

            # Update sync configuration
            time_config.last_sync_at = datetime.now(UTC)
            time_config.records_synced = results["records_processed"]
            time_config.records_failed = len(results["errors"])

            await db.commit()

            logger.info(
                f"Time entry sync completed for integration {integration_id}: {results}",
            )

            return results

        except Exception as e:
            await db.rollback()
            logger.error(f"Error in time entry sync: {e}")
            results["success"] = False
            results["errors"].append(str(e))
            return results

    async def _fetch_clio_matters(self, headers: dict, batch_size: int) -> list[dict]:
        """Fetch matters from Clio API."""
        matters = []
        page = 1
        has_more = True

        while has_more:
            response = await self.http_client.get(
                f"{self.API_BASE_URL}/matters.json",
                headers=headers,
                params={
                    "per_page": batch_size,
                    "page": page,
                },
            )

            if response.status_code != 200:
                raise ClioAPIError(
                    f"Failed to fetch Clio matters: {response.text}",
                    response.status_code,
                )

            data = response.json()
            page_matters = data.get("data", [])
            matters.extend(page_matters)

            # Check pagination
            meta = data.get("meta", {}).get("paging", {})
            has_more = meta.get("next") is not None
            page += 1

            # Safety limit
            if page > 100:
                logger.warning("Reached page limit in Clio matter fetch")
                break

        return matters

    async def _process_clio_matter(
        self,
        clio_matter: dict,
        integration: LegalSoftwareIntegration,
        db: AsyncSession,
        sync_session_id: UUID,
        results: dict,
    ):
        """Process a single matter from Clio."""
        try:
            # Import Matter model here to avoid circular imports
            from models.law_firm import Matter

            clio_id = str(clio_matter["id"])

            # Look for existing matter by Clio ID
            existing_matter = await db.execute(
                select(Matter).where(
                    and_(
                        Matter.firm_id == integration.firm_id,
                        Matter.external_id == clio_id,
                    ),
                ),
            )
            matter = existing_matter.scalar_one_or_none()

            # Map Clio data to HODOS format
            matter_data = self._map_clio_matter_to_hodos(clio_matter)

            if matter:
                # Update existing matter
                for field, value in matter_data.items():
                    if hasattr(matter, field):
                        setattr(matter, field, value)

                matter.updated_at = datetime.now(UTC)
                results["records_updated"] += 1
                operation = "update"

            else:
                # Create new matter
                matter = Matter(
                    firm_id=integration.firm_id,
                    external_id=clio_id,
                    **matter_data,
                )
                db.add(matter)
                results["records_created"] += 1
                operation = "create"

            await db.flush()

            # Log successful sync
            await self._log_sync_success(
                integration.id,
                DataType.MATTERS,
                "from_legal_software",
                str(matter.id),
                clio_id,
                clio_matter,
                db,
                sync_session_id,
                operation,
            )

        except Exception as e:
            logger.error(f"Error processing Clio matter {clio_matter.get('id')}: {e}")
            raise

    def _map_clio_matter_to_hodos(self, clio_matter: dict) -> dict[str, Any]:
        """Map Clio matter data to HODOS matter format."""
        from models.law_firm import MatterStatus, PracticeArea

        mappings = self.CLIO_FIELD_MAPPINGS["matters"]["clio_to_hodos"]
        matter_data = {}

        for clio_field, hodos_field in mappings.items():
            value = self._get_nested_value(clio_matter, clio_field)
            if value is not None:
                # Apply data transformations
                if hodos_field == "status":
                    # Map Clio status to HODOS status
                    status_mapping = {
                        "Open": MatterStatus.ACTIVE,
                        "Closed": MatterStatus.CLOSED,
                        "Pending": MatterStatus.PENDING,
                    }
                    matter_data[hodos_field] = status_mapping.get(
                        value,
                        MatterStatus.ACTIVE,
                    )
                elif hodos_field == "practice_area":
                    # Map practice area if available
                    area_mapping = {
                        "Personal Injury": PracticeArea.PERSONAL_INJURY,
                        "Criminal Law": PracticeArea.CRIMINAL,
                        "Family Law": PracticeArea.FAMILY,
                        "Corporate Law": PracticeArea.CORPORATE,
                        "Real Estate": PracticeArea.REAL_ESTATE,
                    }
                    matter_data[hodos_field] = area_mapping.get(
                        value,
                        PracticeArea.OTHER,
                    )
                elif hodos_field in ["opened_date", "closed_date"]:
                    matter_data[hodos_field] = (
                        datetime.fromisoformat(value.replace("Z", "+00:00"))
                        if value
                        else None
                    )
                else:
                    matter_data[hodos_field] = value

        # Set default values
        matter_data.update(
            {
                "matter_number": f"CLIO-{clio_matter['id']}",
                "is_active": clio_matter.get("status") != "Closed",
            },
        )

        return matter_data

    async def get_integration_status(
        self,
        integration_id: UUID,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Get current status of Clio integration."""
        try:
            result = await db.execute(
                select(LegalSoftwareIntegration)
                .options(selectinload(LegalSoftwareIntegration.sync_configurations))
                .where(LegalSoftwareIntegration.id == integration_id),
            )
            integration = result.scalar_one_or_none()

            if not integration:
                raise ClioAPIError("Integration not found")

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
            logger.error(f"Error getting integration status: {e}")
            raise ClioAPIError(f"Failed to get integration status: {e!s}")

    async def trigger_full_sync(
        self,
        integration_id: UUID,
        db: AsyncSession,
        data_types: list[str] | None = None,
    ) -> dict[str, Any]:
        """Trigger a full synchronization for specified data types."""
        results = {"success": True, "sync_results": {}, "errors": []}

        try:
            # Default to all enabled data types if none specified
            if not data_types:
                data_types = [DataType.CLIENTS, DataType.MATTERS, DataType.TIME_ENTRIES]

            # Execute syncs sequentially to avoid API rate limits
            if DataType.CLIENTS in data_types:
                client_results = await self.sync_clients(integration_id, db)
                results["sync_results"]["clients"] = client_results

            if DataType.MATTERS in data_types:
                matter_results = await self.sync_matters(integration_id, db)
                results["sync_results"]["matters"] = matter_results

            if DataType.TIME_ENTRIES in data_types:
                time_results = await self.sync_time_entries(integration_id, db)
                results["sync_results"]["time_entries"] = time_results

            return results

        except Exception as e:
            logger.error(f"Error in full sync: {e}")
            results["success"] = False
            results["errors"].append(str(e))
            return results
