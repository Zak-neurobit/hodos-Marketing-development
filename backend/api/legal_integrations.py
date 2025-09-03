"""Legal Practice Management Software Integration API Endpoints.

Comprehensive API endpoints for managing legal software integrations:
- Setup and configuration for all supported legal software
- Real-time synchronization management
- Integration status monitoring and reporting
- Universal legal software discovery and connection
- Data mapping and conflict resolution
- Court calendar integration management
- Performance analytics and optimization recommendations

Supports Clio, MyCase, PracticePanther, TimeSolv, and universal connectors.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from loguru import logger
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.security import get_current_user
from models.legal_software_integration import (
    DataType,
    LegalSoftwareIntegration,
    LegalSoftwareType,
    SyncDirection,
)
from models.user import User
from services.clio_integration_service import ClioIntegrationService
from services.court_system_integration_service import CourtSystemIntegrationService
from services.mycase_integration_service import MyCaseIntegrationService
from services.practice_panther_integration_service import (
    PracticePantherIntegrationService,
)
from services.timesolv_integration_service import TimeSolvIntegrationService
from services.universal_legal_connector import UniversalLegalConnector

# Create router
router = APIRouter(prefix="/api/v1/legal-integrations", tags=["Legal Integrations"])


class IntegrationSetupRequest(BaseModel):
    """Request model for setting up legal software integration."""

    software_type: LegalSoftwareType = Field(
        ...,
        description="Type of legal software to integrate",
    )
    integration_name: str = Field(..., description="Custom name for the integration")
    client_id: str | None = Field(None, description="OAuth client ID")
    client_secret: str | None = Field(None, description="OAuth client secret")
    api_key: str | None = Field(None, description="API key for authentication")
    api_secret: str | None = Field(None, description="API secret for authentication")
    subdomain: str | None = Field(
        None,
        description="Subdomain for software like PracticePanther",
    )
    redirect_uri: str | None = Field(None, description="OAuth redirect URI")
    custom_config: dict[str, Any] | None = Field(
        None,
        description="Custom configuration options",
    )


class SyncConfigRequest(BaseModel):
    """Request model for configuring synchronization settings."""

    data_type: DataType = Field(..., description="Type of data to synchronize")
    sync_direction: SyncDirection = Field(
        SyncDirection.BIDIRECTIONAL,
        description="Direction of synchronization",
    )
    sync_frequency: str = Field("hourly", description="Frequency of synchronization")
    batch_size: int = Field(
        50,
        description="Batch size for sync operations",
        ge=1,
        le=1000,
    )
    is_enabled: bool = Field(True, description="Whether sync is enabled")
    auto_resolve_conflicts: bool = Field(
        False,
        description="Auto-resolve data conflicts",
    )


class TriggerSyncRequest(BaseModel):
    """Request model for triggering synchronization."""

    data_types: list[DataType] | None = Field(
        None,
        description="Specific data types to sync",
    )
    force_full_sync: bool = Field(False, description="Force a complete synchronization")


class CourtIntegrationRequest(BaseModel):
    """Request model for court calendar integration."""

    court_system: str = Field(
        ...,
        description="Court system type (pacer_federal, california_efiling, texas_efiling, florida_efiling, cmecf_federal)",
    )
    court_name: str = Field(..., description="Name of the court")
    jurisdiction: str = Field(..., description="Court jurisdiction")
    credentials: dict[str, str] = Field(
        ...,
        description="Authentication credentials (username/password for PACER, API key for e-filing)",
    )


class CourtCaseMonitoringRequest(BaseModel):
    """Request model for adding a case to court monitoring."""

    case_number: str = Field(..., description="Court case number")
    case_name: str = Field(..., description="Name/title of the case")
    judge_name: str | None = Field(None, description="Assigned judge name")
    matter_id: str | None = Field(None, description="Associated matter ID in HODOS")


class StatuteCalculationRequest(BaseModel):
    """Request model for statute of limitations calculation."""

    case_type: str = Field(
        ...,
        description="Type of case (personal_injury, contract, malpractice, etc.)",
    )
    jurisdiction: str = Field(..., description="Legal jurisdiction")
    incident_date: str = Field(..., description="Date of incident (ISO format)")


# Integration setup endpoints
@router.post("/setup", status_code=status.HTTP_201_CREATED)
async def setup_legal_integration(
    request: IntegrationSetupRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Setup a new legal practice management software integration."""
    try:
        logger.info(
            f"Setting up {request.software_type} integration for user {current_user.id}",
        )

        # Get user's firm ID (assuming user has a firm_id attribute)
        firm_id = getattr(current_user, "firm_id", None)
        if not firm_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User must be associated with a law firm",
            )

        # Prepare integration config
        integration_config = {
            "client_id": request.client_id,
            "client_secret": request.client_secret,
            "api_key": request.api_key,
            "api_secret": request.api_secret,
            "subdomain": request.subdomain,
            "redirect_uri": request.redirect_uri,
        }

        # Remove None values
        integration_config = {
            k: v for k, v in integration_config.items() if v is not None
        }

        # Use Universal Legal Connector for setup
        async with UniversalLegalConnector() as connector:
            result = await connector.setup_integration(
                firm_id=UUID(firm_id),
                software_type=request.software_type,
                integration_config=integration_config,
                db=db,
                created_by=current_user.id,
            )

        return {
            "success": True,
            "message": f"Successfully initiated {request.software_type} integration setup",
            "data": result,
        }

    except Exception as e:
        logger.error(f"Error setting up legal integration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to setup integration: {e!s}",
        ) from e


