"""
AR/VR Preview API endpoints
Augmented and Virtual Reality ad preview capabilities
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, UploadFile, File
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import json

from core.database import get_db
from core.auth import get_current_user, get_current_workspace
from core.rate_limiter import rate_limit
from models import User, Workspace
from services.ar_vr_preview_service import (
    ar_vr_preview_service,
    PreviewType,
    DeviceType,
    ContentFormat
)


router = APIRouter(prefix="/api/v1/ar-vr")


@router.post("/preview")
@rate_limit(tier="premium")
async def create_ar_vr_preview(
    campaign_id: str,
    creative_data: Dict[str, Any],
    preview_type: PreviewType,
    device_type: DeviceType = Query(DeviceType.MOBILE_AR),
    options: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Create AR/VR preview for campaign creative
    
    Generate immersive preview experiences for your ads
    """
    
    try:
        preview = await ar_vr_preview_service.create_ar_preview(
            campaign_id=campaign_id,
            creative_data=creative_data,
            preview_type=preview_type,
            device_type=device_type,
            options=options,
            db=db
        )
        
        return {
            "status": "success",
            "data": preview
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create AR/VR preview: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create preview")


@router.post("/preview/batch")
@rate_limit(tier="enterprise")
async def create_batch_previews(
    campaign_id: str,
    creatives: List[Dict[str, Any]],
    preview_type: PreviewType,
    device_types: List[DeviceType] = Query(default=[DeviceType.MOBILE_AR]),
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Create AR/VR previews for multiple creatives
    
    Batch generate previews for campaign variations
    """
    
    previews = []
    errors = []
    
    for creative in creatives:
        for device_type in device_types:
            try:
                preview = await ar_vr_preview_service.create_ar_preview(
                    campaign_id=campaign_id,
                    creative_data=creative,
                    preview_type=preview_type,
                    device_type=device_type,
                    db=db
                )
                previews.append(preview)
            except Exception as e:
                errors.append({
                    "creative": creative.get("name", "Unknown"),
                    "device_type": device_type.value,
                    "error": str(e)
                })
    
    return {
        "status": "success",
        "data": {
            "previews": previews,
            "total": len(previews),
            "errors": errors
        }
    }


@router.get("/preview/{asset_id}")
@rate_limit(tier="standard")
async def get_preview_details(
    asset_id: str,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get AR/VR preview details
    
    Retrieve information about a specific preview
    """
    
    from core.cache import cache_service
    
    asset_data = await cache_service.get(f"ar_asset:{asset_id}")
    
    if not asset_data:
        raise HTTPException(status_code=404, detail="Preview not found")
    
    return {
        "status": "success",
        "data": asset_data
    }


@router.post("/session/start")
@rate_limit(tier="standard")
async def start_preview_session(
    campaign_id: str,
    creative_id: str,
    asset_id: str,
    device_type: DeviceType,
    device_info: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Start AR/VR preview session
    
    Initialize analytics tracking for preview session
    """
    
    try:
        session = await ar_vr_preview_service.start_preview_session(
            user_id=str(current_user.id),
            campaign_id=campaign_id,
            creative_id=creative_id,
            asset_id=asset_id,
            device_type=device_type,
            device_info=device_info
        )
        
        return {
            "status": "success",
            "data": session
        }
    
    except Exception as e:
        logger.error(f"Failed to start session: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to start session")


@router.post("/session/{session_id}/event")
@rate_limit(tier="standard")
async def track_session_event(
    session_id: str,
    event_type: str = Query(..., regex="^(interaction|gaze|performance|custom)$"),
    event_data: Dict[str, Any] = {},
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Track AR/VR session event
    
    Send analytics events from preview session
    """
    
    success = await ar_vr_preview_service.track_preview_event(
        session_id=session_id,
        event_type=event_type,
        event_data=event_data
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {
        "status": "success",
        "message": "Event tracked"
    }


@router.get("/analytics/{campaign_id}")
@rate_limit(tier="premium")
async def get_preview_analytics(
    campaign_id: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    device_type: Optional[DeviceType] = None,
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(get_current_workspace)
) -> Dict[str, Any]:
    """
    Get AR/VR preview analytics
    
    View engagement metrics for preview sessions
    """
    
    try:
        analytics = await ar_vr_preview_service.get_preview_analytics(
            campaign_id=campaign_id,
            start_date=start_date,
            end_date=end_date,
            device_type=device_type
        )
        
        return {
            "status": "success",
            "data": analytics
        }
    
    except Exception as e:
        logger.error(f"Failed to get analytics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get analytics")


@router.post("/export")
@rate_limit(tier="premium")
async def export_ar_content(
    asset_id: str,
    format: ContentFormat,
    options: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Export AR/VR content
    
    Download preview assets in specific format
    """
    
    try:
        export_data = await ar_vr_preview_service.export_ar_content(
            asset_id=asset_id,
            format=format,
            options=options
        )
        
        return {
            "status": "success",
            "data": export_data
        }
    
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to export content: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to export content")


@router.get("/devices")
@rate_limit(tier="standard")
async def get_supported_devices() -> Dict[str, Any]:
    """
    Get supported AR/VR devices
    
    List all compatible devices and their capabilities
    """
    
    devices = []
    
    for device in DeviceType:
        device_info = {
            "id": device.value,
            "name": device.value.replace("_", " ").title(),
            "supported_formats": [],
            "capabilities": []
        }
        
        # Add device-specific information
        if device == DeviceType.MOBILE_AR:
            device_info["supported_formats"] = ["gltf", "glb", "usdz"]
            device_info["capabilities"] = ["marker_tracking", "plane_detection", "image_tracking"]
            device_info["platforms"] = ["iOS", "Android"]
        elif device == DeviceType.HOLOLENS:
            device_info["supported_formats"] = ["gltf", "glb", "fbx"]
            device_info["capabilities"] = ["spatial_mapping", "hand_tracking", "voice_commands"]
            device_info["platforms"] = ["Windows Mixed Reality"]
        elif device == DeviceType.OCULUS:
            device_info["supported_formats"] = ["gltf", "glb", "obj"]
            device_info["capabilities"] = ["hand_tracking", "room_scale", "controller_tracking"]
            device_info["platforms"] = ["Oculus Quest", "Oculus Rift"]
        elif device == DeviceType.APPLE_VISION_PRO:
            device_info["supported_formats"] = ["usdz", "gltf"]
            device_info["capabilities"] = ["eye_tracking", "hand_tracking", "spatial_audio"]
            device_info["platforms"] = ["visionOS"]
        elif device == DeviceType.WEB_AR:
            device_info["supported_formats"] = ["gltf", "glb"]
            device_info["capabilities"] = ["marker_tracking", "image_tracking"]
            device_info["platforms"] = ["Web Browser"]
        
        devices.append(device_info)
    
    return {
        "status": "success",
        "data": {
            "devices": devices,
            "total": len(devices)
        }
    }


@router.get("/preview-types")
@rate_limit(tier="standard")
async def get_preview_types() -> Dict[str, Any]:
    """
    Get available AR/VR preview types
    
    List all preview experiences and their features
    """
    
    preview_types = []
    
    for preview_type in PreviewType:
        type_info = {
            "id": preview_type.value,
            "name": preview_type.value.replace("_", " ").title(),
            "description": "",
            "compatible_devices": []
        }
        
        # Add type-specific information
        if preview_type == PreviewType.AR_MARKER:
            type_info["description"] = "Track printed markers or images to display AR content"
            type_info["compatible_devices"] = ["mobile_ar", "web_ar"]
        elif preview_type == PreviewType.AR_MARKERLESS:
            type_info["description"] = "Place AR content on real-world surfaces without markers"
            type_info["compatible_devices"] = ["mobile_ar", "hololens", "magic_leap", "apple_vision_pro"]
        elif preview_type == PreviewType.AR_LOCATION:
            type_info["description"] = "Geo-located AR experiences tied to real-world locations"
            type_info["compatible_devices"] = ["mobile_ar"]
        elif preview_type == PreviewType.VR_360:
            type_info["description"] = "Immersive 360-degree VR environments"
            type_info["compatible_devices"] = ["oculus", "web_vr", "apple_vision_pro"]
        elif preview_type == PreviewType.VR_INTERACTIVE:
            type_info["description"] = "Fully interactive VR experiences with hand/controller input"
            type_info["compatible_devices"] = ["oculus", "apple_vision_pro"]
        elif preview_type == PreviewType.MIXED_REALITY:
            type_info["description"] = "Blend digital content with the real world"
            type_info["compatible_devices"] = ["hololens", "magic_leap", "apple_vision_pro"]
        
        preview_types.append(type_info)
    
    return {
        "status": "success",
        "data": {
            "preview_types": preview_types,
            "total": len(preview_types)
        }
    }


@router.post("/templates")
@rate_limit(tier="premium")
async def get_ar_templates(
    industry: Optional[str] = None,
    use_case: Optional[str] = None,
    device_type: Optional[DeviceType] = None,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get AR/VR templates
    
    Browse pre-built AR/VR experiences for quick deployment
    """
    
    # In production, would fetch from database
    templates = [
        {
            "id": "product-showcase-ar",
            "name": "Product Showcase AR",
            "description": "Interactive 3D product viewer with AR placement",
            "preview_type": "ar_markerless",
            "industries": ["retail", "ecommerce", "automotive"],
            "features": ["360_view", "color_variations", "size_comparison"],
            "thumbnail": "https://example.com/templates/product-showcase.jpg"
        },
        {
            "id": "virtual-storefront",
            "name": "Virtual Storefront",
            "description": "Immersive VR shopping experience",
            "preview_type": "vr_interactive",
            "industries": ["retail", "fashion", "furniture"],
            "features": ["product_browsing", "virtual_try_on", "checkout"],
            "thumbnail": "https://example.com/templates/virtual-store.jpg"
        },
        {
            "id": "location-based-promo",
            "name": "Location-Based Promotion",
            "description": "AR promotions triggered by location",
            "preview_type": "ar_location",
            "industries": ["restaurant", "retail", "entertainment"],
            "features": ["geo_fencing", "special_offers", "navigation"],
            "thumbnail": "https://example.com/templates/location-promo.jpg"
        }
    ]
    
    # Filter templates
    filtered = templates
    if industry:
        filtered = [t for t in filtered if industry in t["industries"]]
    if device_type:
        # Would filter by device compatibility
        pass
    
    return {
        "status": "success",
        "data": {
            "templates": filtered,
            "total": len(filtered)
        }
    }


@router.websocket("/ws/preview/{session_id}")
async def preview_websocket(
    websocket: WebSocket,
    session_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    WebSocket endpoint for real-time AR/VR preview updates
    
    Stream preview events and performance metrics
    """
    
    await websocket.accept()
    logger.info(f"AR/VR preview WebSocket connected for session {session_id}")
    
    try:
        while True:
            # Receive data from client
            data = await websocket.receive_json()
            
            # Track event
            await ar_vr_preview_service.track_preview_event(
                session_id=session_id,
                event_type=data.get("type", "custom"),
                event_data=data.get("data", {})
            )
            
            # Send acknowledgment
            await websocket.send_json({
                "type": "ack",
                "timestamp": datetime.utcnow().isoformat()
            })
            
            # Send performance metrics periodically
            if data.get("type") == "performance":
                session = ar_vr_preview_service.active_sessions.get(session_id)
                if session:
                    metrics = session.analytics["performance_metrics"]
                    await websocket.send_json({
                        "type": "metrics",
                        "data": {
                            "avg_fps": sum(metrics["fps"][-10:]) / len(metrics["fps"][-10:]) if metrics["fps"] else 0,
                            "avg_latency": sum(metrics["latency"][-10:]) / len(metrics["latency"][-10:]) if metrics["latency"] else 0
                        }
                    })
    
    except WebSocketDisconnect:
        logger.info(f"AR/VR preview WebSocket disconnected for session {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
    finally:
        await websocket.close()


@router.get("/guides")
@rate_limit(tier="standard")
async def get_implementation_guides() -> Dict[str, Any]:
    """
    Get AR/VR implementation guides
    
    Access documentation and best practices
    """
    
    guides = [
        {
            "id": "getting-started",
            "title": "Getting Started with AR/VR Previews",
            "sections": [
                "Understanding AR vs VR",
                "Choosing the right preview type",
                "Device compatibility",
                "Creating your first preview"
            ],
            "estimated_time": "15 minutes"
        },
        {
            "id": "best-practices",
            "title": "AR/VR Best Practices",
            "sections": [
                "Optimizing 3D models",
                "User experience guidelines",
                "Performance optimization",
                "Accessibility considerations"
            ],
            "estimated_time": "30 minutes"
        },
        {
            "id": "analytics-guide",
            "title": "Understanding AR/VR Analytics",
            "sections": [
                "Key metrics to track",
                "Interpreting user behavior",
                "A/B testing in AR/VR",
                "ROI measurement"
            ],
            "estimated_time": "20 minutes"
        }
    ]
    
    return {
        "status": "success",
        "data": {
            "guides": guides,
            "total": len(guides)
        }
    }


@router.post("/test-device")
@rate_limit(tier="standard")
async def test_device_compatibility(
    device_info: Dict[str, Any],
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Test device AR/VR compatibility
    
    Check if a device supports AR/VR features
    """
    
    # Analyze device capabilities
    compatibility = {
        "ar_supported": False,
        "vr_supported": False,
        "supported_features": [],
        "recommended_preview_types": [],
        "limitations": []
    }
    
    # Check AR support
    if device_info.get("platform") in ["iOS", "Android"]:
        if device_info.get("ar_capable", False):
            compatibility["ar_supported"] = True
            compatibility["supported_features"].extend(["marker_tracking", "plane_detection"])
            compatibility["recommended_preview_types"].extend(["ar_marker", "ar_markerless"])
    
    # Check VR support
    if device_info.get("webxr_supported", False):
        compatibility["vr_supported"] = True
        compatibility["supported_features"].append("web_vr")
        compatibility["recommended_preview_types"].append("vr_360")
    
    # Add limitations
    if not compatibility["ar_supported"] and not compatibility["vr_supported"]:
        compatibility["limitations"].append("Device does not support AR/VR features")
    
    return {
        "status": "success",
        "data": compatibility
    }