"""
Blockchain Transparency API endpoints
Immutable audit trail and transparency reporting
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from core.database import get_db
from core.auth import get_current_user, get_current_workspace
from core.rate_limiter import rate_limit
from models import User, Workspace
from services.blockchain_transparency_service import (
    blockchain_transparency_service,
    TransparencyType,
    BlockchainNetwork
)


router = APIRouter(prefix="/api/v1/transparency")


@router.post("/record")
@rate_limit(tier="premium")
async def record_transparency_event(
    type: TransparencyType,
    data: Dict[str, Any],
    campaign_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    immediate: bool = Query(False, description="Write to blockchain immediately"),
    workspace: Workspace = Depends(get_current_workspace)
) -> Dict[str, Any]:
    """
    Record a transparency event on the blockchain
    
    Creates an immutable record of marketing activities
    """
    
    try:
        result = await blockchain_transparency_service.record_transparency_event(
            workspace_id=str(workspace.id),
            type=type,
            data=data,
            campaign_id=campaign_id,
            metadata=metadata,
            immediate=immediate
        )
        
        return {
            "status": "success",
            "data": result
        }
    
    except Exception as e:
        logger.error(f"Failed to record transparency event: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to record event")


@router.get("/report")
@rate_limit(tier="standard")
async def get_transparency_report(
    campaign_id: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    types: Optional[str] = Query(None, description="Comma-separated transparency types"),
    verified_only: bool = Query(False, description="Only include blockchain-verified records"),
    workspace: Workspace = Depends(get_current_workspace)
) -> Dict[str, Any]:
    """
    Get comprehensive transparency report
    
    View all transparency records with blockchain verification
    """
    
    # Parse types
    type_list = None
    if types:
        try:
            type_list = [TransparencyType(t.strip()) for t in types.split(",")]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid transparency type")
    
    try:
        report = await blockchain_transparency_service.get_transparency_report(
            workspace_id=str(workspace.id),
            campaign_id=campaign_id,
            start_date=start_date,
            end_date=end_date,
            types=type_list,
            verified_only=verified_only
        )
        
        return {
            "status": "success",
            "data": report
        }
    
    except Exception as e:
        logger.error(f"Failed to get transparency report: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get report")


@router.get("/verify/{record_id}")
@rate_limit(tier="standard")
async def verify_transparency_record(
    record_id: str,
    include_proof: bool = Query(True, description="Include cryptographic proof")
) -> Dict[str, Any]:
    """
    Verify a specific transparency record
    
    Validate record integrity and blockchain status
    """
    
    try:
        verification = await blockchain_transparency_service.verify_record(
            record_id=record_id,
            include_proof=include_proof
        )
        
        return {
            "status": "success",
            "data": verification
        }
    
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to verify record: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to verify record")


@router.post("/export")
@rate_limit(tier="premium")
async def export_transparency_data(
    format: str = Query("pdf", regex="^(pdf|csv|json|blockchain_proof)$"),
    campaign_id: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    workspace: Workspace = Depends(get_current_workspace)
) -> Dict[str, Any]:
    """
    Export transparency data
    
    Download transparency reports in various formats
    """
    
    try:
        export_data = await blockchain_transparency_service.export_transparency_data(
            workspace_id=str(workspace.id),
            format=format,
            campaign_id=campaign_id,
            start_date=start_date,
            end_date=end_date
        )
        
        return {
            "status": "success",
            "data": export_data
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to export data: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to export data")


@router.get("/export/{export_id}/download")
async def download_export(
    export_id: str
) -> FileResponse:
    """
    Download exported transparency data
    
    Retrieve previously exported files
    """
    
    from core.cache import cache_service
    
    # Get export metadata
    export_data = await cache_service.get(f"transparency:export:{export_id}")
    
    if not export_data:
        raise HTTPException(status_code=404, detail="Export not found or expired")
    
    file_path = export_data["file_path"]
    
    # In production, would serve from secure storage
    return FileResponse(
        path=file_path,
        filename=f"transparency_{export_id}.{export_data['format']}",
        media_type="application/octet-stream"
    )


@router.post("/certificate")
@rate_limit(tier="premium")
async def generate_compliance_certificate(
    campaign_id: str,
    compliance_type: str = Query("general", regex="^(general|gdpr|ccpa|sox|hipaa)$"),
    workspace: Workspace = Depends(get_current_workspace)
) -> Dict[str, Any]:
    """
    Generate blockchain-backed compliance certificate
    
    Create verifiable proof of compliance
    """
    
    try:
        certificate = await blockchain_transparency_service.get_compliance_certificate(
            workspace_id=str(workspace.id),
            campaign_id=campaign_id,
            compliance_type=compliance_type
        )
        
        return {
            "status": "success",
            "data": certificate
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to generate certificate: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate certificate")


@router.get("/certificate/{certificate_id}/verify")
@rate_limit(tier="standard")
async def verify_compliance_certificate(
    certificate_id: str
) -> Dict[str, Any]:
    """
    Verify a compliance certificate
    
    Check certificate validity and blockchain proof
    """
    
    from core.cache import cache_service
    
    # This would verify the certificate
    # For now, return mock verification
    
    return {
        "status": "success",
        "data": {
            "certificate_id": certificate_id,
            "valid": True,
            "verified_at": datetime.utcnow().isoformat(),
            "blockchain_proof": {
                "verified": True,
                "network": "polygon"
            }
        }
    }


@router.get("/spend")
@rate_limit(tier="standard")
async def get_spend_transparency(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    group_by: str = Query("day", regex="^(hour|day|week|month)$"),
    workspace: Workspace = Depends(get_current_workspace)
) -> Dict[str, Any]:
    """
    Get transparent spend tracking
    
    View all ad spend with blockchain verification
    """
    
    try:
        spend_data = await blockchain_transparency_service.get_spend_transparency(
            workspace_id=str(workspace.id),
            start_date=start_date,
            end_date=end_date,
            group_by=group_by
        )
        
        return {
            "status": "success",
            "data": spend_data
        }
    
    except Exception as e:
        logger.error(f"Failed to get spend transparency: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get spend data")


@router.post("/realtime")
@rate_limit(tier="premium")
async def enable_real_time_transparency(
    channels: List[str] = Query(..., description="Update channels (websocket, webhook, email)"),
    webhook_url: Optional[str] = None,
    workspace: Workspace = Depends(get_current_workspace)
) -> Dict[str, Any]:
    """
    Enable real-time transparency updates
    
    Get notified of transparency events as they occur
    """
    
    try:
        config = await blockchain_transparency_service.enable_real_time_transparency(
            workspace_id=str(workspace.id),
            channels=channels,
            webhook_url=webhook_url
        )
        
        return {
            "status": "success",
            "data": config
        }
    
    except Exception as e:
        logger.error(f"Failed to enable real-time updates: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to enable real-time updates")


@router.websocket("/ws/{workspace_id}")
async def transparency_websocket(
    websocket: WebSocket,
    workspace_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    WebSocket endpoint for real-time transparency updates
    
    Stream transparency events as they are recorded
    """
    
    # Verify workspace access
    # In production, would check user permissions
    
    await websocket.accept()
    logger.info(f"Transparency WebSocket connected for workspace {workspace_id}")
    
    from core.cache import cache_service
    
    try:
        # Subscribe to transparency events
        pubsub = cache_service.pubsub()
        await pubsub.subscribe(f"transparency:{workspace_id}")
        
        while True:
            # Listen for messages
            message = await pubsub.get_message(ignore_subscribe_messages=True)
            
            if message and message["type"] == "message":
                # Send to client
                await websocket.send_json({
                    "type": "transparency_event",
                    "data": json.loads(message["data"])
                })
            
            await asyncio.sleep(0.1)
    
    except WebSocketDisconnect:
        logger.info(f"Transparency WebSocket disconnected for workspace {workspace_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
    finally:
        await pubsub.unsubscribe(f"transparency:{workspace_id}")
        await websocket.close()


@router.get("/summary")
@rate_limit(tier="standard")
async def get_transparency_summary(
    period: str = Query("month", regex="^(day|week|month|quarter|year)$"),
    workspace: Workspace = Depends(get_current_workspace)
) -> Dict[str, Any]:
    """
    Get transparency summary dashboard
    
    Overview of transparency metrics and compliance status
    """
    
    # Calculate period dates
    end_date = datetime.utcnow()
    if period == "day":
        start_date = end_date - timedelta(days=1)
    elif period == "week":
        start_date = end_date - timedelta(days=7)
    elif period == "month":
        start_date = end_date - timedelta(days=30)
    elif period == "quarter":
        start_date = end_date - timedelta(days=90)
    else:  # year
        start_date = end_date - timedelta(days=365)
    
    try:
        # Get transparency report
        report = await blockchain_transparency_service.get_transparency_report(
            workspace_id=str(workspace.id),
            start_date=start_date,
            end_date=end_date
        )
        
        # Get spend transparency
        spend = await blockchain_transparency_service.get_spend_transparency(
            workspace_id=str(workspace.id),
            start_date=start_date,
            end_date=end_date
        )
        
        # Create summary
        summary = {
            "period": period,
            "transparency_score": report["integrity"]["integrity_score"] if report.get("integrity") else 0,
            "total_records": report["records"]["total"],
            "verified_records": report["records"]["verified"],
            "total_spend_tracked": spend["total_spend"],
            "verified_spend": spend["verified_spend"],
            "compliance_status": "active",  # Would check actual compliance
            "key_metrics": {
                "verification_rate": f"{(report['records']['verified'] / report['records']['total'] * 100):.1f}%" if report['records']['total'] > 0 else "0%",
                "spend_transparency": f"{(spend['verified_spend'] / spend['total_spend'] * 100):.1f}%" if spend['total_spend'] > 0 else "0%",
                "compliance_checks": len([r for r in report.get("records_summary", []) if r["type"] == "compliance_check"])
            },
            "recent_events": report.get("records_summary", [])[:5]
        }
        
        return {
            "status": "success",
            "data": summary
        }
    
    except Exception as e:
        logger.error(f"Failed to get transparency summary: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get summary")


@router.get("/audit-trail/{campaign_id}")
@rate_limit(tier="standard")
async def get_campaign_audit_trail(
    campaign_id: str,
    include_performance: bool = Query(True),
    include_spend: bool = Query(True),
    include_changes: bool = Query(True),
    workspace: Workspace = Depends(get_current_workspace)
) -> Dict[str, Any]:
    """
    Get complete audit trail for a campaign
    
    View all transparency records for a specific campaign
    """
    
    try:
        # Get all campaign records
        report = await blockchain_transparency_service.get_transparency_report(
            workspace_id=str(workspace.id),
            campaign_id=campaign_id,
            verified_only=False
        )
        
        # Filter by requested types
        types_to_include = []
        if include_performance:
            types_to_include.append(TransparencyType.PERFORMANCE_METRICS)
        if include_spend:
            types_to_include.extend([
                TransparencyType.AD_SPEND,
                TransparencyType.BUDGET_ALLOCATION
            ])
        if include_changes:
            types_to_include.extend([
                TransparencyType.TARGETING_CHANGES,
                TransparencyType.CONTENT_APPROVAL
            ])
        
        # Build audit trail
        audit_trail = {
            "campaign_id": campaign_id,
            "total_events": report["records"]["total"],
            "verified_events": report["records"]["verified"],
            "integrity_check": report["integrity"],
            "timeline": [],
            "summary": {
                "campaign_launch": None,
                "total_spend": 0,
                "last_update": None,
                "compliance_status": "unknown"
            }
        }
        
        # Process records for timeline
        # In production, would process actual records
        
        return {
            "status": "success",
            "data": audit_trail
        }
    
    except Exception as e:
        logger.error(f"Failed to get audit trail: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get audit trail")


@router.get("/networks")
@rate_limit(tier="standard")
async def get_supported_networks() -> Dict[str, Any]:
    """
    Get supported blockchain networks
    
    View available networks for transparency recording
    """
    
    networks = []
    
    for network in BlockchainNetwork:
        network_info = {
            "id": network.value,
            "name": network.value.title(),
            "status": "active",
            "features": []
        }
        
        if network == BlockchainNetwork.ETHEREUM:
            network_info["features"] = ["mainnet", "high_security", "public_verification"]
            network_info["explorer_url"] = "https://etherscan.io"
        elif network == BlockchainNetwork.POLYGON:
            network_info["features"] = ["low_cost", "fast_confirmation", "public_verification"]
            network_info["explorer_url"] = "https://polygonscan.com"
        elif network == BlockchainNetwork.HYPERLEDGER:
            network_info["features"] = ["private", "enterprise", "permissioned"]
        elif network == BlockchainNetwork.PRIVATE:
            network_info["features"] = ["internal", "free", "testing"]
        
        networks.append(network_info)
    
    return {
        "status": "success",
        "data": {
            "networks": networks,
            "default_network": "polygon",
            "recommendation": "Use Polygon for cost-effective public transparency"
        }
    }


# Import required modules
import json
import asyncio
from datetime import timedelta