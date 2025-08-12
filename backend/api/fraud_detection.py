"""
Fraud Detection API endpoints
Advanced fraud detection and prevention for campaigns
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from core.database import get_db
from core.auth import get_current_user
from core.rate_limiter import rate_limit
from core.permissions import Permission, PermissionChecker
from models import User, Campaign
from services.fraud_detection_service import (
    fraud_detection_service,
    FraudType,
    RiskLevel
)


router = APIRouter(prefix="/api/v1/fraud")


@router.post("/detect")
@rate_limit(tier="premium")
async def detect_fraud(
    campaign_id: str,
    event_data: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.CAMPAIGN_VIEW])),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Analyze event for potential fraud
    Real-time fraud detection for campaign events
    """
    
    # Add workspace context
    event_data["workspace_id"] = current_user.workspace_id if hasattr(current_user, 'workspace_id') else None
    
    # Detect fraud
    result = await fraud_detection_service.detect_fraud(
        campaign_id=campaign_id,
        event_data=event_data,
        db=db
    )
    
    return {
        "status": "success",
        "data": result
    }


@router.get("/statistics")
@rate_limit(tier="standard")
async def get_fraud_statistics(
    campaign_id: Optional[str] = None,
    time_range: str = Query("24h", regex="^(1h|24h|7d|30d)$"),
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.ANALYTICS_VIEW])),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get fraud detection statistics
    Overview of fraud detection performance and metrics
    """
    
    workspace_id = current_user.workspace_id if hasattr(current_user, 'workspace_id') else None
    
    stats = await fraud_detection_service.get_fraud_statistics(
        campaign_id=campaign_id,
        workspace_id=workspace_id,
        time_range=time_range,
        db=db
    )
    
    return {
        "status": "success",
        "data": stats
    }


@router.get("/blocked-sources")
@rate_limit(tier="standard")
async def get_blocked_sources(
    source_type: Optional[str] = Query(None, regex="^(ip|domain|device|user_agent)$"),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.CAMPAIGN_VIEW]))
) -> Dict[str, Any]:
    """
    Get list of blocked traffic sources
    Sources blocked due to fraudulent activity
    """
    
    # Get blocked sources from cache
    blocked_sources = []
    
    if source_type == "ip" or not source_type:
        # Get blocked IPs
        from core.cache import cache_service
        blocked_ips = await cache_service.smembers("blocked_ips")
        
        for ip in list(blocked_ips)[:limit]:
            ip_data = await cache_service.get(f"blocked:ip:{ip}")
            if ip_data:
                import json
                data = json.loads(ip_data) if isinstance(ip_data, str) else ip_data
                blocked_sources.append({
                    "type": "ip",
                    "value": ip,
                    "reason": data.get("reason", "Fraud detected"),
                    "blocked_at": data.get("blocked_at"),
                    "fraud_score": data.get("fraud_score", 0)
                })
    
    if source_type == "domain" or not source_type:
        # Get blocked domains
        from core.cache import cache_service
        blocked_domains = await cache_service.smembers("blocked_domains")
        
        for domain in list(blocked_domains)[:limit]:
            domain_data = await cache_service.get(f"blocked:domain:{domain}")
            if domain_data:
                import json
                data = json.loads(domain_data) if isinstance(domain_data, str) else domain_data
                blocked_sources.append({
                    "type": "domain",
                    "value": domain,
                    "reason": data.get("reason", "Suspicious referrer"),
                    "blocked_at": data.get("blocked_at"),
                    "fraud_score": data.get("fraud_score", 0)
                })
    
    return {
        "status": "success",
        "data": {
            "blocked_sources": blocked_sources[:limit],
            "total": len(blocked_sources),
            "source_type": source_type or "all"
        }
    }


@router.post("/block-source")
@rate_limit(tier="standard")
async def block_traffic_source(
    source_type: str = Query(..., regex="^(ip|domain|device|user_agent)$"),
    source_value: str = Query(...),
    reason: str = Query(...),
    duration_hours: Optional[int] = Query(None, description="Block duration in hours. None = permanent"),
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.CAMPAIGN_EDIT])),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Manually block a traffic source
    Block specific IPs, domains, or other sources
    """
    
    from core.cache import cache_service
    from core.audit_logger import audit_logger
    
    # Prepare block data
    block_data = {
        "source_type": source_type,
        "source_value": source_value,
        "reason": reason,
        "blocked_by": str(current_user.id),
        "blocked_at": datetime.utcnow().isoformat(),
        "duration_hours": duration_hours
    }
    
    # Add to blocked list
    if source_type == "ip":
        await cache_service.sadd("blocked_ips", source_value)
        await cache_service.set(
            f"blocked:ip:{source_value}",
            block_data,
            ttl=duration_hours * 3600 if duration_hours else None
        )
    elif source_type == "domain":
        await cache_service.sadd("blocked_domains", source_value)
        await cache_service.set(
            f"blocked:domain:{source_value}",
            block_data,
            ttl=duration_hours * 3600 if duration_hours else None
        )
    
    # Log audit event
    await audit_logger.log_event(
        event_type="TRAFFIC_SOURCE_BLOCKED",
        user_id=str(current_user.id),
        resource_type=source_type,
        resource_id=source_value,
        details={
            "reason": reason,
            "duration_hours": duration_hours
        },
        db=db
    )
    
    return {
        "status": "success",
        "message": f"{source_type} '{source_value}' has been blocked",
        "data": block_data
    }


