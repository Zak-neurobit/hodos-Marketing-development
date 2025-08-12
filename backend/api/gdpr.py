"""
GDPR Compliance API endpoints
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, Response, File, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import json

from core.database import get_db
from core.auth import get_current_user
from core.rate_limiter import rate_limit
from models import User, Workspace
from services.gdpr_service import (
    gdpr_service,
    ConsentType,
    DataCategory,
    RequestType,
    RequestStatus
)


router = APIRouter(prefix="/api/v1/gdpr")


@router.post("/consent")
@rate_limit(tier="standard")
async def record_consent(
    consent_types: List[ConsentType],
    granted: bool,
    metadata: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Record user consent for data processing"""
    
    result = await gdpr_service.record_consent(
        user_id=str(current_user.id),
        consent_types=consent_types,
        granted=granted,
        metadata=metadata,
        db=db
    )
    
    return {
        "status": "success",
        "data": result
    }


@router.get("/consent")
@rate_limit(tier="standard")
async def get_consent_status(
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get current consent status for user"""
    
    consents = await gdpr_service.get_user_consents(str(current_user.id))
    
    return {
        "status": "success",
        "data": {
            "user_id": str(current_user.id),
            "consents": consents,
            "last_updated": datetime.utcnow().isoformat()
        }
    }


@router.post("/consent/withdraw")
@rate_limit(tier="standard")
async def withdraw_consent(
    consent_types: List[ConsentType],
    reason: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Withdraw previously given consent"""
    
    result = await gdpr_service.record_consent(
        user_id=str(current_user.id),
        consent_types=consent_types,
        granted=False,
        metadata={"reason": reason} if reason else None,
        db=db
    )
    
    return {
        "status": "success",
        "message": "Consent withdrawn successfully",
        "data": result
    }


@router.post("/request/{request_type}")
@rate_limit(tier="standard")
async def create_data_request(
    request_type: RequestType,
    details: Optional[str] = None,
    data_categories: Optional[List[DataCategory]] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create a GDPR data request (access, erasure, portability, etc.)"""
    
    # Check if user has pending requests of same type
    existing_requests = await cache_service.get(f"gdpr:user_requests:{current_user.id}")
    if existing_requests:
        requests = json.loads(existing_requests)
        for req_id in requests:
            req_data = await cache_service.get(f"gdpr:request:{req_id}")
            if req_data:
                req = json.loads(req_data)
                if (req["request_type"] == request_type.value and 
                    req["status"] in [RequestStatus.PENDING.value, RequestStatus.IN_PROGRESS.value]):
                    raise HTTPException(
                        status_code=400,
                        detail=f"You already have a pending {request_type.value} request"
                    )
    
    result = await gdpr_service.create_data_request(
        user_id=str(current_user.id),
        request_type=request_type,
        details=details,
        data_categories=data_categories,
        db=db
    )
    
    return {
        "status": "success",
        "message": f"Your {request_type.value} request has been submitted",
        "data": result
    }


@router.get("/requests")
@rate_limit(tier="standard")
async def get_user_requests(
    status: Optional[RequestStatus] = None,
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get user's GDPR requests"""
    
    user_requests = await cache_service.get(f"gdpr:user_requests:{current_user.id}")
    if not user_requests:
        return {
            "status": "success",
            "data": {
                "requests": [],
                "total": 0
            }
        }
    
    request_ids = json.loads(user_requests)
    requests = []
    
    for request_id in reversed(request_ids[-limit:]):
        request_data = await cache_service.get(f"gdpr:request:{request_id}")
        if request_data:
            request = json.loads(request_data)
            if not status or request["status"] == status.value:
                requests.append(request)
    
    return {
        "status": "success",
        "data": {
            "requests": requests,
            "total": len(requests)
        }
    }


@router.get("/request/{request_id}")
@rate_limit(tier="standard")
async def get_request_status(
    request_id: str,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get status of a specific GDPR request"""
    
    request_data = await cache_service.get(f"gdpr:request:{request_id}")
    if not request_data:
        raise HTTPException(status_code=404, detail="Request not found")
    
    request = json.loads(request_data)
    
    # Verify ownership
    if request["user_id"] != str(current_user.id):
        raise HTTPException(status_code=403, detail="Access denied")
    
    return {
        "status": "success",
        "data": request
    }


@router.get("/download/{file_id}")
@rate_limit(tier="standard")
async def download_export(
    file_id: str,
    current_user: User = Depends(get_current_user)
) -> FileResponse:
    """Download GDPR data export"""
    
    export_data = await cache_service.get(f"gdpr:export:{file_id}")
    if not export_data:
        raise HTTPException(status_code=404, detail="Export not found or expired")
    
    export = json.loads(export_data)
    
    # Verify ownership
    if export["user_id"] != str(current_user.id):
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Check expiry
    if datetime.fromisoformat(export["expires_at"]) < datetime.utcnow():
        raise HTTPException(status_code=410, detail="Export has expired")
    
    return FileResponse(
        path=export["file_path"],
        filename=f"gdpr_export_{current_user.id}.zip",
        media_type="application/zip"
    )


@router.get("/privacy-dashboard")
@rate_limit(tier="standard")
async def get_privacy_dashboard(
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get user's privacy dashboard"""
    
    dashboard = await gdpr_service.get_privacy_dashboard(str(current_user.id))
    
    return {
        "status": "success",
        "data": dashboard
    }


@router.post("/data-breach/report")
@rate_limit(tier="premium")
async def report_data_breach(
    affected_users: List[str],
    breach_type: str,
    description: str,
    occurred_at: datetime,
    detected_at: datetime,
    data_categories: List[DataCategory],
    severity: str = Query(..., regex="^(low|medium|high|critical)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Report a data breach (admin only)"""
    
    # Check admin permissions
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    breach_id = str(uuid4())
    
    # Store breach report
    breach_data = {
        "id": breach_id,
        "reported_by": str(current_user.id),
        "affected_users": affected_users,
        "breach_type": breach_type,
        "description": description,
        "occurred_at": occurred_at.isoformat(),
        "detected_at": detected_at.isoformat(),
        "reported_at": datetime.utcnow().isoformat(),
        "data_categories": [dc.value for dc in data_categories],
        "severity": severity,
        "status": "reported",
        "actions_taken": []
    }
    
    await cache_service.set(
        f"gdpr:breach:{breach_id}",
        json.dumps(breach_data),
        ttl=86400 * 365 * 7  # 7 years retention
    )
    
    # Log breach
    from core.audit_logger import audit_logger, AuditEventType, AuditSeverity
    await audit_logger.log_event(
        event_type=AuditEventType.SECURITY_BREACH_ATTEMPT,
        action="data_breach_reported",
        user_id=str(current_user.id),
        severity=AuditSeverity.CRITICAL,
        metadata=breach_data
    )
    
    # Use CrewAI to analyze breach and recommend actions
    from services.crewai_service import CrewAIService
    crewai = CrewAIService()
    
    agent_response = await crewai.process_request(
        agent_type="privacy_compliance",
        request={
            "action": "analyze_data_breach",
            "breach_data": breach_data
        }
    )
    
    # Notify affected users (async)
    asyncio.create_task(_notify_breach_victims(affected_users, breach_data))
    
    return {
        "status": "success",
        "data": {
            "breach_id": breach_id,
            "notification_deadline": (detected_at + timedelta(hours=72)).isoformat(),
            "recommended_actions": agent_response.get("recommendations", []),
            "regulatory_requirements": agent_response.get("regulatory_requirements", [])
        }
    }


@router.get("/compliance-report")
@rate_limit(tier="premium")
async def generate_compliance_report(
    workspace_id: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Generate GDPR compliance report for workspace"""
    
    # Check permissions
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or (workspace.owner_id != current_user.id and not current_user.is_superuser):
        raise HTTPException(status_code=403, detail="Access denied")
    
    report = await gdpr_service.generate_compliance_report(
        workspace_id=workspace_id,
        start_date=start_date,
        end_date=end_date
    )
    
    return {
        "status": "success",
        "data": report
    }


@router.post("/retention-policy")
@rate_limit(tier="premium")
async def update_retention_policy(
    data_category: DataCategory,
    retention_days: int = Query(..., ge=1, le=3650),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Update data retention policy (admin only)"""
    
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Update retention policy
    gdpr_service.data_retention_days[data_category] = retention_days
    
    # Log policy change
    from core.audit_logger import audit_logger, AuditEventType, AuditSeverity
    await audit_logger.log_event(
        event_type=AuditEventType.SYSTEM_CONFIG_CHANGED,
        action="retention_policy_updated",
        user_id=str(current_user.id),
        severity=AuditSeverity.WARNING,
        metadata={
            "data_category": data_category.value,
            "retention_days": retention_days
        }
    )
    
    return {
        "status": "success",
        "message": f"Retention policy updated for {data_category.value}",
        "data": {
            "data_category": data_category.value,
            "retention_days": retention_days,
            "effective_date": datetime.utcnow().isoformat()
        }
    }


@router.get("/data-mapping")
@rate_limit(tier="premium")
async def get_data_mapping(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get data mapping for workspace (what data is collected and where)"""
    
    # Check permissions
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or (workspace.owner_id != current_user.id and not current_user.is_superuser):
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Use CrewAI to analyze data collection
    from services.crewai_service import CrewAIService
    crewai = CrewAIService()
    
    agent_response = await crewai.process_request(
        agent_type="privacy_compliance",
        request={
            "action": "generate_data_mapping",
            "workspace_id": workspace_id
        }
    )
    
    return {
        "status": "success",
        "data": {
            "workspace_id": workspace_id,
            "data_mapping": agent_response.get("data_mapping", {}),
            "data_flows": agent_response.get("data_flows", []),
            "third_party_processors": agent_response.get("third_party_processors", []),
            "cross_border_transfers": agent_response.get("cross_border_transfers", []),
            "generated_at": datetime.utcnow().isoformat()
        }
    }


async def _notify_breach_victims(user_ids: List[str], breach_data: Dict[str, Any]):
    """Notify users affected by data breach"""
    
    # Implementation would send emails/notifications to affected users
    # This is a placeholder for the actual notification logic
    logger.info(f"Notifying {len(user_ids)} users about data breach {breach_data['id']}")


# Import cache service
from core.cache import cache_service
from uuid import uuid4
import asyncio