@router.get("/discover")
async def discover_legal_software(
    api_endpoint: str = Query(..., description="API endpoint to analyze"),
    authorization: str = Query(..., description="Authorization header value"),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Discover and analyze legal software capabilities from API endpoint."""
    try:
        logger.info(f"Discovering legal software at {api_endpoint}")

        auth_headers = {"Authorization": authorization}

        async with UniversalLegalConnector() as connector:
            discovery_results = await connector.discover_legal_software(
                api_endpoint,
                auth_headers,
            )

        return {
            "success": True,
            "message": "Legal software discovery completed",
            "data": discovery_results,
        }

    except Exception as e:
        logger.error(f"Error in legal software discovery: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to discover legal software: {e!s}",
        ) from e


@router.post("/{integration_id}/oauth/complete")
async def complete_oauth_flow(
    integration_id: UUID,
    authorization_code: str = Query(..., description="OAuth authorization code"),
    redirect_uri: str = Query(..., description="OAuth redirect URI"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Complete OAuth flow for legal software integration."""
    try:
        logger.info(f"Completing OAuth flow for integration {integration_id}")

        # Get integration to determine software type
        from sqlalchemy import select

        result = await db.execute(
            select(LegalSoftwareIntegration).where(
                LegalSoftwareIntegration.id == integration_id,
            ),
        )
        integration = result.scalar_one_or_none()

        if not integration:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Integration not found",
            )

        # Route to appropriate service based on software type
        software_type = LegalSoftwareType(integration.software_type)

        if software_type == LegalSoftwareType.CLIO:
            async with ClioIntegrationService() as service:
                result = await service.complete_oauth_flow(
                    integration_id,
                    authorization_code,
                    redirect_uri,
                    db,
                )
        elif software_type == LegalSoftwareType.MYCASE:
            async with MyCaseIntegrationService() as service:
                result = await service.complete_oauth_flow(
                    integration_id,
                    authorization_code,
                    redirect_uri,
                    db,
                )
        elif software_type == LegalSoftwareType.TIMESOLV:
            async with TimeSolvIntegrationService() as service:
                result = await service.complete_oauth_flow(
                    integration_id,
                    authorization_code,
                    redirect_uri,
                    db,
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"OAuth not supported for {software_type}",
            )

        return {
            "success": True,
            "message": "OAuth flow completed successfully",
            "data": result,
        }

    except Exception as e:
        logger.error(f"Error completing OAuth flow: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to complete OAuth flow: {e!s}",
        ) from e