@router.delete("/unblock-source")
@rate_limit(tier="standard")
async def unblock_traffic_source(
    source_type: str = Query(..., regex="^(ip|domain|device|user_agent)$"),
    source_value: str = Query(...),
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.CAMPAIGN_EDIT])),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Unblock a traffic source
    Remove source from blocklist
    """
    
    from core.cache import cache_service
    from core.audit_logger import audit_logger
    
    # Remove from blocked list
    if source_type == "ip":
        await cache_service.srem("blocked_ips", source_value)
        await cache_service.delete(f"blocked:ip:{source_value}")
    elif source_type == "domain":
        await cache_service.srem("blocked_domains", source_value)
        await cache_service.delete(f"blocked:domain:{source_value}")
    
    # Log audit event
    await audit_logger.log_event(
        event_type="TRAFFIC_SOURCE_UNBLOCKED",
        user_id=str(current_user.id),
        resource_type=source_type,
        resource_id=source_value,
        db=db
    )
    
    return {
        "status": "success",
        "message": f"{source_type} '{source_value}' has been unblocked"
    }


@router.get("/risk-assessment/{campaign_id}")
@rate_limit(tier="premium")
async def get_campaign_risk_assessment(
    campaign_id: str,
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.CAMPAIGN_VIEW])),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get comprehensive risk assessment for a campaign
    AI-powered analysis of fraud patterns and risks
    """
    
    # Get campaign
    campaign = await db.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Check access
    if hasattr(current_user, 'workspace_id') and campaign.workspace_id != current_user.workspace_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get fraud statistics
    stats = await fraud_detection_service.get_fraud_statistics(
        campaign_id=campaign_id,
        time_range="7d"
    )
    
    # Use CrewAI for risk assessment
    from services.crewai_service import CrewAIService
    crewai = CrewAIService()
    
    ai_assessment = await crewai.process_request(
        agent_type="risk_analyst",
        request={
            "action": "assess_campaign_fraud_risk",
            "campaign_id": campaign_id,
            "fraud_statistics": stats,
            "campaign_data": {
                "name": campaign.name,
                "platform": campaign.platform.value,
                "daily_budget": campaign.daily_budget,
                "targeting": campaign.targeting
            }
        }
    )
    
    return {
        "status": "success",
        "data": {
            "campaign_id": campaign_id,
            "overall_risk_score": ai_assessment.get("risk_score", 0),
            "risk_level": ai_assessment.get("risk_level", "low"),
            "fraud_statistics": stats,
            "risk_factors": ai_assessment.get("risk_factors", []),
            "vulnerabilities": ai_assessment.get("vulnerabilities", []),
            "recommendations": ai_assessment.get("recommendations", []),
            "predicted_fraud_loss": ai_assessment.get("predicted_loss", 0),
            "assessment_date": datetime.utcnow().isoformat()
        }
    }


