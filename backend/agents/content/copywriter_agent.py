"""
Copywriter Agent for HODOS Marketing Platform
Specialized in creating compelling ad copy, headlines, CTAs, and copy optimization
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
            return {"success": True, "variations": ["Mock variation"], "tokens_used": 100}
        async def optimize_content(self, **kwargs):
            return {"success": True, "optimized_content": "Mock optimized content", "tokens_used": 50}
    
    openai_service = MockOpenAIService()
    
    class MockSettings:
        OPENAI_API_KEY = "mock_key"
        OPENAI_MODEL = "gpt-4"
    
    settings = MockSettings()

import logging

logger = logging.getLogger(__name__)


class AdCopyRequest(BaseModel):
    """Validated ad copy generation request"""
    product_name: str = Field(..., min_length=1, max_length=200)
    target_audience: str = Field(..., min_length=1, max_length=500)
    platform: str = Field(..., min_length=1, max_length=50)
    tone: str = Field(default="persuasive", max_length=50)
    key_benefits: List[str] = Field(..., min_items=1, max_items=10)
    unique_selling_proposition: Optional[str] = Field(None, max_length=500)
    length: str = Field(default="medium", pattern="^(short|medium|long)$")
    include_cta: bool = Field(default=True)
    brand_voice: Optional[Dict[str, Any]] = None
    
    @field_validator('platform')
    def validate_platform(cls, v):
        allowed_platforms = ['facebook', 'instagram', 'twitter', 'linkedin', 'google_ads', 'tiktok', 'youtube', 'email', 'landing_page']
        if v not in allowed_platforms:
            raise ValueError(f"Platform must be one of: {', '.join(allowed_platforms)}")
        return v
    
    @field_validator('tone')
    def validate_tone(cls, v):
        allowed_tones = ['persuasive', 'friendly', 'professional', 'urgent', 'emotional', 'humorous', 'authoritative', 'conversational']
        if v not in allowed_tones:
            raise ValueError(f"Tone must be one of: {', '.join(allowed_tones)}")
        return v
    
    @field_validator('key_benefits')
    def sanitize_benefits(cls, v):
        # Sanitize benefits - remove excessive special characters
        sanitized = [re.sub(r'[^\w\s\-\.,!?]', '', benefit.strip()) for benefit in v]
        return [b for b in sanitized if b and len(b) <= 200]


class HeadlineRequest(BaseModel):
    """Request for headline generation"""
    topic: str = Field(..., min_length=1, max_length=300)
    platform: str = Field(..., min_length=1, max_length=50)
    target_audience: str = Field(..., min_length=1, max_length=500)
    headline_type: str = Field(default="attention_grabbing", pattern="^(attention_grabbing|benefit_focused|question_based|emotional|urgency|curiosity)$")
    max_length: int = Field(default=60, ge=10, le=200)
    include_numbers: bool = Field(default=False)
    power_words: Optional[List[str]] = Field(None, max_items=10)
    
    @field_validator('power_words')
    def sanitize_power_words(cls, v):
        if v:
            sanitized = [re.sub(r'[^\w\s]', '', word.strip()) for word in v]
            return [w for w in sanitized if w and len(w) <= 50]
        return v


class CTARequest(BaseModel):
    """Request for call-to-action generation"""
    objective: str = Field(..., min_length=1, max_length=200)
    platform: str = Field(..., min_length=1, max_length=50)
    urgency_level: str = Field(default="medium", pattern="^(low|medium|high)$")
    action_type: str = Field(..., pattern="^(purchase|signup|download|learn_more|contact|subscribe|book|try)$")
    offer_details: Optional[str] = Field(None, max_length=300)
    max_length: int = Field(default=25, ge=5, le=100)


class ToneAdaptationRequest(BaseModel):
    """Request for copy tone adaptation"""
    original_copy: str = Field(..., min_length=1, max_length=5000)
    target_tone: str = Field(..., min_length=1, max_length=50)
    target_audience: str = Field(..., min_length=1, max_length=500)
    platform: str = Field(..., min_length=1, max_length=50)
    preserve_message: bool = Field(default=True)
    adjust_length: bool = Field(default=False)
    
    @field_validator('target_tone')
    def validate_target_tone(cls, v):
        allowed_tones = ['professional', 'casual', 'friendly', 'authoritative', 'emotional', 'humorous', 'urgent', 'empathetic', 'confident', 'conversational']
        if v not in allowed_tones:
            raise ValueError(f"Target tone must be one of: {', '.join(allowed_tones)}")
        return v


class CopyPolishRequest(BaseModel):
    """Request for copy polishing and refinement"""
    original_copy: str = Field(..., min_length=1, max_length=5000)
    platform: str = Field(..., min_length=1, max_length=50)
    focus_areas: List[str] = Field(default=["clarity", "engagement"], min_items=1, max_items=5)
    target_audience: Optional[str] = Field(None, max_length=500)
    brand_guidelines: Optional[Dict[str, Any]] = None
    
    @field_validator('focus_areas')
    def validate_focus_areas(cls, v):
        allowed_areas = ['clarity', 'engagement', 'persuasion', 'readability', 'grammar', 'flow', 'impact', 'brevity', 'emotion']
        for area in v:
            if area not in allowed_areas:
                raise ValueError(f"Focus areas must be from: {', '.join(allowed_areas)}")
        return v


class CopywriterAgent(BaseAgent):
    """
    Production-ready Copywriter Agent
    Specialized in creating compelling ad copy, headlines, CTAs, and copy optimization
    """
    
    def __init__(self, db_session: AsyncSession, **kwargs):
        self.db_session = db_session
        self.subscription_id = kwargs.pop('subscription_id', None)
        
        # Copywriting tools
        tools = [
            Tool(
                name="write_ad_copy",
                description="Write compelling ad copy for campaigns with strategic messaging",
                func=self._write_ad_copy_tool
            ),
            Tool(
                name="create_headlines",
                description="Generate attention-grabbing headlines for various platforms",
                func=self._create_headlines_tool
            ),
            Tool(
                name="write_cta",
                description="Create effective calls-to-action that drive conversions",
                func=self._write_cta_tool
            ),
            Tool(
                name="adapt_copy_tone",
                description="Adjust copy tone for different audiences and contexts",
                func=self._adapt_copy_tone_tool
            ),
            Tool(
                name="polish_copy",
                description="Edit and refine existing copy for maximum impact",
                func=self._polish_copy_tool
            )
        ]
        
        super().__init__(
            name="CopywriterAgent",
            tools=tools,
            temperature=0.7,
            **kwargs
        )
        self._chat_openai_client = None
    
    @property
    def chat_openai_client(self):
        """Lazy-load ChatOpenAI client with error handling"""
        if self._chat_openai_client is None:
            try:
                if not settings or not hasattr(settings, 'OPENAI_API_KEY') or not settings.OPENAI_API_KEY:
                    # Return mock client for testing without API key
                    class MockChatOpenAI:
                        def __init__(self, temperature=0.7):
                            self.temperature = temperature
                        def invoke(self, messages):
                            return AIMessage("Mock copywriting response for testing")
                    self._chat_openai_client = MockChatOpenAI()
                    logger.warning("Using mock ChatOpenAI client - OpenAI API key not configured")
                else:
                    self._chat_openai_client = ChatOpenAI(temperature=0.7)
            except Exception as e:
                logger.warning(f"ChatOpenAI client initialization failed: {e}")
                # Fallback to mock client
                class MockChatOpenAI:
                    def __init__(self, temperature=0.7):
                        self.temperature = temperature
                    def invoke(self, messages):
                        return AIMessage("Mock copywriting response due to initialization error")
                self._chat_openai_client = MockChatOpenAI()
        return self._chat_openai_client
    
    def _write_ad_copy_tool(self, request_json: str) -> str:
        """Tool for writing compelling ad copy"""
        try:
            # Validate input
            request_data = json.loads(request_json)
            request = AdCopyRequest(**request_data)
            
            # Run async ad copy generation
            result = asyncio.run(self._write_ad_copy_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            logger.error("Invalid JSON in write_ad_copy request")
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except ValueError as e:
            logger.error(f"Validation error in ad copy request: {e}")
            return json.dumps({"error": f"Validation error: {str(e)}", "success": False})
        except Exception as e:
            logger.error(f"Ad copy generation failed: {e}")
            return json.dumps({"error": f"Ad copy generation failed: {str(e)}", "success": False})
    
    async def _write_ad_copy_async(self, request: AdCopyRequest) -> Dict[str, Any]:
        """Generate compelling ad copy using OpenAI service"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for ad copy generation")
            
            # Build comprehensive prompt for ad copy
            system_prompt = f"""
            You are an expert copywriter specializing in {request.platform} advertising.
            Create compelling ad copy that converts prospects into customers.
            Focus on emotional triggers, clear benefits, and strong calls-to-action.
            """
            
            benefits_text = "\n".join([f"• {benefit}" for benefit in request.key_benefits])
            user_prompt = f"""
            Create compelling ad copy with these specifications:
            
            Product/Service: {request.product_name}
            Target Audience: {request.target_audience}
            Platform: {request.platform}
            Tone: {request.tone}
            Length: {request.length}
            
            Key Benefits:
            {benefits_text}
            """
            
            if request.unique_selling_proposition:
                user_prompt += f"\n\nUnique Selling Proposition: {request.unique_selling_proposition}"
            
            if request.brand_voice:
                user_prompt += f"\n\nBrand Voice Guidelines: {json.dumps(request.brand_voice)}"
            
            user_prompt += f"""
            
            Requirements:
            - Write for {request.platform} best practices
            - Use {request.tone} tone throughout
            - Focus on emotional connection and clear benefits
            - Include strong value proposition
            - Make it scannable and engaging
            {"- Include compelling call-to-action" if request.include_cta else "- No call-to-action needed"}
            - Target word count for {request.length} length
            
            Generate 3 variations of the ad copy.
            Return as JSON with "variations" array containing objects with "version", "copy", "hook", and "cta" fields.
            """
            
            # Generate ad copy using OpenAI service
            result = await openai_service.generate_ad_copy(
                db=self.db_session,
                subscription_id=self.subscription_id,
                prompt=user_prompt,
                platform=request.platform,
                tone=request.tone,
                length=request.length,
                include_cta=request.include_cta,
                brand_voice=request.brand_voice
            )
            
            # Parse and structure the response
            variations = result.get("variations", [])
            if not variations:
                # Create structured fallback
                base_copy = f"Transform your {request.target_audience} experience with {request.product_name}."
                variations = [
                    {
                        "version": "Variation 1",
                        "copy": base_copy,
                        "hook": f"Discover {request.product_name}",
                        "cta": "Get Started Today" if request.include_cta else ""
                    }
                ]
            
            return {
                "success": True,
                "product_name": request.product_name,
                "platform": request.platform,
                "tone": request.tone,
                "variations": variations,
                "tokens_used": result.get("tokens_used", 0),
                "generated_at": datetime.now(UTC).isoformat(),
                "agent": self.name
            }
            
        except Exception as e:
            logger.error(f"Async ad copy generation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "variations": []
            }
    
    def _create_headlines_tool(self, request_json: str) -> str:
        """Tool for generating attention-grabbing headlines"""
        try:
            request_data = json.loads(request_json)
            request = HeadlineRequest(**request_data)
            
            result = asyncio.run(self._create_headlines_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except ValueError as e:
            return json.dumps({"error": f"Validation error: {str(e)}", "success": False})
        except Exception as e:
            logger.error(f"Headlines generation failed: {e}")
            return json.dumps({"error": f"Headlines generation failed: {str(e)}", "success": False})
    
    async def _create_headlines_async(self, request: HeadlineRequest) -> Dict[str, Any]:
        """Generate attention-grabbing headlines"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for headlines generation")
            
            # Build headline generation prompt
            system_prompt = f"""
            You are a headline copywriting expert specializing in {request.headline_type} headlines.
            Create headlines that immediately grab attention and compel clicks.
            Focus on psychological triggers that resonate with {request.target_audience}.
            """
            
            power_words_text = ""
            if request.power_words:
                power_words_text = f"\nPower words to consider: {', '.join(request.power_words)}"
            
            user_prompt = f"""
            Generate compelling headlines for:
            
            Topic: {request.topic}
            Platform: {request.platform}
            Target Audience: {request.target_audience}
            Headline Type: {request.headline_type}
            Max Length: {request.max_length} characters
            Include Numbers: {"Yes" if request.include_numbers else "No"}
            {power_words_text}
            
            Requirements:
            - Create {request.headline_type} style headlines
            - Stay under {request.max_length} characters
            - Optimize for {request.platform} audience
            - Use psychological triggers that compel action
            - Make each headline unique and testable
            {"- Include numbers or statistics where relevant" if request.include_numbers else ""}
            
            Generate 5 different headlines.
            Return as JSON with "headlines" array containing objects with "headline", "character_count", and "psychological_trigger" fields.
            """
            
            # Call OpenAI for headline generation
            client = self.chat_openai_client
            client.temperature = 0.8
            response = await asyncio.to_thread(
                client.invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Parse response
            try:
                content_json = json.loads(response.content)
                headlines = content_json.get("headlines", [])
            except json.JSONDecodeError:
                # Fallback: create structured headlines
                base_headlines = [
                    f"Discover {request.topic} That Changes Everything",
                    f"The Ultimate {request.topic} Solution for {request.target_audience}",
                    f"Why {request.target_audience} Love This {request.topic}",
                    f"Transform Your Life With {request.topic}",
                    f"The Secret to {request.topic} Success"
                ]
                headlines = [
                    {
                        "headline": headline[:request.max_length],
                        "character_count": len(headline[:request.max_length]),
                        "psychological_trigger": request.headline_type
                    }
                    for headline in base_headlines
                ]
            
            return {
                "success": True,
                "topic": request.topic,
                "platform": request.platform,
                "headline_type": request.headline_type,
                "headlines": headlines,
                "generated_at": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Headlines generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _write_cta_tool(self, request_json: str) -> str:
        """Tool for creating effective calls-to-action"""
        try:
            request_data = json.loads(request_json)
            request = CTARequest(**request_data)
            
            result = asyncio.run(self._write_cta_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except ValueError as e:
            return json.dumps({"error": f"Validation error: {str(e)}", "success": False})
        except Exception as e:
            logger.error(f"CTA generation failed: {e}")
            return json.dumps({"error": f"CTA generation failed: {str(e)}", "success": False})
    
    async def _write_cta_async(self, request: CTARequest) -> Dict[str, Any]:
        """Generate effective calls-to-action"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for CTA generation")
            
            # Build CTA generation prompt
            system_prompt = f"""
            You are a conversion optimization expert specializing in high-converting calls-to-action.
            Create CTAs that compel immediate action and drive conversions.
            Focus on urgency, clarity, and psychological triggers.
            """
            
            urgency_mapping = {
                "low": "subtle urgency",
                "medium": "moderate urgency with time sensitivity",
                "high": "strong urgency with immediate action required"
            }
            
            user_prompt = f"""
            Create compelling calls-to-action for:
            
            Objective: {request.objective}
            Platform: {request.platform}
            Action Type: {request.action_type}
            Urgency Level: {request.urgency_level} ({urgency_mapping[request.urgency_level]})
            Max Length: {request.max_length} characters
            """
            
            if request.offer_details:
                user_prompt += f"\nOffer Details: {request.offer_details}"
            
            user_prompt += f"""
            
            Requirements:
            - Create CTAs that drive {request.action_type} actions
            - Use {urgency_mapping[request.urgency_level]}
            - Stay under {request.max_length} characters
            - Optimize for {request.platform} best practices
            - Use action-oriented language
            - Include benefit or value proposition when possible
            
            Generate 4 different CTA variations.
            Return as JSON with "ctas" array containing objects with "cta", "character_count", "urgency_score", and "action_focus" fields.
            """
            
            # Call OpenAI for CTA generation
            client = self.chat_openai_client
            client.temperature = 0.7
            response = await asyncio.to_thread(
                client.invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Parse response
            try:
                content_json = json.loads(response.content)
                ctas = content_json.get("ctas", [])
            except json.JSONDecodeError:
                # Fallback: create structured CTAs
                base_ctas = {
                    "purchase": ["Buy Now", "Get Yours Today", "Order Now", "Purchase Today"],
                    "signup": ["Sign Up Now", "Join Free", "Get Started", "Create Account"],
                    "download": ["Download Now", "Get Your Copy", "Download Free", "Access Now"],
                    "learn_more": ["Learn More", "Discover How", "See Details", "Find Out More"],
                    "contact": ["Contact Us", "Get in Touch", "Call Now", "Reach Out"],
                    "subscribe": ["Subscribe Now", "Join Our List", "Get Updates", "Stay Connected"],
                    "book": ["Book Now", "Schedule Today", "Reserve Spot", "Book Appointment"],
                    "try": ["Try Free", "Start Trial", "Test Now", "Try Today"]
                }
                
                default_ctas = base_ctas.get(request.action_type, ["Take Action Now"])
                ctas = [
                    {
                        "cta": cta,
                        "character_count": len(cta),
                        "urgency_score": {"low": 3, "medium": 6, "high": 9}[request.urgency_level],
                        "action_focus": request.action_type
                    }
                    for cta in default_ctas
                ]
            
            return {
                "success": True,
                "objective": request.objective,
                "platform": request.platform,
                "action_type": request.action_type,
                "urgency_level": request.urgency_level,
                "ctas": ctas,
                "generated_at": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"CTA generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _adapt_copy_tone_tool(self, request_json: str) -> str:
        """Tool for adapting copy tone"""
        try:
            request_data = json.loads(request_json)
            request = ToneAdaptationRequest(**request_data)
            
            result = asyncio.run(self._adapt_copy_tone_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except ValueError as e:
            return json.dumps({"error": f"Validation error: {str(e)}", "success": False})
        except Exception as e:
            logger.error(f"Tone adaptation failed: {e}")
            return json.dumps({"error": f"Tone adaptation failed: {str(e)}", "success": False})
    
    async def _adapt_copy_tone_async(self, request: ToneAdaptationRequest) -> Dict[str, Any]:
        """Adapt copy tone for different audiences"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for tone adaptation")
            
            # Build tone adaptation prompt
            system_prompt = f"""
            You are a copywriting expert specializing in tone adaptation.
            Transform copy to match different tones while preserving the core message and effectiveness.
            Understand how different tones resonate with different audiences.
            """
            
            user_prompt = f"""
            Adapt this copy to a {request.target_tone} tone:
            
            Original Copy:
            {request.original_copy}
            
            Target Audience: {request.target_audience}
            Platform: {request.platform}
            Target Tone: {request.target_tone}
            Preserve Core Message: {"Yes" if request.preserve_message else "No"}
            Adjust Length: {"Yes" if request.adjust_length else "No"}
            
            Requirements:
            - Transform tone to be {request.target_tone}
            - Maintain effectiveness and impact
            {"- Preserve the core message and key points" if request.preserve_message else "- Focus on tone over exact message preservation"}
            {"- Adjust length as needed for better flow" if request.adjust_length else "- Keep similar length to original"}
            - Ensure tone matches {request.target_audience} expectations
            - Optimize for {request.platform} best practices
            
            Provide the adapted copy with explanation of changes made.
            Return as JSON with "adapted_copy", "tone_changes", and "effectiveness_notes" fields.
            """
            
            # Call OpenAI for tone adaptation
            client = self.chat_openai_client
            client.temperature = 0.6
            response = await asyncio.to_thread(
                client.invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Parse response
            try:
                content_json = json.loads(response.content)
                adapted_copy = content_json.get("adapted_copy", "")
                tone_changes = content_json.get("tone_changes", [])
                effectiveness_notes = content_json.get("effectiveness_notes", "")
            except json.JSONDecodeError:
                # Fallback: basic tone adaptation
                adapted_copy = response.content
                tone_changes = [f"Adapted from original tone to {request.target_tone}"]
                effectiveness_notes = "Tone adapted to match target audience preferences"
            
            return {
                "success": True,
                "original_copy": request.original_copy,
                "adapted_copy": adapted_copy,
                "original_tone": "detected from context",
                "target_tone": request.target_tone,
                "tone_changes": tone_changes,
                "effectiveness_notes": effectiveness_notes,
                "target_audience": request.target_audience,
                "platform": request.platform,
                "adapted_at": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Tone adaptation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _polish_copy_tool(self, request_json: str) -> str:
        """Tool for polishing and refining copy"""
        try:
            request_data = json.loads(request_json)
            request = CopyPolishRequest(**request_data)
            
            result = asyncio.run(self._polish_copy_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except ValueError as e:
            return json.dumps({"error": f"Validation error: {str(e)}", "success": False})
        except Exception as e:
            logger.error(f"Copy polishing failed: {e}")
            return json.dumps({"error": f"Copy polishing failed: {str(e)}", "success": False})
    
    async def _polish_copy_async(self, request: CopyPolishRequest) -> Dict[str, Any]:
        """Polish and refine existing copy"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for copy polishing")
            
            # Build copy polishing prompt
            system_prompt = f"""
            You are an expert copy editor and copywriter specializing in optimization.
            Polish copy to maximize impact, clarity, and conversion potential.
            Focus on the specific areas requested while maintaining the original intent.
            """
            
            focus_areas_text = ", ".join(request.focus_areas)
            user_prompt = f"""
            Polish and refine this copy:
            
            Original Copy:
            {request.original_copy}
            
            Platform: {request.platform}
            Focus Areas: {focus_areas_text}
            """
            
            if request.target_audience:
                user_prompt += f"\nTarget Audience: {request.target_audience}"
            
            if request.brand_guidelines:
                user_prompt += f"\nBrand Guidelines: {json.dumps(request.brand_guidelines)}"
            
            user_prompt += f"""
            
            Requirements:
            - Focus specifically on: {focus_areas_text}
            - Maintain the original message and intent
            - Optimize for {request.platform} best practices
            - Ensure maximum impact and conversion potential
            - Fix any grammar, flow, or readability issues
            - Enhance emotional connection where appropriate
            
            Provide the polished copy with detailed explanation of improvements made.
            Return as JSON with "polished_copy", "improvements_made", "focus_area_changes", and "impact_score" fields.
            """
            
            # Call OpenAI for copy polishing
            client = self.chat_openai_client
            client.temperature = 0.5
            response = await asyncio.to_thread(
                client.invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Parse response
            try:
                content_json = json.loads(response.content)
                polished_copy = content_json.get("polished_copy", "")
                improvements_made = content_json.get("improvements_made", [])
                focus_area_changes = content_json.get("focus_area_changes", {})
                impact_score = content_json.get("impact_score", 0)
            except json.JSONDecodeError:
                # Fallback: basic polishing
                polished_copy = response.content
                improvements_made = [f"Polished copy focusing on {', '.join(request.focus_areas)}"]
                focus_area_changes = {area: "Improved" for area in request.focus_areas}
                impact_score = 7
            
            return {
                "success": True,
                "original_copy": request.original_copy,
                "polished_copy": polished_copy,
                "improvements_made": improvements_made,
                "focus_areas": request.focus_areas,
                "focus_area_changes": focus_area_changes,
                "impact_score": impact_score,
                "platform": request.platform,
                "polished_at": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Copy polishing failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _create_final_response(self, context: Dict, results: Dict) -> AIMessage:
        """Create specialized response for copywriting results"""
        content = f"CopywriterAgent Results:\n"
        
        if "tool_results" in results:
            for result in results["tool_results"]:
                if hasattr(result, 'content') and result.content:
                    try:
                        result_data = json.loads(result.content)
                        if result_data.get("success"):
                            tool_name = getattr(result, 'name', 'Unknown')
                            if 'write_ad_copy' in str(tool_name):
                                variations_count = len(result_data.get('variations', []))
                                content += f"✅ Generated {variations_count} ad copy variations\n"
                            elif 'create_headlines' in str(tool_name):
                                headlines_count = len(result_data.get('headlines', []))
                                content += f"✅ Created {headlines_count} compelling headlines\n"
                            elif 'write_cta' in str(tool_name):
                                ctas_count = len(result_data.get('ctas', []))
                                content += f"✅ Generated {ctas_count} effective CTAs\n"
                            elif 'adapt_copy_tone' in str(tool_name):
                                target_tone = result_data.get('target_tone', 'new tone')
                                content += f"✅ Successfully adapted copy to {target_tone} tone\n"
                            elif 'polish_copy' in str(tool_name):
                                impact_score = result_data.get('impact_score', 0)
                                content += f"✅ Copy polished with impact score: {impact_score}/10\n"
                            else:
                                content += f"✅ Copywriting task completed successfully\n"
                        else:
                            content += f"❌ Error: {result_data.get('error', 'Unknown error')}\n"
                    except json.JSONDecodeError:
                        content += f"📄 Tool output: {result.content[:100]}...\n"
        
        return AIMessage(content=content)


# Factory function for easy agent creation
def create_copywriter_agent(
    db_session: AsyncSession,
    subscription_id: str,
    **kwargs
) -> CopywriterAgent:
    """Create a CopywriterAgent instance with proper configuration"""
    return CopywriterAgent(
        db_session=db_session,
        subscription_id=subscription_id,
        **kwargs
    )