# Integration management endpoints
@router.get("/")
async def list_integrations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """List all legal software integrations for the user's firm."""
    try:
        firm_id = getattr(current_user, "firm_id", None)
        if not firm_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User must be associated with a law firm",
            )

        from sqlalchemy import select
        from sqlalchemy.orm import selectinload

        result = await db.execute(
            select(LegalSoftwareIntegration)
            .where(LegalSoftwareIntegration.firm_id == firm_id)
            .options(selectinload(LegalSoftwareIntegration.sync_configurations))
            .order_by(LegalSoftwareIntegration.created_at.desc()),
        )
        integrations = result.scalars().all()

        integration_list = []
        for integration in integrations:
            integration_list.append(
                {
                    "id": str(integration.id),
                    "software_type": integration.software_type,
                    "integration_name": integration.integration_name,
                    "status": integration.status,
                    "last_successful_sync": integration.last_successful_sync.isoformat()
                    if integration.last_successful_sync
                    else None,
                    "last_error": integration.last_error,
                    "error_count": integration.error_count,
                    "created_at": integration.created_at.isoformat(),
                    "sync_configurations": [
                        {
                            "data_type": config.data_type,
                            "sync_direction": config.sync_direction,
                            "sync_frequency": config.sync_frequency,
                            "is_enabled": config.is_enabled,
                            "last_sync_at": config.last_sync_at.isoformat()
                            if config.last_sync_at
                            else None,
                        }
                        for config in integration.sync_configurations
                    ],
                },
            )

        return {
            "success": True,
            "data": {
                "integrations": integration_list,
                "total_count": len(integration_list),
            },
        }

    except Exception as e:
        logger.error(f"Error listing integrations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list integrations: {e!s}",
        ) from e


@router.get("/{integration_id}/status")
async def get_integration_status(
    integration_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Get detailed status for a specific legal software integration."""
    try:
        async with UniversalLegalConnector() as connector:
            status_data = await connector.get_integration_status(integration_id, db)

        return {
            "success": True,
            "data": status_data,
        }

    except Exception as e:
        logger.error(f"Error getting integration status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get integration status: {e!s}",
        ) from e


@router.post("/{integration_id}/sync")
async def trigger_sync(
    integration_id: UUID,
    request: TriggerSyncRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Trigger synchronization for a specific integration."""
    try:
        logger.info(f"Triggering sync for integration {integration_id}")

        # Get integration to determine software type
        from sqlalchemy import select

        result = await db.execute(
            select(LegalSoftwareIntegration).where(
                LegalSoftwareIntegration.id == integration_id,
            ),
        )
        integration = result.scalar_one_or_none()

        if not integration:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Integration not found",
            )

        # Route to appropriate service
        software_type = LegalSoftwareType(integration.software_type)

        if software_type == LegalSoftwareType.CLIO:
            async with ClioIntegrationService() as service:
                result = await service.trigger_full_sync(
                    integration_id,
                    db,
                    request.data_types,
                )
        elif software_type == LegalSoftwareType.MYCASE:
            async with MyCaseIntegrationService() as service:
                result = await service.trigger_full_sync(
                    integration_id,
                    db,
                    request.data_types,
                )
        elif software_type == LegalSoftwareType.PRACTICE_PANTHER:
            async with PracticePantherIntegrationService() as service:
                result = await service.trigger_full_sync(
                    integration_id,
                    db,
                    request.data_types,
                )
        elif software_type == LegalSoftwareType.TIMESOLV:
            async with TimeSolvIntegrationService() as service:
                result = await service.trigger_full_sync(
                    integration_id,
                    db,
                    request.data_types,
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Sync not supported for {software_type}",
            )

        return {
            "success": True,
            "message": "Synchronization triggered successfully",
            "data": result,
        }

    except Exception as e:
        logger.error(f"Error triggering sync: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to trigger sync: {e!s}",
        ) from e