@router.post("/rules")
@rate_limit(tier="premium")
async def create_fraud_rule(
    rule_name: str,
    rule_type: FraudType,
    conditions: Dict[str, Any],
    action: str = Query(..., regex="^(block|flag|alert)$"),
    severity: RiskLevel = RiskLevel.MEDIUM,
    enabled: bool = True,
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.CAMPAIGN_EDIT])),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Create custom fraud detection rule
    Define custom rules for fraud detection
    """
    
    from core.cache import cache_service
    import uuid
    
    rule_id = str(uuid.uuid4())
    
    rule_data = {
        "id": rule_id,
        "name": rule_name,
        "type": rule_type.value,
        "conditions": conditions,
        "action": action,
        "severity": severity.value,
        "enabled": enabled,
        "created_by": str(current_user.id),
        "created_at": datetime.utcnow().isoformat(),
        "workspace_id": current_user.workspace_id if hasattr(current_user, 'workspace_id') else None
    }
    
    # Store rule
    await cache_service.set(
        f"fraud_rule:{rule_id}",
        rule_data,
        ttl=None  # Permanent
    )
    
    # Add to rules index
    await cache_service.sadd(
        f"fraud_rules:{rule_data['workspace_id']}",
        rule_id
    )
    
    return {
        "status": "success",
        "message": "Fraud detection rule created",
        "data": rule_data
    }


@router.get("/rules")
@rate_limit(tier="standard")
async def list_fraud_rules(
    rule_type: Optional[FraudType] = None,
    enabled_only: bool = True,
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.CAMPAIGN_VIEW]))
) -> Dict[str, Any]:
    """
    List fraud detection rules
    Get all custom fraud detection rules
    """
    
    from core.cache import cache_service
    import json
    
    workspace_id = current_user.workspace_id if hasattr(current_user, 'workspace_id') else None
    
    # Get all rules for workspace
    rule_ids = await cache_service.smembers(f"fraud_rules:{workspace_id}")
    
    rules = []
    for rule_id in rule_ids:
        rule_data = await cache_service.get(f"fraud_rule:{rule_id}")
        if rule_data:
            rule = json.loads(rule_data) if isinstance(rule_data, str) else rule_data
            
            # Apply filters
            if rule_type and rule["type"] != rule_type.value:
                continue
            if enabled_only and not rule.get("enabled", True):
                continue
            
            rules.append(rule)
    
    # Sort by creation date
    rules.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    
    return {
        "status": "success",
        "data": {
            "rules": rules,
            "total": len(rules)
        }
    }


@router.post("/report-false-positive")
@rate_limit(tier="standard")
async def report_false_positive(
    event_id: str,
    campaign_id: str,
    reason: str,
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.CAMPAIGN_VIEW])),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Report a false positive fraud detection
    Help improve fraud detection accuracy
    """
    
    from core.cache import cache_service
    
    feedback_data = {
        "event_id": event_id,
        "campaign_id": campaign_id,
        "feedback_type": "false_positive",
        "reason": reason,
        "reported_by": str(current_user.id),
        "reported_at": datetime.utcnow().isoformat()
    }
    
    # Store feedback
    await cache_service.set(
        f"fraud_feedback:{event_id}",
        feedback_data,
        ttl=86400 * 90  # 90 days
    )
    
    # Add to feedback queue for model retraining
    await cache_service.lpush(
        "fraud_feedback_queue",
        feedback_data
    )
    
    # Use feedback to improve models
    if await cache_service.llen("fraud_feedback_queue") >= 100:
        # Trigger model retraining
        from fastapi import BackgroundTasks
        background_tasks = BackgroundTasks()
        background_tasks.add_task(
            fraud_detection_service.train_fraud_models,
            db=db
        )
    
    return {
        "status": "success",
        "message": "Thank you for your feedback. This will help improve our fraud detection.",
        "data": feedback_data
    }


