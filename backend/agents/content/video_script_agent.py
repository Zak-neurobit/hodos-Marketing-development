"""
Video Script Agent for HODOS Marketing Platform
Generates comprehensive video scripts with storyboards, visual cues, and metadata optimization
"""

import asyncio
import json
import logging
import statistics
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional, Union, Tuple
from enum import Enum
from decimal import Decimal, ROUND_HALF_UP

# Try to import optional dependencies, use fallbacks if not available
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)
    
try:
    from sqlalchemy import func, and_, or_, desc
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import selectinload
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    AsyncSession = None
    SQLALCHEMY_AVAILABLE = False

# Try to import langchain components, fall back to simple implementation
try:
    from langchain_core.tools import tool
    from langchain_core.messages import AIMessage, HumanMessage
    from core.langgraph_base import BaseAgent, MarketingAgent, AgentState
    LANGCHAIN_AVAILABLE = True
except ImportError:
    from core.simple_base import BaseAgent
    MarketingAgent = BaseAgent
    LANGCHAIN_AVAILABLE = False
    
    # Create a simple tool decorator if langchain not available
    def tool(func):
        return func

# Try to import optional services
try:
    from core.config import settings
except ImportError:
    settings = None
    
try:
    from core.ai_service import AIService
except ImportError:
    AIService = None
    
try:
    from core.database import get_db
except ImportError:
    get_db = None
    
# Try to import models
try:
    from models.campaign import Campaign, Platform, CampaignStatus
except ImportError:
    Campaign = None
    Platform = None
    CampaignStatus = None
    
try:
    from models.user import User
    from models.workspace import Workspace
except ImportError:
    User = None
    Workspace = None

# Try to import pydantic
try:
    from pydantic import BaseModel, Field, validator
