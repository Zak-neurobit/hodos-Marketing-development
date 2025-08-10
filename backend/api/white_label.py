"""
White Label API Endpoints
Multi-tenant management, custom branding, and client portals
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel, Field, HttpUrl
from loguru import logger

from core.database import get_db
from models import (
    User, Agency, Client, ClientUser, ClientInvitation,
    WhiteLabelTemplate, ClientReport
)
from services.white_label_service import WhiteLabelService
from .auth import get_current_user

router = APIRouter()

# Global service instance
white_label_service = WhiteLabelService()


class CreateAgencyRequest(BaseModel):
    """Request to create an agency"""
    name: str = Field(..., min_length=3, max_length=100)
    slug: str = Field(..., min_length=3, max_length=50, regex="^[a-z0-9-]+$")
    plan_type: str = Field(default="starter", regex="^(starter|professional|enterprise)$")


class UpdateBrandingRequest(BaseModel):
    """Request to update agency branding"""
    logo_url: Optional[HttpUrl] = None
    favicon_url: Optional[HttpUrl] = None
    primary_color: Optional[str] = Field(None, regex="^#?[0-9A-Fa-f]{6}$")
    secondary_color: Optional[str] = Field(None, regex="^#?[0-9A-Fa-f]{6}$")
    custom_css: Optional[str] = None


class SetupDomainRequest(BaseModel):
    """Request to setup custom domain"""
    domain: str = Field(..., min_length=4, max_length=255)


class CreateClientRequest(BaseModel):
    """Request to create a client"""
    company_name: str = Field(..., min_length=2, max_length=100)
    contact_email: str = Field(..., regex="^[\\w\\.\\-]+@[\\w\\.\\-]+\\.\\w+$")
    contact_phone: Optional[str] = None
    allowed_platforms: Optional[List[str]] = Field(default=["facebook", "google", "tiktok", "linkedin"])
    permissions: Optional[Dict[str, bool]] = None
    budget_limits: Optional[Dict[str, int]] = None


class InviteUserRequest(BaseModel):
    """Request to invite user to client"""
    email: str = Field(..., regex="^[\\w\\.\\-]+@[\\w\\.\\-]+\\.\\w+$")
    role: str = Field(default="viewer", regex="^(viewer|editor|admin)$")


class CreateTemplateRequest(BaseModel):
    """Request to create white-label template"""
    name: str = Field(..., min_length=3, max_length=100)
    type: str = Field(..., regex="^(email|report|dashboard)$")
    content: str
    variables: Optional[Dict[str, Any]] = None
    is_default: bool = Field(default=False)


class ScheduleReportRequest(BaseModel):
    """Request to schedule client report"""
    name: str = Field(..., min_length=3, max_length=100)
    type: str = Field(..., regex="^(performance|roi|campaign|custom)$")
    frequency: str = Field(..., regex="^(daily|weekly|monthly)$")
    recipients: List[str]
    filters: Optional[Dict[str, Any]] = None
    include_sections: Optional[List[str]] = None


@router.post("/agencies/create")
async def create_agency(
    request: CreateAgencyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create a new agency account"""
    
    try:
        agency = await white_label_service.create_agency(
            owner=current_user,
            name=request.name,
            slug=request.slug,
            plan_type=request.plan_type,
            db=db
        )
        
        return {
            "agency_id": str(agency.id),
            "name": agency.name,
            "slug": agency.slug,
            "plan_type": agency.plan_type,
            "public_url": white_label_service.get_public_url(agency),
            "features": agency.features,
            "limits": {
                "max_clients": agency.max_clients,
                "max_users_per_client": agency.max_users_per_client
            }
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating agency: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agencies/my-agencies")
async def list_my_agencies(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[Dict[str, Any]]:
    """List agencies owned by current user"""
    
    result = await db.execute(
        select(Agency).where(
            and_(
                Agency.owner_id == current_user.id,
                Agency.is_active == True
            )
        )
    )
    agencies = result.scalars().all()
    
    return [
        {
            "agency_id": str(agency.id),
            "name": agency.name,
            "slug": agency.slug,
            "plan_type": agency.plan_type,
            "public_url": white_label_service.get_public_url(agency),
            "logo_url": agency.logo_url,
            "client_count": len(agency.clients),
            "is_verified": agency.is_verified
        }
        for agency in agencies
    ]


@router.put("/agencies/{agency_id}/branding")
async def update_agency_branding(
    agency_id: UUID,
    request: UpdateBrandingRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Update agency branding"""
    
    # Verify ownership
    result = await db.execute(
        select(Agency).where(
            and_(
                Agency.id == agency_id,
                Agency.owner_id == current_user.id
            )
        )
    )
    agency = result.scalar_one_or_none()
    
    if not agency:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        updated_agency = await white_label_service.update_agency_branding(
            agency_id=str(agency_id),
            branding=request.dict(exclude_unset=True),
            db=db
        )
        
        return {
            "agency_id": str(updated_agency.id),
            "branding": {
                "logo_url": updated_agency.logo_url,
                "favicon_url": updated_agency.favicon_url,
                "primary_color": updated_agency.primary_color,
                "secondary_color": updated_agency.secondary_color,
                "custom_css": bool(updated_agency.custom_css)
            }
        }
        
    except Exception as e:
        logger.error(f"Error updating branding: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agencies/{agency_id}/domain")
async def setup_custom_domain(
    agency_id: UUID,
    request: SetupDomainRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Setup custom domain for agency"""
    
    # Verify ownership
    result = await db.execute(
        select(Agency).where(
            and_(
                Agency.id == agency_id,
                Agency.owner_id == current_user.id
            )
        )
    )
    agency = result.scalar_one_or_none()
    
    if not agency:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Check if plan supports custom domain
    if not agency.features.get("custom_domain"):
        raise HTTPException(
            status_code=403,
            detail="Custom domain not available in your plan"
        )
    
    try:
        result = await white_label_service.setup_custom_domain(
            agency_id=str(agency_id),
            domain=request.domain,
            db=db
        )
        
        return result
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error setting up domain: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agencies/{agency_id}/clients")
async def create_client(
    agency_id: UUID,
    request: CreateClientRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create a new client under agency"""
    
    # Verify ownership
    result = await db.execute(
        select(Agency).where(
            and_(
                Agency.id == agency_id,
                Agency.owner_id == current_user.id
            )
        )
    )
    agency = result.scalar_one_or_none()
    
    if not agency:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        client = await white_label_service.create_client(
            agency_id=str(agency_id),
            client_data=request.dict(),
            db=db
        )
        
        return {
            "client_id": str(client.id),
            "company_name": client.company_name,
            "contact_email": client.contact_email,
            "workspace_id": str(client.workspace_id),
            "allowed_platforms": client.allowed_platforms,
            "permissions": {
                "can_view_analytics": client.can_view_analytics,
                "can_manage_campaigns": client.can_manage_campaigns,
                "can_manage_budget": client.can_manage_budget
            }
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating client: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agencies/{agency_id}/clients")
async def list_agency_clients(
    agency_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[Dict[str, Any]]:
    """List all clients for an agency"""
    
    # Verify ownership
    result = await db.execute(
        select(Agency).where(
            and_(
                Agency.id == agency_id,
                Agency.owner_id == current_user.id
            )
        )
    )
    agency = result.scalar_one_or_none()
    
    if not agency:
        raise HTTPException(status_code=403, detail="Access denied")
    
    result = await db.execute(
        select(Client).where(
            and_(
                Client.agency_id == agency_id,
                Client.is_active == True
            )
        )
    )
    clients = result.scalars().all()
    
    return [
        {
            "client_id": str(client.id),
            "company_name": client.company_name,
            "contact_email": client.contact_email,
            "workspace_id": str(client.workspace_id),
            "user_count": len(client.users),
            "created_at": client.created_at,
            "monthly_budget_limit": client.monthly_budget_limit,
            "is_active": client.is_active
        }
        for client in clients
    ]


@router.post("/clients/{client_id}/invite")
async def invite_client_user(
    client_id: UUID,
    request: InviteUserRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Invite user to client account"""
    
    # Verify access (must be agency owner or client admin)
    result = await db.execute(
        select(Client).where(Client.id == client_id)
    )
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Check if user is agency owner
    result = await db.execute(
        select(Agency).where(
            and_(
                Agency.id == client.agency_id,
                Agency.owner_id == current_user.id
            )
        )
    )
    is_agency_owner = result.scalar_one_or_none() is not None
    
    # Check if user is client admin
    result = await db.execute(
        select(ClientUser).where(
            and_(
                ClientUser.client_id == client_id,
                ClientUser.user_id == current_user.id,
                ClientUser.role == "admin"
            )
        )
    )
    is_client_admin = result.scalar_one_or_none() is not None
    
    if not (is_agency_owner or is_client_admin):
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        invitation = await white_label_service.invite_client_user(
            client_id=str(client_id),
            email=request.email,
            role=request.role,
            invited_by=current_user,
            db=db
        )
        
        return {
            "invitation_id": str(invitation.id),
            "email": invitation.email,
            "role": invitation.role,
            "expires_at": invitation.expires_at,
            "status": invitation.status
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error inviting user: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/invitations/accept")
async def accept_invitation(
    token: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Accept client invitation"""
    
    try:
        client_user = await white_label_service.accept_invitation(
            token=token,
            user=current_user,
            db=db
        )
        
        return {
            "client_id": str(client_user.client_id),
            "role": client_user.role,
            "permissions": client_user.permissions,
            "message": "Invitation accepted successfully"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error accepting invitation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/portal/{client_id}")
async def get_client_portal(
    client_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get client portal data"""
    
    try:
        portal_data = await white_label_service.get_client_portal_data(
            client_id=str(client_id),
            user_id=current_user.id,
            db=db
        )
        
        return portal_data
        
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting portal data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agencies/{agency_id}/templates")
async def create_template(
    agency_id: UUID,
    request: CreateTemplateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create white-label template"""
    
    # Verify ownership
    result = await db.execute(
        select(Agency).where(
            and_(
                Agency.id == agency_id,
                Agency.owner_id == current_user.id
            )
        )
    )
    agency = result.scalar_one_or_none()
    
    if not agency:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        template = await white_label_service.create_report_template(
            agency_id=str(agency_id),
            template_data=request.dict(),
            db=db
        )
        
        return {
            "template_id": str(template.id),
            "name": template.name,
            "type": template.type,
            "is_default": template.is_default,
            "created_at": template.created_at
        }
        
    except Exception as e:
        logger.error(f"Error creating template: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/clients/{client_id}/reports/schedule")
async def schedule_client_report(
    client_id: UUID,
    request: ScheduleReportRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Schedule automated report for client"""
    
    # Verify access
    result = await db.execute(
        select(Client).where(Client.id == client_id)
    )
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Verify user has access to schedule reports
    result = await db.execute(
        select(Agency).where(
            and_(
                Agency.id == client.agency_id,
                Agency.owner_id == current_user.id
            )
        )
    )
    has_access = result.scalar_one_or_none() is not None
    
    if not has_access:
        # Check if user is client admin
        result = await db.execute(
            select(ClientUser).where(
                and_(
                    ClientUser.client_id == client_id,
                    ClientUser.user_id == current_user.id,
                    ClientUser.role == "admin"
                )
            )
        )
        has_access = result.scalar_one_or_none() is not None
    
    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        report = await white_label_service.schedule_client_report(
            client_id=str(client_id),
            report_config=request.dict(),
            db=db
        )
        
        return {
            "report_id": str(report.id),
            "name": report.name,
            "type": report.type,
            "frequency": report.frequency,
            "recipients": report.recipients,
            "next_run": report.next_run,
            "is_active": report.is_active
        }
        
    except Exception as e:
        logger.error(f"Error scheduling report: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/plans")
async def list_available_plans(
    current_user: User = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List available white-label plans"""
    
    plans = [
        {
            "plan_type": "starter",
            "name": "Starter",
            "price": 299,
            "features": {
                "custom_branding": True,
                "client_portal": True,
                "white_label_reports": True,
                "custom_domain": False,
                "api_access": False,
                "priority_support": False
            },
            "limits": {
                "max_clients": 10,
                "max_users_per_client": 5
            }
        },
        {
            "plan_type": "professional",
            "name": "Professional",
            "price": 799,
            "features": {
                "custom_branding": True,
                "client_portal": True,
                "white_label_reports": True,
                "custom_domain": True,
                "api_access": True,
                "priority_support": False
            },
            "limits": {
                "max_clients": 50,
                "max_users_per_client": 20
            }
        },
        {
            "plan_type": "enterprise",
            "name": "Enterprise",
            "price": -1,  # Custom pricing
            "features": {
                "custom_branding": True,
                "client_portal": True,
                "white_label_reports": True,
                "custom_domain": True,
                "api_access": True,
                "priority_support": True,
                "sso": True,
                "dedicated_support": True
            },
            "limits": {
                "max_clients": -1,  # Unlimited
                "max_users_per_client": -1
            }
        }
    ]
    
    return plans