@router.get("/alerts")
@rate_limit(tier="standard")
async def get_fraud_alerts(
    status: Optional[str] = Query(None, regex="^(active|resolved|all)$"),
    risk_level: Optional[RiskLevel] = None,
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.ANALYTICS_VIEW]))
) -> Dict[str, Any]:
    """
    Get fraud detection alerts
    Real-time alerts for detected fraud
    """
    
    # In production, query from database
    # For now, return sample alerts
    
    alerts = [
        {
            "id": "alert_001",
            "campaign_id": "campaign_123",
            "campaign_name": "Summer Sale 2024",
            "alert_type": "click_fraud",
            "risk_level": "high",
            "status": "active",
            "detected_at": datetime.utcnow().isoformat(),
            "details": {
                "fraud_score": 0.85,
                "affected_clicks": 150,
                "suspicious_ips": 12,
                "estimated_loss": 375.00
            },
            "actions_taken": ["Blocked 12 IP addresses", "Paused suspicious placements"]
        },
        {
            "id": "alert_002",
            "campaign_id": "campaign_456",
            "campaign_name": "Brand Awareness Q1",
            "alert_type": "bot_traffic",
            "risk_level": "medium",
            "status": "resolved",
            "detected_at": (datetime.utcnow() - timedelta(hours=2)).isoformat(),
            "resolved_at": (datetime.utcnow() - timedelta(hours=1)).isoformat(),
            "details": {
                "fraud_score": 0.65,
                "bot_percentage": 15.5,
                "affected_impressions": 5000
            },
            "actions_taken": ["Enabled bot filtering", "Excluded suspicious user agents"]
        }
    ]
    
    # Apply filters
    if status and status != "all":
        alerts = [a for a in alerts if a["status"] == status]
    if risk_level:
        alerts = [a for a in alerts if a["risk_level"] == risk_level.value]
    
    return {
        "status": "success",
        "data": {
            "alerts": alerts[:limit],
            "total": len(alerts),
            "active_count": len([a for a in alerts if a["status"] == "active"]),
            "filters": {
                "status": status,
                "risk_level": risk_level.value if risk_level else None
            }
        }
    }


@router.post("/whitelist")
@rate_limit(tier="standard")
async def add_to_whitelist(
    source_type: str = Query(..., regex="^(ip|domain|device|user_agent)$"),
    source_value: str = Query(...),
    reason: str = Query(...),
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.CAMPAIGN_EDIT])),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Add source to whitelist
    Prevent false positives by whitelisting trusted sources
    """
    
    from core.cache import cache_service
    from core.audit_logger import audit_logger
    
    whitelist_data = {
        "source_type": source_type,
        "source_value": source_value,
        "reason": reason,
        "added_by": str(current_user.id),
        "added_at": datetime.utcnow().isoformat()
    }
    
    # Add to whitelist
    whitelist_key = f"whitelist:{source_type}s"
    await cache_service.sadd(whitelist_key, source_value)
    await cache_service.set(
        f"whitelist:{source_type}:{source_value}",
        whitelist_data,
        ttl=None  # Permanent
    )
    
    # Remove from blocklist if present
    if source_type == "ip":
        await cache_service.srem("blocked_ips", source_value)
    elif source_type == "domain":
        await cache_service.srem("blocked_domains", source_value)
    
    # Log audit event
    await audit_logger.log_event(
        event_type="SOURCE_WHITELISTED",
        user_id=str(current_user.id),
        resource_type=source_type,
        resource_id=source_value,
        details={"reason": reason},
        db=db
    )
    
    return {
        "status": "success",
        "message": f"{source_type} '{source_value}' has been whitelisted",
        "data": whitelist_data
    }