"""Audit API endpoints."""

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import get_current_user
from core.audit_logger import (
    AuditEventType,
    AuditSeverity,
    audit_context,
    audit_logger,
)
from core.database import get_db
from core.rbac import Permission, admin_required, require_permission
from models import User, Workspace

router = APIRouter(prefix="/api/v1/audit")


@router.get("/events")
@require_permission(Permission.VIEW_AUDIT_LOGS)
async def search_audit_events(
    workspace_id: str | None = None,
    user_id: str | None = None,
    event_types: list[AuditEventType] | None = Query(None),
    severities: list[AuditSeverity] | None = Query(None),
    resource_type: str | None = None,
    resource_id: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    outcome: str | None = None,
    ip_address: str | None = None,
    search_query: str | None = None,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Search audit events with filters."""
    # Check permissions
    if workspace_id:
        workspace = await db.get(Workspace, workspace_id)
        if not workspace or (
            workspace.owner_id != current_user.id and not current_user.is_superuser
        ):
            raise HTTPException(status_code=403, detail="Access denied")
    elif not current_user.is_superuser:
        # Non-superusers can only see their own events
        user_id = str(current_user.id)

    # Log the search itself
    async with audit_context(
        event_type=AuditEventType.DATA_READ,
        action="search_audit_events",
        user_id=str(current_user.id),
        workspace_id=workspace_id,
        metadata={
            "filters": {
                "event_types": event_types,
                "severities": severities,
                "date_range": {
                    "start": start_date.isoformat() if start_date else None,
                    "end": end_date.isoformat() if end_date else None,
                },
            },
        },
    ):
        events = await audit_logger.search_events(
            workspace_id=workspace_id,
            user_id=user_id,
            event_types=event_types,
            severities=severities,
            resource_type=resource_type,
            resource_id=resource_id,
            start_date=start_date,
            end_date=end_date,
            outcome=outcome,
            ip_address=ip_address,
            search_query=search_query,
            limit=limit,
            offset=offset,
        )

    return {
        "total": len(events),
        "limit": limit,
        "offset": offset,
        "events": [event.dict() for event in events],
    }


@router.get("/events/{event_id}")
async def get_audit_event(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Get a specific audit event."""
    # Search for the event
    events = await audit_logger.search_events(limit=1)
    event = next((e for e in events if e.id == event_id), None)

    if not event:
        raise HTTPException(status_code=404, detail="Audit event not found")

    # Check permissions
    if event.workspace_id:
        workspace = await db.get(Workspace, event.workspace_id)
        if not workspace or (
            workspace.owner_id != current_user.id and not current_user.is_superuser
        ):
            raise HTTPException(status_code=403, detail="Access denied")
    elif event.user_id != str(current_user.id) and not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Access denied")

    return event.dict()


@router.get("/statistics")
async def get_audit_statistics(
    workspace_id: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Get audit event statistics."""
    # Check permissions
    if workspace_id:
        workspace = await db.get(Workspace, workspace_id)
        if not workspace or (
            workspace.owner_id != current_user.id and not current_user.is_superuser
        ):
            raise HTTPException(status_code=403, detail="Access denied")
    elif not current_user.is_superuser:
        # Get user's workspace
        workspace_id = getattr(current_user, "workspace_id", None)

    stats = await audit_logger.get_event_statistics(
        workspace_id=workspace_id,
        start_date=start_date,
        end_date=end_date,
    )

    return stats


@router.get("/user/{user_id}/activity")
async def get_user_activity(
    user_id: str,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Get activity log for a specific user."""
    # Check permissions
    if user_id != str(current_user.id) and not current_user.is_superuser:
        # Check if requesting user manages the target user's workspace
        target_user = await db.get(User, user_id)
        if not target_user:
            raise HTTPException(status_code=404, detail="User not found")

        if hasattr(target_user, "workspace_id") and hasattr(
            current_user,
            "workspace_id",
        ):
            if target_user.workspace_id != current_user.workspace_id:
                raise HTTPException(status_code=403, detail="Access denied")
        else:
            raise HTTPException(status_code=403, detail="Access denied")

    # Log the access
    await audit_logger.log_event(
        event_type=AuditEventType.DATA_READ,
        action="view_user_activity",
        user_id=str(current_user.id),
        resource_type="user",
        resource_id=user_id,
        metadata={"target_user_id": user_id},
    )

    events = await audit_logger.get_user_activity(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )

    return {
        "user_id": user_id,
        "total": len(events),
        "events": [event.dict() for event in events],
    }


@router.get("/suspicious-activity")
async def get_suspicious_activity(
    workspace_id: str | None = None,
    threshold: int = Query(5, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Detect and report suspicious activity patterns."""
    # Admin only
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")

    suspicious = await audit_logger.get_suspicious_activity(
        workspace_id=workspace_id,
        threshold=threshold,
    )

    # Log security review
    await audit_logger.log_event(
        event_type=AuditEventType.SECURITY_ALERT,
        action="review_suspicious_activity",
        user_id=str(current_user.id),
        severity=AuditSeverity.WARNING,
        metadata={
            "patterns_found": len(suspicious),
            "threshold": threshold,
        },
    )

    return {
        "workspace_id": workspace_id,
        "threshold": threshold,
        "patterns": suspicious,
    }


@router.get("/export")
async def export_audit_log(
    workspace_id: str,
    format: str = Query("json", pattern="^(json|csv)$"),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Export audit log for compliance purposes."""
    # Check permissions
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    # Log the export
    await audit_logger.log_event(
        event_type=AuditEventType.DATA_EXPORTED,
        action="export_audit_log",
        user_id=str(current_user.id),
        workspace_id=workspace_id,
        severity=AuditSeverity.WARNING,
        metadata={
            "format": format,
            "date_range": {
                "start": start_date.isoformat() if start_date else None,
                "end": end_date.isoformat() if end_date else None,
            },
        },
    )

    # Export data
    data = await audit_logger.export_audit_log(
        workspace_id=workspace_id,
        format=format,
        start_date=start_date,
        end_date=end_date,
    )

    # Set appropriate content type
    if format == "csv":
        media_type = "text/csv"
        filename = (
            f"audit_log_{workspace_id}_{datetime.now(UTC).strftime('%Y%m%d')}.csv"
        )
    else:
        media_type = "application/json"
        filename = (
            f"audit_log_{workspace_id}_{datetime.now(UTC).strftime('%Y%m%d')}.json"
        )

    return Response(
        content=data,
        media_type=media_type,
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
        },
    )


@router.post("/cleanup")
async def cleanup_old_events(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Manually trigger cleanup of old audit events."""
    # Admin only
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")

    # Log the cleanup
    await audit_logger.log_event(
        event_type=AuditEventType.SYSTEM_MAINTENANCE,
        action="cleanup_audit_events",
        user_id=str(current_user.id),
        severity=AuditSeverity.INFO,
    )

    deleted_count = await audit_logger.cleanup_old_events()

    return {
        "status": "completed",
        "deleted_count": deleted_count,
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/retention-policy")
async def get_retention_policy(
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Get current audit log retention policy."""
    return {
        "retention_days": audit_logger.retention_days,
        "buffer_size": audit_logger.buffer_size,
        "flush_interval": audit_logger.flush_interval,
    }


@router.post("/test-event")
async def create_test_event(
    event_type: AuditEventType,
    action: str,
    severity: AuditSeverity = AuditSeverity.INFO,
    metadata: dict[str, Any] | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Create a test audit event (admin only)."""
    # Admin only
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")

    event = await audit_logger.log_event(
        event_type=event_type,
        action=action,
        user_id=str(current_user.id),
        severity=severity,
        metadata=metadata or {"test": True},
    )

    return {
        "status": "created",
        "event": event.dict(),
    }