@router.post("/sync-all")
async def sync_all_integrations(
    data_types: list[DataType] | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Trigger synchronization for all active integrations."""
    try:
        firm_id = getattr(current_user, "firm_id", None)
        if not firm_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User must be associated with a law firm",
            )

        logger.info(f"Triggering sync for all integrations for firm {firm_id}")

        async with UniversalLegalConnector() as connector:
            result = await connector.sync_all_integrations(
                UUID(firm_id),
                db,
                data_types,
            )

        return {
            "success": True,
            "message": "Synchronization triggered for all active integrations",
            "data": result,
        }

    except Exception as e:
        logger.error(f"Error syncing all integrations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to sync all integrations: {e!s}",
        ) from e


# Analytics and reporting endpoints
@router.get("/analytics/report")
async def generate_integration_report(
    start_date: str = Query(None, description="Start date (ISO format)"),
    end_date: str = Query(None, description="End date (ISO format)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Generate comprehensive integration analytics report."""
    try:
        firm_id = getattr(current_user, "firm_id", None)
        if not firm_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User must be associated with a law firm",
            )

        date_range = None
        if start_date and end_date:
            date_range = {
                "start_date": start_date,
                "end_date": end_date,
            }

        async with UniversalLegalConnector() as connector:
            report = await connector.generate_integration_report(
                UUID(firm_id),
                db,
                date_range,
            )

        return {
            "success": True,
            "data": report,
        }

    except Exception as e:
        logger.error(f"Error generating integration report: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate integration report: {e!s}",
        ) from e