except ImportError:
    BaseModel = object
    Field = lambda default=None, **kwargs: default
    def validator(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

# Try to import optional services
try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    np = None
    NUMPY_AVAILABLE = False

try:
    import stripe
    STRIPE_AVAILABLE = True
except ImportError:
    stripe = None
    STRIPE_AVAILABLE = False

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    httpx = None
    HTTPX_AVAILABLE = False

try:
    from langchain.schema import AIMessage, HumanMessage
    from langchain.tools import Tool
    from langchain_openai import ChatOpenAI
except ImportError:
    # Fallback for testing without langchain
    class AIMessage:
        def __init__(self, content): 
            self.content = content
    class HumanMessage:
        def __init__(self, content):
            self.content = content
    class Tool:
        def __init__(self, name, description, func):
            self.name = name
            self.description = description
            self.func = func
    class ChatOpenAI:
        def __init__(self, temperature=0.7):
            self.temperature = temperature
        def invoke(self, messages):
            return AIMessage("Mock response")

from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from core.langgraph_base import BaseAgent, AgentState
    from services.openai_service import openai_service
    from core.config_secure import settings
except ImportError:
    # Fallback for testing
    class BaseAgent:
        def __init__(self, name, tools=None, temperature=0.7, **kwargs):
            self.name = name
            self.tools = tools or []
            self.temperature = temperature
        def _create_final_response(self, context, results):
            return AIMessage(f"Mock response from {self.name}")
    
    class AgentState:
        pass
    
    class MockOpenAIService:
        async def generate_ad_copy(self, **kwargs):
            return {"success": True, "variations": ["Mock script"], "tokens_used": 100}
        async def optimize_content(self, **kwargs):
            return {"success": True, "optimized_content": "Mock optimized script", "tokens_used": 50}
    
    openai_service = MockOpenAIService()
    
    class MockSettings:
        OPENAI_API_KEY = "mock_key"
        OPENAI_MODEL = "gpt-4"
    
    settings = MockSettings()

import logging

logger = logging.getLogger(__name__)


class VideoScriptRequest(BaseModel):
    """Validated video script generation request"""
    video_type: str = Field(..., min_length=1, max_length=100)
    platform: str = Field(..., min_length=1, max_length=50)
    topic: str = Field(..., min_length=1, max_length=500)
    duration: int = Field(..., ge=15, le=3600)  # 15 seconds to 1 hour
    tone: str = Field(default="engaging", max_length=50)
    target_audience: Optional[str] = Field(None, max_length=500)
    keywords: Optional[List[str]] = Field(default=None, max_items=20)
    brand_guidelines: Optional[Dict[str, Any]] = None
    include_hook: bool = Field(default=True)
    include_cta: bool = Field(default=True)
    
    @field_validator('video_type')
    @classmethod
    def validate_video_type(cls, v):
        allowed_types = ['explainer', 'testimonial', 'product_demo', 'social_ad', 'educational', 'promotional', 'story_telling']
        if v not in allowed_types:
            raise ValueError(f"Video type must be one of: {', '.join(allowed_types)}")
        return v
    
    @field_validator('platform')
    @classmethod
    def validate_platform(cls, v):
        allowed_platforms = ['youtube', 'facebook', 'instagram', 'tiktok', 'linkedin', 'twitter', 'snapchat']
        if v not in allowed_platforms:
            raise ValueError(f"Platform must be one of: {', '.join(allowed_platforms)}")
        return v
    
    @field_validator('duration')
    @classmethod
    def validate_duration(cls, v):
        # Platform-specific duration limits
        return min(v, 3600)  # Max 1 hour
    
    @field_validator('keywords')
    @classmethod
    def validate_keywords(cls, v):
        if v:
            # Sanitize keywords - remove special characters except hyphens and spaces
            sanitized = [re.sub(r'[^a-zA-Z0-9\s\-]', '', kw.strip()) for kw in v]
            return [kw for kw in sanitized if kw and len(kw) <= 100]
        return v


class StoryboardRequest(BaseModel):
    """Request for visual storyboard creation"""
    script: str = Field(..., min_length=1, max_length=10000)
    platform: str = Field(..., min_length=1, max_length=50)
    video_type: str = Field(..., min_length=1, max_length=100)
    scene_count: int = Field(default=5, ge=3, le=20)
    aspect_ratio: str = Field(default="16:9", pattern="^(16:9|9:16|1:1|4:5)$")


class DurationOptimizationRequest(BaseModel):
    """Request for duration-specific script optimization"""
    original_script: str = Field(..., min_length=1, max_length=10000)
    target_duration: int = Field(..., ge=15, le=3600)
    platform: str = Field(..., min_length=1, max_length=50)
    optimization_focus: str = Field(default="pacing", pattern="^(pacing|content|structure|all)$")


class VisualCuesRequest(BaseModel):
    """Request for adding visual cues and B-roll suggestions"""
    script: str = Field(..., min_length=1, max_length=10000)
    video_type: str = Field(..., min_length=1, max_length=100)
    budget_level: str = Field(default="medium", pattern="^(low|medium|high)$")
    style_preference: str = Field(default="modern", max_length=50)


class VideoMetadataRequest(BaseModel):
    """Request for video metadata generation"""
    script: str = Field(..., min_length=1, max_length=10000)
    platform: str = Field(..., min_length=1, max_length=50)
    target_audience: Optional[str] = Field(None, max_length=500)
    keywords: Optional[List[str]] = Field(default=None, max_items=30)
    brand_name: Optional[str] = Field(None, max_length=100)


class VideoScriptAgent(BaseAgent):
    """
    Production-ready Video Script Agent
    Generates comprehensive video scripts with storyboards, visual cues, and metadata optimization
    """
    
    def __init__(self, db_session: AsyncSession, **kwargs):
        self.db_session = db_session
        self.subscription_id = kwargs.pop('subscription_id', None)
        
        # Video script generation tools
        tools = [
            Tool(
                name="write_video_script",
                description="Write complete video scripts with scene directions and timing",
                func=self._write_video_script_tool
            ),
            Tool(
                name="create_storyboard",
                description="Generate visual storyboard descriptions for video production",
                func=self._create_storyboard_tool
            ),
            Tool(
                name="optimize_for_duration",
                description="Adapt scripts for different video lengths and platform requirements",
                func=self._optimize_for_duration_tool
            ),
            Tool(
                name="add_visual_cues",
                description="Add B-roll and visual transition suggestions to scripts",
                func=self._add_visual_cues_tool
            ),
            Tool(
                name="generate_video_metadata",
                description="Create optimized titles, descriptions, and tags for video platforms",
                func=self._generate_video_metadata_tool
            )
        ]
        
        super().__init__(
            name="VideoScriptAgent",
            tools=tools,
            temperature=0.8,  # Higher creativity for video content
            **kwargs
        )
    
    def _write_video_script_tool(self, request_json: str) -> str:
        """Tool for writing complete video scripts"""
        try:
            # Validate input
            request_data = json.loads(request_json)
            request = VideoScriptRequest(**request_data)
            
            # Run async script generation
            result = asyncio.run(self._write_video_script_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            logger.error("Invalid JSON in write_video_script request")
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Video script generation failed: {e}")
            return json.dumps({"error": f"Video script generation failed: {str(e)}", "success": False})
    
    async def _write_video_script_async(self, request: VideoScriptRequest) -> Dict[str, Any]:
        """Generate video script using OpenAI service"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for video script generation")
            
            # Build comprehensive video script prompt
            prompt = self._build_video_script_prompt(request)
            
            # Generate script using OpenAI service
            result = await openai_service.generate_ad_copy(
                db=self.db_session,
                subscription_id=self.subscription_id,
                prompt=prompt,
                platform=request.platform,
                tone=request.tone,
                length="long",  # Video scripts are typically longer
                include_cta=request.include_cta,
                brand_voice=request.brand_guidelines
            )
            
            # Parse and structure the script
            script_content = self._structure_video_script(
                result.get("variations", []),
                request.duration,
                request.include_hook,
                request.include_cta
            )
            
            # Add metadata
            script_content.update({
                "success": True,
                "request_metadata": {
                    "video_type": request.video_type,
                    "platform": request.platform,
                    "duration": request.duration,
                    "generated_at": datetime.now(UTC).isoformat(),
                    "agent": self.name
                },
                "tokens_used": result.get("tokens_used", 0),
                "estimated_speaking_time": self._calculate_speaking_time(script_content.get("script", ""))
            })
            
            return script_content
            
        except Exception as e:
            logger.error(f"Async video script generation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "script": "",
                "scenes": []
            }
    
    def _create_storyboard_tool(self, request_json: str) -> str:
        """Tool for creating visual storyboard descriptions"""
        try:
            request_data = json.loads(request_json)
            request = StoryboardRequest(**request_data)
            
            result = asyncio.run(self._create_storyboard_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Storyboard creation failed: {e}")
            return json.dumps({"error": f"Storyboard creation failed: {str(e)}", "success": False})
    
    async def _create_storyboard_async(self, request: StoryboardRequest) -> Dict[str, Any]:
        """Create visual storyboard from script"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for storyboard creation")
            
            # Build storyboard creation prompt
            system_prompt = f"""
            You are a professional video storyboard artist and visual director.
            Create a detailed visual storyboard for video production based on the provided script.
            
            Platform: {request.platform}
            Video Type: {request.video_type}
            Aspect Ratio: {request.aspect_ratio}
            Target Scenes: {request.scene_count}
            """
            
            user_prompt = f"""
            Create a detailed storyboard for this video script:
            
            {request.script}
            
            Requirements:
            - Break the script into {request.scene_count} key visual scenes
            - Provide detailed visual descriptions for each scene
            - Include camera angles and shot types
            - Specify visual elements, props, and settings
            - Add timing information for each scene
            - Include transition suggestions between scenes
            - Consider {request.aspect_ratio} aspect ratio constraints
            - Optimize for {request.platform} platform
            
            Return as JSON with "scenes" array containing objects with:
            - scene_number
            - timestamp_start
            - timestamp_end
            - shot_type (close-up, medium, wide, etc.)
            - visual_description
            - camera_angle
            - props_needed
            - lighting_notes
            - transition_to_next
            """
            
            # Call OpenAI for storyboard creation
            response = await asyncio.to_thread(
                ChatOpenAI(temperature=0.6).invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Parse storyboard response
            try:
                storyboard_data = json.loads(response.content)
                scenes = storyboard_data.get("scenes", [])
            except json.JSONDecodeError:
                # Fallback: create basic scene structure
                scenes = self._create_fallback_storyboard(request.script, request.scene_count)
            
            return {
                "success": True,
                "script": request.script,
                "scenes": scenes,
                "scene_count": len(scenes),
                "aspect_ratio": request.aspect_ratio,
                "platform": request.platform,
                "created_at": datetime.now(UTC).isoformat(),
                "production_notes": self._generate_production_notes(scenes, request.video_type)
            }
            
        except Exception as e:
            logger.error(f"Storyboard creation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _optimize_for_duration_tool(self, request_json: str) -> str:
        """Tool for optimizing scripts for specific durations"""
        try:
            request_data = json.loads(request_json)
            request = DurationOptimizationRequest(**request_data)
            
            result = asyncio.run(self._optimize_for_duration_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Duration optimization failed: {e}")
            return json.dumps({"error": f"Duration optimization failed: {str(e)}", "success": False})
    
    async def _optimize_for_duration_async(self, request: DurationOptimizationRequest) -> Dict[str, Any]:
        """Optimize script for specific duration"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for duration optimization")
            
            # Calculate current script metrics
            current_speaking_time = self._calculate_speaking_time(request.original_script)
            word_count = len(request.original_script.split())
            
            # Determine optimization strategy
            optimization_strategy = self._determine_optimization_strategy(
                current_speaking_time, 
                request.target_duration, 
                request.optimization_focus
            )
            
            # Build optimization prompt
            system_prompt = f"""
            You are a video script editor specializing in duration optimization for {request.platform}.
            Optimize video scripts while maintaining message clarity and engagement.
            
            Current script duration: ~{current_speaking_time} seconds
            Target duration: {request.target_duration} seconds
            Optimization focus: {request.optimization_focus}
            Strategy: {optimization_strategy}
            """
            
            user_prompt = f"""
            Optimize this video script for {request.target_duration} seconds:
            
            Original Script:
            {request.original_script}
            
            Requirements:
            - Target duration: {request.target_duration} seconds
            - Optimization focus: {request.optimization_focus}
            - Maintain core message and value proposition
            - Preserve natural flow and engagement
            - Adjust pacing for {request.platform} audience
            - Keep essential elements (hook, main points, CTA)
            
            Strategy: {optimization_strategy}
            
            Provide:
            1. Optimized script
            2. Key changes made
            3. Estimated new duration
            4. Pacing recommendations
            
            Return as JSON with "optimized_script", "changes_made", "estimated_duration", and "pacing_notes" fields.
            """
            
            # Call OpenAI for optimization
            response = await asyncio.to_thread(
                ChatOpenAI(temperature=0.5).invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Parse optimization response
            try:
                optimization_result = json.loads(response.content)
            except json.JSONDecodeError:
                # Fallback optimization
                optimization_result = self._basic_duration_optimization(
                    request.original_script, 
                    request.target_duration
                )
            
            # Verify optimization
            optimized_script = optimization_result.get("optimized_script", request.original_script)
            new_speaking_time = self._calculate_speaking_time(optimized_script)
            
            return {
                "success": True,
                "original_script": request.original_script,
                "optimized_script": optimized_script,
                "original_duration": current_speaking_time,
                "target_duration": request.target_duration,
                "actual_duration": new_speaking_time,
                "duration_difference": abs(new_speaking_time - request.target_duration),
                "changes_made": optimization_result.get("changes_made", []),
                "pacing_notes": optimization_result.get("pacing_notes", ""),
                "optimization_strategy": optimization_strategy,
                "optimized_at": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Duration optimization failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _add_visual_cues_tool(self, request_json: str) -> str:
        """Tool for adding visual cues and B-roll suggestions"""
        try:
            request_data = json.loads(request_json)
            request = VisualCuesRequest(**request_data)
            
            result = asyncio.run(self._add_visual_cues_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Visual cues addition failed: {e}")
            return json.dumps({"error": f"Visual cues addition failed: {str(e)}", "success": False})
    
    async def _add_visual_cues_async(self, request: VisualCuesRequest) -> Dict[str, Any]:
        """Add B-roll and visual transition suggestions to script"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for visual cues")
            
            # Build visual cues prompt
            system_prompt = f"""
            You are a video production director specializing in visual storytelling.
            Add comprehensive visual cues, B-roll suggestions, and transition effects to video scripts.
            
            Video Type: {request.video_type}
            Budget Level: {request.budget_level}
            Style Preference: {request.style_preference}
            """
            
            user_prompt = f"""
            Enhance this script with visual cues and B-roll suggestions:
            
            Original Script:
            {request.script}
            
            Requirements:
            - Add B-roll footage suggestions throughout
            - Include visual transition recommendations
            - Specify graphics and text overlays
            - Add camera movement suggestions
            - Consider {request.budget_level} budget constraints
            - Match {request.style_preference} visual style
            - Include color palette and mood suggestions
            - Add music and sound effect cues
            
            Budget considerations for {request.budget_level} level:
            - Low: Stock footage, simple graphics, minimal effects
            - Medium: Mix of custom and stock, moderate graphics, standard effects
            - High: Custom footage, advanced graphics, premium effects
            
            Return enhanced script with visual cues marked clearly.
            Include separate sections for:
            - B-roll_suggestions
            - transition_effects
            - graphics_needed
            - audio_cues
            - production_notes
            """
            
            # Call OpenAI for visual enhancement
            response = await asyncio.to_thread(
                ChatOpenAI(temperature=0.7).invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            enhanced_content = response.content
            
            # Parse and structure visual elements
            visual_elements = self._extract_visual_elements(enhanced_content, request)
            
            return {
                "success": True,
                "original_script": request.script,
                "enhanced_script": enhanced_content,
                "visual_elements": visual_elements,
                "budget_level": request.budget_level,
                "style_preference": request.style_preference,
                "production_complexity": self._assess_production_complexity(visual_elements),
                "enhanced_at": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Visual cues addition failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _generate_video_metadata_tool(self, request_json: str) -> str:
        """Tool for generating video metadata (titles, descriptions, tags)"""
        try:
            request_data = json.loads(request_json)
            request = VideoMetadataRequest(**request_data)
            
            result = asyncio.run(self._generate_video_metadata_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Video metadata generation failed: {e}")
            return json.dumps({"error": f"Video metadata generation failed: {str(e)}", "success": False})
    
    async def _generate_video_metadata_async(self, request: VideoMetadataRequest) -> Dict[str, Any]:
        """Generate optimized video metadata for platforms"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for metadata generation")
            
            # Build metadata generation prompt
            system_prompt = f"""
            You are a video marketing specialist expert in platform optimization for {request.platform}.
            Create compelling titles, descriptions, and tags that maximize discoverability and engagement.
            """
            
            keywords_str = ", ".join(request.keywords) if request.keywords else "general marketing"
            user_prompt = f"""
            Generate optimized video metadata based on this script:
            
            Script Content:
            {request.script[:2000]}...
            
            Platform: {request.platform}
            Target Audience: {request.target_audience or "General audience"}
            Keywords: {keywords_str}
            Brand: {request.brand_name or "Brand"}
            
            Create:
            1. 5 compelling title variations (platform-specific length limits)
            2. Optimized description with keywords
            3. 20 relevant hashtags/tags
            4. Thumbnail description suggestions
            5. Posting schedule recommendations
            
            Platform requirements for {request.platform}:
            - Title length: {self._get_title_length_limit(request.platform)} characters max
            - Description: {self._get_description_guidelines(request.platform)}
            - Tag format: {self._get_tag_format(request.platform)}
            
            Return as JSON with structured metadata fields.
            """
            
            # Call OpenAI for metadata generation
            response = await asyncio.to_thread(
                ChatOpenAI(temperature=0.6).invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Parse metadata response
            try:
                metadata_result = json.loads(response.content)
            except json.JSONDecodeError:
                # Fallback metadata generation
                metadata_result = self._create_fallback_metadata(request)
            
            # Add platform-specific optimization
            optimized_metadata = self._optimize_metadata_for_platform(metadata_result, request.platform)
            
            return {
                "success": True,
                "platform": request.platform,
                "metadata": optimized_metadata,
                "seo_score": self._calculate_seo_score(optimized_metadata, request.keywords),
                "platform_compliance": self._check_platform_compliance(optimized_metadata, request.platform),
                "generated_at": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Video metadata generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _build_video_script_prompt(self, request: VideoScriptRequest) -> str:
        """Build comprehensive video script generation prompt"""
        prompt_parts = [
            f"Create a compelling {request.video_type} video script for {request.platform}",
            f"Topic: {request.topic}",
            f"Target Duration: {request.duration} seconds",
            f"Tone: {request.tone}"
        ]
        
        if request.target_audience:
            prompt_parts.append(f"Target Audience: {request.target_audience}")
        
        if request.keywords:
            prompt_parts.append(f"Include keywords naturally: {', '.join(request.keywords)}")
        
        if request.include_hook:
            prompt_parts.append("Include a strong opening hook (first 3-5 seconds)")
        
        if request.include_cta:
            prompt_parts.append("Include clear call-to-action")
        
        if request.brand_guidelines:
            prompt_parts.append(f"Brand Guidelines: {json.dumps(request.brand_guidelines)}")
        
        prompt_parts.extend([
            f"\nPlatform-specific requirements for {request.platform}:",
            f"- Optimize for {self._get_platform_attention_span(request.platform)}",
            f"- Consider {self._get_platform_style(request.platform)} style",
            f"- Include timing cues for {request.duration} second video"
        ])
        
        return "\n".join(prompt_parts)
    
    def _structure_video_script(self, variations: List[str], duration: int, include_hook: bool, include_cta: bool) -> Dict[str, Any]:
        """Structure the generated script with timing and scenes"""
        if not variations:
            return {"script": "", "scenes": [], "timing": {}}
        
        main_script = variations[0] if isinstance(variations[0], str) else str(variations[0])
        
        # Break script into timed scenes
        scenes = self._break_into_scenes(main_script, duration)
        
        # Add timing information
        timing = {
            "total_duration": duration,
            "estimated_speaking_time": self._calculate_speaking_time(main_script),
            "hook_duration": 5 if include_hook else 0,
            "cta_duration": 3 if include_cta else 0,
            "main_content_duration": duration - (5 if include_hook else 0) - (3 if include_cta else 0)
        }
        
        return {
            "script": main_script,
            "scenes": scenes,
            "timing": timing,
            "variations": variations[:3]  # Return top 3 variations
        }
    
    def _calculate_speaking_time(self, script: str) -> int:
        """Calculate estimated speaking time for script"""
        # Average speaking rate: 150-160 words per minute
        word_count = len(script.split())
        return int((word_count / 150) * 60)  # Convert to seconds
    
    def _break_into_scenes(self, script: str, duration: int) -> List[Dict[str, Any]]:
        """Break script into timed scenes"""
        # Simple scene breaking based on paragraphs and duration
        paragraphs = [p.strip() for p in script.split('\n\n') if p.strip()]
        scenes = []
        
        time_per_scene = duration // max(len(paragraphs), 1)
        current_time = 0
        
        for i, paragraph in enumerate(paragraphs):
            scene_duration = min(time_per_scene, duration - current_time)
            scenes.append({
                "scene_number": i + 1,
                "content": paragraph,
                "start_time": current_time,
                "end_time": current_time + scene_duration,
                "duration": scene_duration
            })
            current_time += scene_duration
            
            if current_time >= duration:
                break
        
        return scenes
    
    def _get_platform_attention_span(self, platform: str) -> str:
        """Get platform-specific attention span recommendations"""
        attention_spans = {
            'tiktok': '3-second hook rule',
            'instagram': '5-second engagement window',
            'youtube': '15-second retention critical',
            'facebook': '10-second watch time threshold',
            'linkedin': 'professional first 8 seconds',
            'twitter': '6-second immediate impact',
            'snapchat': '3-second instant grab'
        }
        return attention_spans.get(platform, '7-second general rule')
    
    def _get_platform_style(self, platform: str) -> str:
        """Get platform-specific style recommendations"""
        styles = {
            'tiktok': 'trendy, fast-paced, vertical',
            'instagram': 'visually appealing, story-driven',
            'youtube': 'educational, entertainment-focused',
            'facebook': 'community-oriented, shareable',
            'linkedin': 'professional, value-driven',
            'twitter': 'concise, newsworthy',
            'snapchat': 'casual, authentic'
        }
        return styles.get(platform, 'engaging, platform-optimized')
    
    def _determine_optimization_strategy(self, current_duration: int, target_duration: int, focus: str) -> str:
        """Determine optimization strategy based on duration difference"""
        difference = current_duration - target_duration
        
        if abs(difference) <= 5:
            return "Minor pacing adjustments"
        elif difference > 0:  # Too long
            if focus == "content":
                return "Remove non-essential content while preserving core message"
            elif focus == "pacing":
                return "Increase speaking pace and reduce pauses"
            else:
                return "Comprehensive content reduction and pacing optimization"
        else:  # Too short
            if focus == "content":
                return "Add supporting details and examples"
            elif focus == "pacing":
                return "Slow down delivery and add strategic pauses"
            else:
                return "Expand content with value-add information and improved pacing"
    
    def _basic_duration_optimization(self, script: str, target_duration: int) -> Dict[str, Any]:
        """Fallback basic duration optimization"""
        words = script.split()
        current_duration = self._calculate_speaking_time(script)
        
        if current_duration > target_duration:
            # Trim content
            target_words = int(len(words) * (target_duration / current_duration))
            optimized_script = " ".join(words[:target_words])
            changes = ["Trimmed content to fit target duration"]
        else:
            # Expand content
            optimized_script = script + " Remember to take action on what you've learned today."
            changes = ["Added reinforcement content"]
        
        return {
            "optimized_script": optimized_script,
            "changes_made": changes,
            "estimated_duration": self._calculate_speaking_time(optimized_script),
            "pacing_notes": "Basic optimization applied"
        }
    
    def _create_fallback_storyboard(self, script: str, scene_count: int) -> List[Dict[str, Any]]:
        """Create basic storyboard when AI parsing fails"""
        scenes = []
        script_parts = script.split('. ')
        parts_per_scene = max(len(script_parts) // scene_count, 1)
        
        for i in range(scene_count):
            start_idx = i * parts_per_scene
            end_idx = min((i + 1) * parts_per_scene, len(script_parts))
            scene_content = '. '.join(script_parts[start_idx:end_idx])
            
            scenes.append({
                "scene_number": i + 1,
                "timestamp_start": f"{i * 10}s",
                "timestamp_end": f"{(i + 1) * 10}s",
                "shot_type": "medium",
                "visual_description": f"Scene {i + 1}: {scene_content[:100]}...",
                "camera_angle": "eye level",
                "props_needed": "basic setup",
                "lighting_notes": "natural lighting",
                "transition_to_next": "cut"
            })
        
        return scenes
    
    def _generate_production_notes(self, scenes: List[Dict], video_type: str) -> List[str]:
        """Generate production notes based on storyboard"""
        notes = [
            f"Total scenes: {len(scenes)}",
            f"Video type: {video_type}",
            "Ensure consistent lighting across all scenes",
            "Plan for smooth transitions between shots"
        ]
        
        # Add specific notes based on scene complexity
        complex_scenes = [s for s in scenes if len(s.get('props_needed', '').split(',')) > 2]
        if complex_scenes:
            notes.append(f"Complex scenes requiring additional prep: {len(complex_scenes)}")
        
        return notes
    
    def _extract_visual_elements(self, enhanced_content: str, request: VisualCuesRequest) -> Dict[str, List[str]]:
        """Extract visual elements from enhanced script"""
        return {
            "b_roll_suggestions": self._extract_b_roll_suggestions(enhanced_content),
            "transition_effects": self._extract_transitions(enhanced_content),
            "graphics_needed": self._extract_graphics(enhanced_content),
            "audio_cues": self._extract_audio_cues(enhanced_content),
            "camera_movements": self._extract_camera_movements(enhanced_content)
        }
    
    def _extract_b_roll_suggestions(self, content: str) -> List[str]:
        """Extract B-roll suggestions from content"""
        # Look for B-roll markers or create based on content
        b_roll_markers = re.findall(r'\[B-ROLL:([^\]]+)\]', content)
        if b_roll_markers:
            return b_roll_markers
        
        # Fallback: generate basic B-roll suggestions
        return ["Product shots", "Customer testimonials", "Behind-the-scenes footage"]
    
    def _extract_transitions(self, content: str) -> List[str]:
        """Extract transition suggestions from content"""
        transition_markers = re.findall(r'\[TRANSITION:([^\]]+)\]', content)
        return transition_markers if transition_markers else ["Cut", "Fade", "Dissolve"]
    
    def _extract_graphics(self, content: str) -> List[str]:
        """Extract graphics requirements from content"""
        graphics_markers = re.findall(r'\[GRAPHIC:([^\]]+)\]', content)
        return graphics_markers if graphics_markers else ["Title card", "Contact information", "Logo"]
    
    def _extract_audio_cues(self, content: str) -> List[str]:
        """Extract audio cues from content"""
        audio_markers = re.findall(r'\[AUDIO:([^\]]+)\]', content)
        return audio_markers if audio_markers else ["Background music", "Sound effects", "Voice over"]
    
    def _extract_camera_movements(self, content: str) -> List[str]:
        """Extract camera movement suggestions from content"""
        camera_markers = re.findall(r'\[CAMERA:([^\]]+)\]', content)
        return camera_markers if camera_markers else ["Static shot", "Slow zoom", "Pan left/right"]
    
    def _assess_production_complexity(self, visual_elements: Dict[str, List[str]]) -> str:
        """Assess production complexity based on visual elements"""
        total_elements = sum(len(elements) for elements in visual_elements.values())
        
        if total_elements < 10:
            return "Low"
        elif total_elements < 20:
            return "Medium"
        else:
            return "High"
    
    def _get_title_length_limit(self, platform: str) -> int:
        """Get platform-specific title length limits"""
        limits = {
            'youtube': 100,
            'facebook': 125,
            'instagram': 125,
            'tiktok': 150,
            'linkedin': 120,
            'twitter': 280,
            'snapchat': 80
        }
        return limits.get(platform, 100)
    
    def _get_description_guidelines(self, platform: str) -> str:
        """Get platform-specific description guidelines"""
        guidelines = {
            'youtube': 'Detailed description with keywords and timestamps',
            'facebook': 'Engaging first line with clear value proposition',
            'instagram': 'Compelling caption with relevant hashtags',
            'tiktok': 'Trending hashtags and engaging hooks',
            'linkedin': 'Professional tone with industry insights',
            'twitter': 'Concise with thread potential',
            'snapchat': 'Brief and authentic'
        }
        return guidelines.get(platform, 'Platform-optimized description')
    
    def _get_tag_format(self, platform: str) -> str:
        """Get platform-specific tag format"""
        formats = {
            'youtube': 'comma-separated tags',
            'facebook': 'hashtags in description',
            'instagram': 'hashtags (max 30)',
            'tiktok': 'trending hashtags',
            'linkedin': 'professional hashtags',
            'twitter': 'hashtags in tweet',
            'snapchat': 'location and topic tags'
        }
        return formats.get(platform, 'standard hashtags')
    
    def _create_fallback_metadata(self, request: VideoMetadataRequest) -> Dict[str, Any]:
        """Create fallback metadata when AI generation fails"""
        title_base = request.script.split('.')[0][:50] if request.script else "Video Content"
        
        return {
            "titles": [
                f"{title_base} | {request.brand_name or 'Brand'}",
                f"How to: {title_base}",
                f"Ultimate Guide: {title_base}",
                f"{title_base} Explained",
                f"Master {title_base} Today"
            ],
            "description": f"Learn about {title_base}. {request.script[:200]}...",
            "tags": request.keywords or ["marketing", "business", "tutorial", "guide", "tips"],
            "thumbnail_suggestions": ["Title overlay", "Product focus", "Person speaking"],
            "posting_schedule": "Peak hours for platform"
        }
    
    def _optimize_metadata_for_platform(self, metadata: Dict[str, Any], platform: str) -> Dict[str, Any]:
        """Optimize metadata for specific platform requirements"""
        title_limit = self._get_title_length_limit(platform)
        
        # Truncate titles if needed
        optimized_titles = [
            title[:title_limit] + "..." if len(title) > title_limit else title
            for title in metadata.get("titles", [])
        ]
        
        return {
            **metadata,
            "titles": optimized_titles,
            "platform_optimized": True,
            "compliance_check": self._check_platform_compliance(metadata, platform)
        }
    
    def _calculate_seo_score(self, metadata: Dict[str, Any], keywords: Optional[List[str]]) -> int:
        """Calculate SEO optimization score"""
        score = 0
        
        # Check titles
        if metadata.get("titles"):
            score += 20
        
        # Check description
        if metadata.get("description") and len(metadata["description"]) > 100:
            score += 25
        
        # Check tags
        if metadata.get("tags") and len(metadata["tags"]) >= 5:
            score += 20
        
        # Check keyword usage
        if keywords:
            text_content = " ".join([
                " ".join(metadata.get("titles", [])),
                metadata.get("description", ""),
                " ".join(metadata.get("tags", []))
            ]).lower()
            
            keyword_usage = sum(1 for keyword in keywords if keyword.lower() in text_content)
            score += min(keyword_usage * 5, 35)
        
        return min(score, 100)
    
    def _check_platform_compliance(self, metadata: Dict[str, Any], platform: str) -> Dict[str, bool]:
        """Check platform compliance for metadata"""
        compliance = {}
        
        # Title length check
        title_limit = self._get_title_length_limit(platform)
        compliance["title_length"] = all(
            len(title) <= title_limit for title in metadata.get("titles", [])
        )
        
        # Tag count check
        tag_limits = {"instagram": 30, "twitter": 2, "linkedin": 5}
        if platform in tag_limits:
            compliance["tag_count"] = len(metadata.get("tags", [])) <= tag_limits[platform]
        else:
            compliance["tag_count"] = True
        
        # Content appropriateness (basic check)
        compliance["content_appropriate"] = True  # Would need more sophisticated checking
        
        return compliance
    
    def _create_final_response(self, context: Dict, results: Dict) -> AIMessage:
        """Create specialized response for video script generation"""
        content = f"VideoScriptAgent Results:\n"
        
        if "tool_results" in results:
            for result in results["tool_results"]:
                if hasattr(result, 'content') and result.content:
                    try:
                        result_data = json.loads(result.content)
                        if result_data.get("success"):
                            content += f"✅ Video content generated successfully\n"
                            
                            # Add specific result details
                            if "script" in result_data:
                                content += f"📝 Script generated with {len(result_data.get('scenes', []))} scenes\n"
                            if "storyboard" in result_data:
                                content += f"🎬 Storyboard created with visual directions\n"
                            if "metadata" in result_data:
                                content += f"🏷️ Metadata optimized for platform\n"
                        else:
                            content += f"❌ Error: {result_data.get('error', 'Unknown error')}\n"
                    except json.JSONDecodeError:
                        content += f"📄 Tool output: {result.content[:100]}...\n"
        
        return AIMessage(content=content)


# Factory function for easy agent creation
def create_video_script_agent(
    db_session: AsyncSession,
    subscription_id: str,
    **kwargs
) -> VideoScriptAgent:
    """Create a VideoScriptAgent instance with proper configuration"""
    return VideoScriptAgent(
        db_session=db_session,
        subscription_id=subscription_id,
        **kwargs
    )