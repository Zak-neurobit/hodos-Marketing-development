"""
AR/VR Ad Preview Service
Augmented and Virtual Reality preview capabilities for advertising campaigns
"""

import asyncio
import json
import base64
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import uuid
from dataclasses import dataclass, asdict
import numpy as np
from PIL import Image
import io

from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import aiohttp

from core.config import settings
from core.cache import cache_service
from services.crewai_service import CrewAIService
from services.openai_service import openai_service


class PreviewType(str, Enum):
    """Types of AR/VR previews"""
    AR_MARKER = "ar_marker"
    AR_MARKERLESS = "ar_markerless"
    AR_LOCATION = "ar_location"
    VR_360 = "vr_360"
    VR_INTERACTIVE = "vr_interactive"
    MIXED_REALITY = "mixed_reality"


class DeviceType(str, Enum):
    """Supported AR/VR devices"""
    MOBILE_AR = "mobile_ar"
    HOLOLENS = "hololens"
    OCULUS = "oculus"
    MAGIC_LEAP = "magic_leap"
    APPLE_VISION_PRO = "apple_vision_pro"
    WEB_AR = "web_ar"
    WEB_VR = "web_vr"


class ContentFormat(str, Enum):
    """AR/VR content formats"""
    GLTF = "gltf"
    GLB = "glb"
    USDZ = "usdz"
    FBX = "fbx"
    OBJ = "obj"
    THREE_JS = "three_js"
    A_FRAME = "a_frame"


@dataclass
class ARVRAsset:
    """Represents an AR/VR asset"""
    id: str
    name: str
    type: PreviewType
    format: ContentFormat
    url: str
    thumbnail_url: Optional[str]
    metadata: Dict[str, Any]
    size_bytes: int
    created_at: datetime
    markers: Optional[List[Dict[str, Any]]] = None
    interactions: Optional[List[Dict[str, Any]]] = None


@dataclass
class PreviewSession:
    """AR/VR preview session"""
    session_id: str
    user_id: str
    campaign_id: str
    creative_id: str
    device_type: DeviceType
    started_at: datetime
    analytics: Dict[str, Any]
    recordings: List[str]