@router.get("/{integration_id}/validate")
async def validate_integration_data(
    integration_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Validate data integrity for a specific integration."""
    try:
        async with UniversalLegalConnector() as connector:
            validation_results = await connector.validate_data_integrity(
                integration_id,
                db,
            )

        return {
            "success": True,
            "data": validation_results,
        }

    except Exception as e:
        logger.error(f"Error validating integration data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to validate integration data: {e!s}",
        ) from e


# Configuration endpoints
@router.put("/{integration_id}/sync-config")
async def update_sync_configuration(
    integration_id: UUID,
    configs: list[SyncConfigRequest],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Update synchronization configuration for an integration."""
    try:
        logger.info(f"Updating sync config for integration {integration_id}")

        from sqlalchemy import and_, select

        from models.legal_software_integration import LegalSoftwareSyncConfig

        updated_configs = []
        for config_request in configs:
            # Find existing config or create new one
            result = await db.execute(
                select(LegalSoftwareSyncConfig).where(
                    and_(
                        LegalSoftwareSyncConfig.integration_id == integration_id,
                        LegalSoftwareSyncConfig.data_type == config_request.data_type,
                    ),
                ),
            )
            sync_config = result.scalar_one_or_none()

            if sync_config:
                # Update existing config
                sync_config.sync_direction = config_request.sync_direction
                sync_config.sync_frequency = config_request.sync_frequency
                sync_config.batch_size = config_request.batch_size
                sync_config.is_enabled = config_request.is_enabled
                sync_config.updated_at = datetime.utcnow()
            else:
                # Create new config
                sync_config = LegalSoftwareSyncConfig(
                    integration_id=integration_id,
                    data_type=config_request.data_type,
                    sync_direction=config_request.sync_direction,
                    sync_frequency=config_request.sync_frequency,
                    batch_size=config_request.batch_size,
                    is_enabled=config_request.is_enabled,
                )
                db.add(sync_config)

            updated_configs.append(
                {
                    "data_type": sync_config.data_type,
                    "sync_direction": sync_config.sync_direction,
                    "sync_frequency": sync_config.sync_frequency,
                    "batch_size": sync_config.batch_size,
                    "is_enabled": sync_config.is_enabled,
                },
            )

        await db.commit()

        return {
            "success": True,
            "message": "Sync configuration updated successfully",
            "data": {"updated_configs": updated_configs},
        }

    except Exception as e:
        await db.rollback()
        logger.error(f"Error updating sync configuration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update sync configuration: {e!s}",
        ) from e


@router.delete("/{integration_id}")
async def delete_integration(
    integration_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Delete a legal software integration."""
    try:
        logger.info(f"Deleting integration {integration_id}")

        from sqlalchemy import delete, select

        # Check if integration exists and belongs to user's firm
        result = await db.execute(
            select(LegalSoftwareIntegration).where(
                LegalSoftwareIntegration.id == integration_id,
            ),
        )
        integration = result.scalar_one_or_none()

        if not integration:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Integration not found",
            )

        firm_id = getattr(current_user, "firm_id", None)
        if str(integration.firm_id) != str(firm_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )

        # Delete the integration (cascade will handle related records)
        await db.execute(
            delete(LegalSoftwareIntegration).where(
                LegalSoftwareIntegration.id == integration_id,
            ),
        )
        await db.commit()

        return {
            "success": True,
            "message": "Integration deleted successfully",
        }

    except Exception as e:
        await db.rollback()
        logger.error(f"Error deleting integration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete integration: {e!s}",
        ) from e


# Health check endpoint
# Court system integration endpoints
@router.post("/court-integration", status_code=status.HTTP_201_CREATED)
async def setup_court_integration(
    request: CourtIntegrationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Set up court system integration for calendar and deadline monitoring."""
    try:
        logger.info(
            f"Setting up {request.court_system} court integration for user {current_user.id}",
        )

        # Get user's firm ID
        firm_id = getattr(current_user, "firm_id", None)
        if not firm_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User must be associated with a law firm",
            )

        async with CourtSystemIntegrationService() as court_service:
            result = await court_service.setup_court_integration(
                firm_id=UUID(firm_id),
                court_system=request.court_system,
                court_name=request.court_name,
                jurisdiction=request.jurisdiction,
                credentials=request.credentials,
                db=db,
                created_by=current_user.id,
            )

        return {
            "success": True,
            "message": f"Successfully set up {request.court_system} integration",
            "data": result,
        }

    except Exception as e:
        logger.error(f"Error setting up court integration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to setup court integration: {e!s}",
        ) from e


@router.post("/court-integrations/{integration_id}/cases")
async def add_case_monitoring(
    integration_id: UUID,
    request: CourtCaseMonitoringRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Add a court case to monitoring for calendar updates."""
    try:
        logger.info(f"Adding case {request.case_number} to court monitoring")

        matter_id = UUID(request.matter_id) if request.matter_id else None

        async with CourtSystemIntegrationService() as court_service:
            result = await court_service.add_case_to_monitoring(
                integration_id=integration_id,
                case_number=request.case_number,
                case_name=request.case_name,
                judge_name=request.judge_name or "",
                matter_id=matter_id,
                db=db,
            )

        return {
            "success": True,
            "message": f"Successfully added case {request.case_number} to monitoring",
            "data": result,
        }

    except Exception as e:
        logger.error(f"Error adding case to monitoring: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add case to monitoring: {e!s}",
        ) from e


@router.post("/statute-calculation")
async def calculate_statute_of_limitations(
    request: StatuteCalculationRequest,
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Calculate statute of limitations for a case."""
    try:
        incident_date = datetime.fromisoformat(
            request.incident_date.replace("Z", "+00:00"),
        )

        async with CourtSystemIntegrationService() as court_service:
            calculation = await court_service.calculate_statute_of_limitations(
                case_type=request.case_type,
                jurisdiction=request.jurisdiction,
                incident_date=incident_date,
            )

        return {
            "success": True,
            "message": "Statute of limitations calculated",
            "data": calculation,
        }

    except Exception as e:
        logger.error(f"Error calculating statute of limitations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to calculate statute: {e!s}",
        ) from e


@router.get("/health")
async def health_check() -> dict[str, Any]:
    """Health check endpoint for legal integrations service."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "supported_software": [software.value for software in LegalSoftwareType],
        "supported_data_types": [data_type.value for data_type in DataType],
        "supported_court_systems": [
            "pacer_federal",
            "cmecf_federal",
            "california_efiling",
            "texas_efiling",
            "florida_efiling",
        ],
    }