class ARVRPreviewService:
    """Service for AR/VR ad preview capabilities"""
    
    def __init__(self):
        self.crewai = CrewAIService()
        self._initialize_ar_services()
        self.active_sessions = {}
        self.supported_formats = {
            DeviceType.MOBILE_AR: [ContentFormat.GLTF, ContentFormat.GLB, ContentFormat.USDZ],
            DeviceType.HOLOLENS: [ContentFormat.GLTF, ContentFormat.GLB, ContentFormat.FBX],
            DeviceType.OCULUS: [ContentFormat.GLTF, ContentFormat.GLB, ContentFormat.OBJ],
            DeviceType.APPLE_VISION_PRO: [ContentFormat.USDZ, ContentFormat.GLTF],
            DeviceType.WEB_AR: [ContentFormat.GLTF, ContentFormat.GLB, ContentFormat.A_FRAME],
            DeviceType.WEB_VR: [ContentFormat.GLTF, ContentFormat.THREE_JS, ContentFormat.A_FRAME]
        }
    
    def _initialize_ar_services(self):
        """Initialize AR/VR service connections"""
        # Initialize 8th Wall for Web AR
        self.eighth_wall_key = getattr(settings, 'EIGHTH_WALL_API_KEY', None)
        
        # Initialize AR.js settings
        self.arjs_enabled = True
        
        # Initialize A-Frame settings
        self.aframe_version = "1.4.0"
        
        # Initialize model conversion service
        self.model_converter_url = getattr(settings, 'MODEL_CONVERTER_URL', 'https://api.model-converter.com')
    
    async def create_ar_preview(
        self,
        campaign_id: str,
        creative_data: Dict[str, Any],
        preview_type: PreviewType,
        device_type: DeviceType,
        options: Optional[Dict[str, Any]] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """
        Create AR/VR preview for a campaign creative
        """
        
        try:
            # Validate device compatibility
            if not self._is_device_compatible(preview_type, device_type):
                raise ValueError(f"Preview type {preview_type} not compatible with {device_type}")
            
            # Generate unique asset ID
            asset_id = str(uuid.uuid4())
            
            # Process creative data based on type
            if preview_type == PreviewType.AR_MARKER:
                preview_data = await self._create_marker_ar_preview(
                    asset_id, creative_data, device_type, options
                )
            elif preview_type == PreviewType.AR_MARKERLESS:
                preview_data = await self._create_markerless_ar_preview(
                    asset_id, creative_data, device_type, options
                )
            elif preview_type == PreviewType.AR_LOCATION:
                preview_data = await self._create_location_ar_preview(
                    asset_id, creative_data, device_type, options
                )
            elif preview_type == PreviewType.VR_360:
                preview_data = await self._create_vr_360_preview(
                    asset_id, creative_data, device_type, options
                )
            elif preview_type == PreviewType.VR_INTERACTIVE:
                preview_data = await self._create_vr_interactive_preview(
                    asset_id, creative_data, device_type, options
                )
            else:  # MIXED_REALITY
                preview_data = await self._create_mixed_reality_preview(
                    asset_id, creative_data, device_type, options
                )
            
            # Convert to appropriate format
            converted_asset = await self._convert_to_device_format(
                preview_data, device_type
            )
            
            # Upload to CDN
            asset_urls = await self._upload_ar_asset(converted_asset)
            
            # Create AR/VR asset record
            asset = ARVRAsset(
                id=asset_id,
                name=creative_data.get("name", "AR/VR Preview"),
                type=preview_type,
                format=self._get_optimal_format(device_type),
                url=asset_urls["main"],
                thumbnail_url=asset_urls.get("thumbnail"),
                metadata={
                    "campaign_id": campaign_id,
                    "creative_data": creative_data,
                    "device_type": device_type.value,
                    "options": options or {},
                    "preview_data": preview_data
                },
                size_bytes=converted_asset.get("size", 0),
                created_at=datetime.utcnow()
            )
            
            # Cache asset data
            await cache_service.set(
                f"ar_asset:{asset_id}",
                asdict(asset),
                ttl=86400  # 24 hours
            )
            
            # Generate preview links
            preview_links = await self._generate_preview_links(asset, device_type)
            
            return {
                "asset_id": asset_id,
                "preview_type": preview_type.value,
                "device_type": device_type.value,
                "format": asset.format.value,
                "urls": {
                    "asset": asset.url,
                    "thumbnail": asset.thumbnail_url,
                    "preview_links": preview_links
                },
                "qr_code": await self._generate_ar_qr_code(preview_links.get("mobile")),
                "instructions": self._get_preview_instructions(device_type),
                "analytics_enabled": True
            }
        
        except Exception as e:
            logger.error(f"Failed to create AR preview: {str(e)}")
            raise
    
    async def _create_marker_ar_preview(
        self,
        asset_id: str,
        creative_data: Dict[str, Any],
        device_type: DeviceType,
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create marker-based AR preview"""
        
        # Generate AR marker
        marker_data = await self._generate_ar_marker(
            pattern_type=options.get("marker_type", "hiro"),
            custom_image=creative_data.get("marker_image")
        )
        
        # Create 3D model from creative
        model_data = await self._create_3d_model_from_creative(creative_data)
        
        # Apply AR-specific optimizations
        optimized_model = await self._optimize_for_ar(model_data, device_type)
        
        return {
            "marker": marker_data,
            "model": optimized_model,
            "scale": options.get("scale", 1.0),
            "position": options.get("position", [0, 0, 0]),
            "rotation": options.get("rotation", [0, 0, 0]),
            "animations": await self._create_ar_animations(creative_data)
        }
    
    async def _create_markerless_ar_preview(
        self,
        asset_id: str,
        creative_data: Dict[str, Any],
        device_type: DeviceType,
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create markerless AR preview using plane detection"""
        
        # Create 3D model
        model_data = await self._create_3d_model_from_creative(creative_data)
        
        # Add plane detection configuration
        plane_config = {
            "detection_type": options.get("plane_type", "horizontal"),
            "min_size": options.get("min_plane_size", 0.5),
            "placement_indicator": await self._create_placement_indicator()
        }
        
        # Add gesture controls
        gesture_config = {
            "rotate": options.get("allow_rotation", True),
            "scale": options.get("allow_scaling", True),
            "move": options.get("allow_movement", True)
        }
        
        return {
            "model": model_data,
            "plane_detection": plane_config,
            "gestures": gesture_config,
            "lighting": await self._create_ar_lighting_config(creative_data),
            "shadows": options.get("enable_shadows", True)
        }
    
    async def _create_location_ar_preview(
        self,
        asset_id: str,
        creative_data: Dict[str, Any],
        device_type: DeviceType,
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create location-based AR preview"""
        
        # Validate location data
        location = options.get("location", {})
        if not location.get("latitude") or not location.get("longitude"):
            raise ValueError("Location coordinates required for location-based AR")
        
        # Create geo-anchored content
        geo_anchor = {
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "altitude": location.get("altitude", 0),
            "accuracy_radius": options.get("accuracy_radius", 10)
        }
        
        # Create 3D content
        model_data = await self._create_3d_model_from_creative(creative_data)
        
        # Add location-specific features
        location_features = {
            "compass_mode": options.get("use_compass", True),
            "distance_scaling": options.get("scale_with_distance", True),
            "max_distance": options.get("max_visibility_distance", 1000),
            "occlusion": options.get("enable_occlusion", False)
        }
        
        return {
            "model": model_data,
            "geo_anchor": geo_anchor,
            "location_features": location_features,
            "nearby_pois": await self._get_nearby_points_of_interest(location)
        }
    
    async def _create_vr_360_preview(
        self,
        asset_id: str,
        creative_data: Dict[str, Any],
        device_type: DeviceType,
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create 360° VR preview"""
        
        # Generate 360 environment
        if creative_data.get("panorama_image"):
            environment = await self._process_360_image(creative_data["panorama_image"])
        else:
            environment = await self._generate_360_environment(creative_data)
        
        # Add hotspots
        hotspots = []
        for hotspot_data in creative_data.get("hotspots", []):
            hotspot = await self._create_vr_hotspot(hotspot_data)
            hotspots.append(hotspot)
        
        # Configure VR settings
        vr_config = {
            "fov": options.get("field_of_view", 75),
            "stereo_mode": options.get("stereo_enabled", True),
            "auto_rotate": options.get("auto_rotate", False),
            "controls": options.get("control_type", "deviceorientation")
        }
        
        return {
            "environment": environment,
            "hotspots": hotspots,
            "vr_config": vr_config,
            "audio": await self._create_spatial_audio(creative_data),
            "transitions": options.get("scene_transitions", [])
        }
    
    async def _create_vr_interactive_preview(
        self,
        asset_id: str,
        creative_data: Dict[str, Any],
        device_type: DeviceType,
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create interactive VR preview"""
        
        # Create VR scene
        scene_data = await self._create_vr_scene(creative_data)
        
        # Add interactive elements
        interactions = []
        for element in creative_data.get("interactive_elements", []):
            interaction = await self._create_vr_interaction(element)
            interactions.append(interaction)
        
        # Add physics if enabled
        physics_config = None
        if options.get("enable_physics", False):
            physics_config = {
                "gravity": options.get("gravity", -9.8),
                "collisions": True,
                "materials": await self._create_physics_materials()
            }
        
        # Configure controllers
        controller_config = {
            "type": options.get("controller_type", "auto"),
            "haptic_feedback": options.get("haptic_enabled", True),
            "teleportation": options.get("allow_teleportation", True),
            "hand_tracking": options.get("hand_tracking", False)
        }
        
        return {
            "scene": scene_data,
            "interactions": interactions,
            "physics": physics_config,
            "controllers": controller_config,
            "multiplayer": options.get("multiplayer_config", None)
        }
    
    async def _create_mixed_reality_preview(
        self,
        asset_id: str,
        creative_data: Dict[str, Any],
        device_type: DeviceType,
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create mixed reality preview"""
        
        # Create spatial mapping configuration
        spatial_config = {
            "mesh_generation": options.get("generate_mesh", True),
            "occlusion": options.get("real_world_occlusion", True),
            "semantic_understanding": options.get("semantic_labels", False)
        }
        
        # Create holographic content
        holograms = []
        for hologram_data in creative_data.get("holograms", []):
            hologram = await self._create_hologram(hologram_data)
            holograms.append(hologram)
        
        # Add spatial anchors
        anchors = []
        for anchor_data in creative_data.get("spatial_anchors", []):
            anchor = await self._create_spatial_anchor(anchor_data)
            anchors.append(anchor)
        
        # Configure hand interactions
        hand_config = {
            "gestures": ["tap", "pinch", "grab", "throw"],
            "hand_menu": options.get("enable_hand_menu", True),
            "far_interaction": options.get("enable_far_interaction", True)
        }
        
        return {
            "spatial_mapping": spatial_config,
            "holograms": holograms,
            "anchors": anchors,
            "hand_interactions": hand_config,
            "voice_commands": await self._create_mr_voice_commands(creative_data),
            "persistence": options.get("enable_persistence", True)
        }
    
    async def start_preview_session(
        self,
        user_id: str,
        campaign_id: str,
        creative_id: str,
        asset_id: str,
        device_type: DeviceType,
        device_info: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Start AR/VR preview session for analytics"""
        
        session_id = str(uuid.uuid4())
        
        session = PreviewSession(
            session_id=session_id,
            user_id=user_id,
            campaign_id=campaign_id,
            creative_id=creative_id,
            device_type=device_type,
            started_at=datetime.utcnow(),
            analytics={
                "device_info": device_info or {},
                "events": [],
                "interactions": [],
                "gaze_data": [],
                "performance_metrics": {
                    "fps": [],
                    "latency": [],
                    "render_time": []
                }
            },
            recordings=[]
        )
        
        # Store session
        self.active_sessions[session_id] = session
        
        # Initialize analytics tracking
        await self._initialize_session_analytics(session_id, asset_id)
        
        return {
            "session_id": session_id,
            "tracking_enabled": True,
            "analytics_endpoint": f"/api/v1/ar-vr/analytics/{session_id}",
            "session_timeout": 3600  # 1 hour
        }
    
    async def track_preview_event(
        self,
        session_id: str,
        event_type: str,
        event_data: Dict[str, Any]
    ) -> bool:
        """Track AR/VR preview analytics event"""
        
        session = self.active_sessions.get(session_id)
        if not session:
            return False
        
        event = {
            "type": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "data": event_data
        }
        
        # Add to session analytics
        if event_type == "interaction":
            session.analytics["interactions"].append(event)
        elif event_type == "gaze":
            session.analytics["gaze_data"].append(event)
        elif event_type == "performance":
            metrics = event_data.get("metrics", {})
            for key, value in metrics.items():
                if key in session.analytics["performance_metrics"]:
                    session.analytics["performance_metrics"][key].append(value)
        else:
            session.analytics["events"].append(event)
        
        # Process with AI for insights
        if len(session.analytics["events"]) % 10 == 0:
            await self._analyze_session_behavior(session)
        
        return True
    
    async def get_preview_analytics(
        self,
        campaign_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        device_type: Optional[DeviceType] = None
    ) -> Dict[str, Any]:
        """Get AR/VR preview analytics"""
        
        # Aggregate analytics from cache
        analytics_key = f"ar_analytics:{campaign_id}"
        cached_data = await cache_service.get(analytics_key)
        
        if not cached_data:
            cached_data = {
                "total_sessions": 0,
                "unique_users": set(),
                "device_breakdown": {},
                "engagement_metrics": {
                    "avg_session_duration": 0,
                    "interaction_rate": 0,
                    "completion_rate": 0
                },
                "performance_metrics": {
                    "avg_fps": 0,
                    "avg_latency": 0
                },
                "heatmaps": {}
            }
        
        # Filter by date range
        sessions = []
        for session in self.active_sessions.values():
            if session.campaign_id != campaign_id:
                continue
            if device_type and session.device_type != device_type:
                continue
            if start_date and session.started_at < start_date:
                continue
            if end_date and session.started_at > end_date:
                continue
            sessions.append(session)
        
        # Calculate metrics
        if sessions:
            total_duration = sum([
                (datetime.utcnow() - s.started_at).total_seconds()
                for s in sessions
            ])
            
            total_interactions = sum([
                len(s.analytics["interactions"])
                for s in sessions
            ])
            
            analytics = {
                "total_sessions": len(sessions),
                "unique_users": len(set(s.user_id for s in sessions)),
                "device_breakdown": self._calculate_device_breakdown(sessions),
                "engagement_metrics": {
                    "avg_session_duration": total_duration / len(sessions),
                    "interaction_rate": total_interactions / len(sessions),
                    "completion_rate": self._calculate_completion_rate(sessions)
                },
                "performance_metrics": self._calculate_performance_metrics(sessions),
                "heatmaps": await self._generate_interaction_heatmaps(sessions),
                "insights": await self._generate_ar_vr_insights(sessions)
            }
        else:
            analytics = cached_data
        
        return analytics
    
    async def export_ar_content(
        self,
        asset_id: str,
        format: ContentFormat,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Export AR/VR content in specific format"""
        
        # Get asset data
        asset_data = await cache_service.get(f"ar_asset:{asset_id}")
        if not asset_data:
            raise ValueError(f"Asset {asset_id} not found")
        
        # Convert to requested format
        converted_data = await self._convert_asset_format(
            asset_data,
            format,
            options or {}
        )
        
        # Generate download URL
        download_url = await self._generate_download_url(
            converted_data,
            format,
            expires_in=3600
        )
        
        return {
            "asset_id": asset_id,
            "format": format.value,
            "download_url": download_url,
            "size_bytes": converted_data["size"],
            "expires_at": (datetime.utcnow() + timedelta(hours=1)).isoformat()
        }
    
    # Helper methods
    def _is_device_compatible(self, preview_type: PreviewType, device_type: DeviceType) -> bool:
        """Check if preview type is compatible with device"""
        compatibility_matrix = {
            PreviewType.AR_MARKER: [DeviceType.MOBILE_AR, DeviceType.WEB_AR],
            PreviewType.AR_MARKERLESS: [DeviceType.MOBILE_AR, DeviceType.HOLOLENS, 
                                        DeviceType.MAGIC_LEAP, DeviceType.APPLE_VISION_PRO],
            PreviewType.AR_LOCATION: [DeviceType.MOBILE_AR],
            PreviewType.VR_360: [DeviceType.OCULUS, DeviceType.WEB_VR, DeviceType.APPLE_VISION_PRO],
            PreviewType.VR_INTERACTIVE: [DeviceType.OCULUS, DeviceType.APPLE_VISION_PRO],
            PreviewType.MIXED_REALITY: [DeviceType.HOLOLENS, DeviceType.MAGIC_LEAP, 
                                        DeviceType.APPLE_VISION_PRO]
        }
        
        return device_type in compatibility_matrix.get(preview_type, [])
    
    def _get_optimal_format(self, device_type: DeviceType) -> ContentFormat:
        """Get optimal content format for device"""
        optimal_formats = {
            DeviceType.MOBILE_AR: ContentFormat.GLB,
            DeviceType.HOLOLENS: ContentFormat.GLTF,
            DeviceType.OCULUS: ContentFormat.GLB,
            DeviceType.MAGIC_LEAP: ContentFormat.GLTF,
            DeviceType.APPLE_VISION_PRO: ContentFormat.USDZ,
            DeviceType.WEB_AR: ContentFormat.GLB,
            DeviceType.WEB_VR: ContentFormat.GLTF
        }
        
        return optimal_formats.get(device_type, ContentFormat.GLTF)
    
    async def _generate_ar_qr_code(self, url: str) -> str:
        """Generate QR code for AR preview"""
        import qrcode
        
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(url)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return f"data:image/png;base64,{img_str}"
    
    def _get_preview_instructions(self, device_type: DeviceType) -> Dict[str, Any]:
        """Get device-specific preview instructions"""
        instructions = {
            DeviceType.MOBILE_AR: {
                "steps": [
                    "Scan the QR code with your mobile device",
                    "Allow camera permissions when prompted",
                    "Point your camera at a flat surface",
                    "Tap to place the AR content"
                ],
                "requirements": ["iOS 11+ or Android 7.0+", "ARCore or ARKit support"]
            },
            DeviceType.HOLOLENS: {
                "steps": [
                    "Open the HoloLens app",
                    "Navigate to Preview mode",
                    "Air tap to load the content",
                    "Use gestures to interact"
                ],
                "requirements": ["HoloLens 2", "Windows Holographic"]
            },
            DeviceType.OCULUS: {
                "steps": [
                    "Open Oculus Browser",
                    "Navigate to the preview URL",
                    "Click 'Enter VR' button",
                    "Use controllers to interact"
                ],
                "requirements": ["Oculus Quest 2 or newer", "WebXR enabled"]
            }
        }
        
        return instructions.get(device_type, {})
    
    async def _analyze_session_behavior(self, session: PreviewSession):
        """Analyze user behavior in AR/VR session using AI"""
        
        crew_input = {
            "task": "analyze_ar_vr_behavior",
            "context": {
                "session_duration": (datetime.utcnow() - session.started_at).total_seconds(),
                "interactions": session.analytics["interactions"],
                "gaze_patterns": session.analytics["gaze_data"],
                "device_type": session.device_type.value
            }
        }
        
        insights = await self.crewai.process_request(crew_input)
        
        # Store insights
        await cache_service.set(
            f"ar_insights:{session.session_id}",
            insights,
            ttl=86400
        )


# Create service instance
ar_vr_preview_service = ARVRPreviewService()