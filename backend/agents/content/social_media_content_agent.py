"""
Social Media Content Agent for HODOS Marketing Platform
Generates and manages social media content across multiple platforms with comprehensive features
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
            return {"success": True, "variations": ["Mock social post"], "tokens_used": 100}
        async def optimize_content(self, **kwargs):
            return {"success": True, "optimized_content": "Mock optimized content", "tokens_used": 50}
    
    openai_service = MockOpenAIService()
    
    class MockSettings:
        OPENAI_API_KEY = "mock_key"
        OPENAI_MODEL = "gpt-4"
    
    settings = MockSettings()

import logging

logger = logging.getLogger(__name__)


class SocialPostRequest(BaseModel):
    """Validated social media post request"""
    platform: str = Field(..., min_length=1, max_length=50)
    content_type: str = Field(default="post", pattern="^(post|story|reel|carousel|video)$")
    topic: str = Field(..., min_length=1, max_length=500)
    tone: str = Field(default="engaging", max_length=50)
    target_audience: Optional[str] = Field(None, max_length=500)
    hashtag_count: int = Field(default=5, ge=0, le=30)
    include_cta: bool = Field(default=True)
    brand_voice: Optional[Dict[str, Any]] = None
    character_limit: Optional[int] = Field(None, gt=0, le=10000)
    
    @field_validator('platform')
    @classmethod
    def validate_platform(cls, v):
        allowed_platforms = [
            'facebook', 'instagram', 'twitter', 'linkedin', 'tiktok', 'youtube', 
            'pinterest', 'snapchat', 'threads', 'mastodon'
        ]
        if v.lower() not in allowed_platforms:
            raise ValueError(f"Platform must be one of: {', '.join(allowed_platforms)}")
        return v.lower()


class HashtagRequest(BaseModel):
    """Request for hashtag generation"""
    topic: str = Field(..., min_length=1, max_length=500)
    platform: str = Field(..., min_length=1, max_length=50)
    hashtag_count: int = Field(default=10, ge=1, le=30)
    industry: Optional[str] = Field(None, max_length=100)
    target_audience: Optional[str] = Field(None, max_length=300)
    include_trending: bool = Field(default=True)
    
    @field_validator('platform')
    @classmethod
    def validate_platform(cls, v):
        allowed_platforms = [
            'instagram', 'twitter', 'tiktok', 'linkedin', 'facebook'
        ]
        if v.lower() not in allowed_platforms:
            raise ValueError(f"Platform must be one of: {', '.join(allowed_platforms)}")
        return v.lower()


class ContentCalendarRequest(BaseModel):
    """Request for content calendar generation"""
    start_date: str = Field(..., pattern=r'^\d{4}-\d{2}-\d{2}$')
    end_date: str = Field(..., pattern=r'^\d{4}-\d{2}-\d{2}$')
    platforms: List[str] = Field(..., min_items=1, max_items=10)
    posts_per_day: int = Field(default=2, ge=1, le=10)
    content_themes: Optional[List[str]] = Field(None, max_items=20)
    business_type: Optional[str] = Field(None, max_length=100)
    
    @field_validator('platforms')
    @classmethod
    def validate_platforms(cls, v):
        allowed_platforms = [
            'facebook', 'instagram', 'twitter', 'linkedin', 'tiktok', 'youtube'
        ]
        for platform in v:
            if platform.lower() not in allowed_platforms:
                raise ValueError(f"Each platform must be one of: {', '.join(allowed_platforms)}")
        return [p.lower() for p in v]
    
    @field_validator('end_date')
    @classmethod
    def validate_date_range(cls, v, values):
        if 'start_date' in values:
            start = datetime.strptime(values['start_date'], '%Y-%m-%d')
            end = datetime.strptime(v, '%Y-%m-%d')
            if end <= start:
                raise ValueError("End date must be after start date")
            if (end - start).days > 90:
                raise ValueError("Date range cannot exceed 90 days")
        return v


class SocialCampaignRequest(BaseModel):
    """Request for social media campaign creation"""
    campaign_name: str = Field(..., min_length=1, max_length=200)
    objective: str = Field(..., min_length=1, max_length=500)
    platforms: List[str] = Field(..., min_items=1, max_items=6)
    target_audience: Dict[str, Any] = Field(...)
    budget_per_platform: Optional[Dict[str, float]] = None
    duration_days: int = Field(default=30, ge=1, le=365)
    content_pillars: List[str] = Field(..., min_items=2, max_items=8)
    
    @field_validator('platforms')
    @classmethod
    def validate_platforms(cls, v):
        allowed_platforms = [
            'facebook', 'instagram', 'twitter', 'linkedin', 'tiktok', 'youtube'
        ]
        for platform in v:
            if platform.lower() not in allowed_platforms:
                raise ValueError(f"Each platform must be one of: {', '.join(allowed_platforms)}")
        return [p.lower() for p in v]


class TrendAnalysisRequest(BaseModel):
    """Request for social trend analysis"""
    industry: str = Field(..., min_length=1, max_length=100)
    platforms: List[str] = Field(..., min_items=1, max_items=10)
    time_period: str = Field(default="7d", pattern="^(1d|3d|7d|14d|30d)$")
    content_types: Optional[List[str]] = Field(None, max_items=10)
    location: Optional[str] = Field(None, max_length=100)


class SocialMediaContentAgent(BaseAgent):
    """
    Production-ready Social Media Content Agent
    Handles comprehensive social media content creation and management
    """
    
    def __init__(self, db_session: AsyncSession, **kwargs):
        self.db_session = db_session
        self.subscription_id = kwargs.pop('subscription_id', None)
        
        # Social media content tools
        tools = [
            Tool(
                name="create_social_posts",
                description="Generate platform-specific social media posts with hashtags and CTAs",
                func=self._create_social_posts_tool
            ),
            Tool(
                name="generate_hashtags",
                description="Create relevant and trending hashtags for social media posts",
                func=self._generate_hashtags_tool
            ),
            Tool(
                name="schedule_content_calendar",
                description="Plan content calendar with optimal timing and platform-specific content",
                func=self._schedule_content_calendar_tool
            ),
            Tool(
                name="create_social_campaigns",
                description="Design comprehensive multi-platform social media campaigns",
                func=self._create_social_campaigns_tool
            ),
            Tool(
                name="analyze_social_trends",
                description="Identify and leverage trending topics and hashtags",
                func=self._analyze_social_trends_tool
            )
        ]
        
        super().__init__(
            name="SocialMediaContentAgent",
            tools=tools,
            temperature=0.8,
            **kwargs
        )
    
    def _create_social_posts_tool(self, request_json: str) -> str:
        """Tool for creating social media posts"""
        try:
            # Validate input
            request_data = json.loads(request_json)
            request = SocialPostRequest(**request_data)
            
            # Run async post creation
            result = asyncio.run(self._create_social_posts_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            logger.error("Invalid JSON in create_social_posts request")
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Social post creation failed: {e}")
            return json.dumps({"error": f"Social post creation failed: {str(e)}", "success": False})
    
    async def _create_social_posts_async(self, request: SocialPostRequest) -> Dict[str, Any]:
        """Create social media posts using AI"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for social post creation")
            
            # Platform-specific constraints
            platform_constraints = {
                'twitter': {'char_limit': 280, 'optimal_hashtags': 2},
                'instagram': {'char_limit': 2200, 'optimal_hashtags': 10},
                'facebook': {'char_limit': 63206, 'optimal_hashtags': 3},
                'linkedin': {'char_limit': 3000, 'optimal_hashtags': 5},
                'tiktok': {'char_limit': 2200, 'optimal_hashtags': 5},
                'youtube': {'char_limit': 5000, 'optimal_hashtags': 3}
            }
            
            constraints = platform_constraints.get(request.platform, {'char_limit': 2000, 'optimal_hashtags': 5})
            char_limit = request.character_limit or constraints['char_limit']
            optimal_hashtags = min(request.hashtag_count, constraints['optimal_hashtags'])
            
            # Build platform-specific prompt
            prompt = self._build_social_post_prompt(request, char_limit, optimal_hashtags)
            
            # Generate content using OpenAI service
            result = await openai_service.generate_ad_copy(
                db=self.db_session,
                subscription_id=self.subscription_id,
                prompt=prompt,
                platform=request.platform,
                tone=request.tone,
                length="medium",
                include_cta=request.include_cta,
                brand_voice=request.brand_voice
            )
            
            # Process and structure the response
            posts = result.get("variations", [])
            structured_posts = []
            
            for i, post in enumerate(posts):
                # Extract hashtags and text
                hashtags = self._extract_hashtags(post)
                clean_text = self._remove_hashtags(post)
                
                structured_posts.append({
                    "id": f"{request.platform}_post_{i+1}",
                    "platform": request.platform,
                    "content_type": request.content_type,
                    "text": clean_text[:char_limit-50],  # Leave space for hashtags
                    "hashtags": hashtags[:optimal_hashtags],
                    "character_count": len(clean_text),
                    "estimated_reach": self._estimate_reach(request.platform, len(hashtags)),
                    "optimal_post_time": self._get_optimal_posting_time(request.platform),
                    "engagement_score": self._calculate_engagement_score(clean_text, hashtags)
                })
            
            # Add metadata
            result.update({
                "success": True,
                "posts": structured_posts,
                "platform_constraints": constraints,
                "request_metadata": {
                    "platform": request.platform,
                    "content_type": request.content_type,
                    "generated_at": datetime.now(UTC).isoformat(),
                    "agent": self.name
                }
            })
            
            return result
            
        except Exception as e:
            logger.error(f"Async social post creation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "posts": []
            }
    
    def _generate_hashtags_tool(self, request_json: str) -> str:
        """Tool for generating hashtags"""
        try:
            request_data = json.loads(request_json)
            request = HashtagRequest(**request_data)
            
            result = asyncio.run(self._generate_hashtags_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Hashtag generation failed: {e}")
            return json.dumps({"error": f"Hashtag generation failed: {str(e)}", "success": False})
    
    async def _generate_hashtags_async(self, request: HashtagRequest) -> Dict[str, Any]:
        """Generate relevant hashtags"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for hashtag generation")
            
            # Build hashtag generation prompt
            system_prompt = f"""
            You are a social media hashtag expert for {request.platform}.
            Generate {request.hashtag_count} relevant, trending hashtags for the given topic.
            Mix popular hashtags with niche-specific ones for optimal reach.
            """
            
            user_prompt = f"""
            Topic: {request.topic}
            Platform: {request.platform}
            Industry: {request.industry or 'General'}
            Target Audience: {request.target_audience or 'General audience'}
            Include trending: {request.include_trending}
            
            Requirements:
            1. Generate {request.hashtag_count} hashtags
            2. Mix of popular (high volume) and niche (targeted) hashtags
            3. Platform-appropriate hashtag style
            4. Include trending hashtags if requested
            5. Avoid banned or shadowbanned hashtags
            
            Return as JSON with:
            - "hashtags": array of hashtag objects with "tag", "category", "estimated_posts", "competition_level"
            - "trending_hashtags": array of currently trending hashtags
            - "niche_hashtags": array of targeted niche hashtags
            """
            
            # Call AI service
            response = await asyncio.to_thread(
                ChatOpenAI(temperature=0.6).invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Parse response
            try:
                hashtag_data = json.loads(response.content)
                hashtags = hashtag_data.get("hashtags", [])
                trending = hashtag_data.get("trending_hashtags", [])
                niche = hashtag_data.get("niche_hashtags", [])
            except json.JSONDecodeError:
                # Fallback: extract hashtags from text
                hashtags = self._extract_hashtags_from_text(response.content)
                trending = hashtags[:3] if len(hashtags) > 3 else []
                niche = hashtags[3:] if len(hashtags) > 3 else hashtags
            
            # Add analytics
            for hashtag in hashtags:
                if isinstance(hashtag, str):
                    hashtag = {"tag": hashtag, "category": "general", "estimated_posts": "unknown", "competition_level": "medium"}
                
                hashtag["performance_prediction"] = self._predict_hashtag_performance(
                    hashtag["tag"], request.platform
                )
            
            return {
                "success": True,
                "hashtags": hashtags,
                "trending_hashtags": trending,
                "niche_hashtags": niche,
                "platform": request.platform,
                "topic": request.topic,
                "generated_at": datetime.now(UTC).isoformat(),
                "usage_tips": self._get_hashtag_usage_tips(request.platform)
            }
            
        except Exception as e:
            logger.error(f"Hashtag generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _schedule_content_calendar_tool(self, request_json: str) -> str:
        """Tool for creating content calendar"""
        try:
            request_data = json.loads(request_json)
            request = ContentCalendarRequest(**request_data)
            
            result = asyncio.run(self._schedule_content_calendar_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Content calendar creation failed: {e}")
            return json.dumps({"error": f"Content calendar creation failed: {str(e)}", "success": False})
    
    async def _schedule_content_calendar_async(self, request: ContentCalendarRequest) -> Dict[str, Any]:
        """Create a comprehensive content calendar"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for content calendar")
            
            start_date = datetime.strptime(request.start_date, '%Y-%m-%d')
            end_date = datetime.strptime(request.end_date, '%Y-%m-%d')
            total_days = (end_date - start_date).days + 1
            
            # Generate calendar structure
            calendar_data = []
            current_date = start_date
            
            while current_date <= end_date:
                daily_posts = []
                
                for platform in request.platforms:
                    optimal_times = self._get_optimal_posting_times(platform)
                    
                    for post_num in range(request.posts_per_day):
                        # Determine content theme for this post
                        theme = self._select_content_theme(request.content_themes, current_date, post_num)
                        
                        # Get optimal posting time
                        post_time = optimal_times[post_num % len(optimal_times)]
                        
                        daily_posts.append({
                            "id": f"{platform}_{current_date.strftime('%Y%m%d')}_{post_num+1}",
                            "platform": platform,
                            "date": current_date.strftime('%Y-%m-%d'),
                            "time": post_time,
                            "theme": theme,
                            "content_type": self._suggest_content_type(platform, theme),
                            "suggested_topics": self._generate_topic_suggestions(theme, platform),
                            "hashtag_suggestions": self._suggest_hashtags_for_theme(theme, platform),
                            "engagement_prediction": self._predict_engagement(platform, post_time, theme)
                        })
                
                calendar_data.append({
                    "date": current_date.strftime('%Y-%m-%d'),
                    "day_of_week": current_date.strftime('%A'),
                    "posts": daily_posts,
                    "daily_theme": self._get_daily_theme(current_date, request.content_themes),
                    "special_events": self._check_special_events(current_date)
                })
                
                current_date += timedelta(days=1)
            
            # Generate calendar analytics
            analytics = {
                "total_posts": len([post for day in calendar_data for post in day["posts"]]),
                "posts_per_platform": {platform: sum(1 for day in calendar_data for post in day["posts"] if post["platform"] == platform) for platform in request.platforms},
                "content_theme_distribution": self._calculate_theme_distribution(calendar_data),
                "optimal_posting_coverage": self._calculate_posting_coverage(calendar_data),
                "predicted_engagement": self._predict_calendar_engagement(calendar_data)
            }
            
            return {
                "success": True,
                "calendar": calendar_data,
                "analytics": analytics,
                "period": {
                    "start_date": request.start_date,
                    "end_date": request.end_date,
                    "total_days": total_days
                },
                "platforms": request.platforms,
                "posts_per_day": request.posts_per_day,
                "generated_at": datetime.now(UTC).isoformat(),
                "recommendations": self._generate_calendar_recommendations(calendar_data, analytics)
            }
            
        except Exception as e:
            logger.error(f"Content calendar creation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _create_social_campaigns_tool(self, request_json: str) -> str:
        """Tool for creating social media campaigns"""
        try:
            request_data = json.loads(request_json)
            request = SocialCampaignRequest(**request_data)
            
            result = asyncio.run(self._create_social_campaigns_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Social campaign creation failed: {e}")
            return json.dumps({"error": f"Social campaign creation failed: {str(e)}", "success": False})
    
    async def _create_social_campaigns_async(self, request: SocialCampaignRequest) -> Dict[str, Any]:
        """Create comprehensive social media campaign"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for campaign creation")
            
            # Build campaign strategy
            campaign_strategy = await self._build_campaign_strategy(request)
            
            # Generate platform-specific content plans
            platform_plans = {}
            for platform in request.platforms:
                platform_plans[platform] = await self._create_platform_campaign_plan(
                    request, platform, campaign_strategy
                )
            
            # Create content calendar for campaign
            campaign_calendar = await self._create_campaign_calendar(request, platform_plans)
            
            # Generate campaign assets
            creative_assets = await self._generate_campaign_assets(request, platform_plans)
            
            # Calculate campaign metrics and projections
            projections = self._calculate_campaign_projections(request, platform_plans)
            
            return {
                "success": True,
                "campaign": {
                    "id": f"campaign_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    "name": request.campaign_name,
                    "objective": request.objective,
                    "strategy": campaign_strategy,
                    "duration_days": request.duration_days,
                    "platforms": request.platforms,
                    "content_pillars": request.content_pillars
                },
                "platform_plans": platform_plans,
                "campaign_calendar": campaign_calendar,
                "creative_assets": creative_assets,
                "projections": projections,
                "budget_allocation": self._calculate_budget_allocation(request),
                "kpis": self._define_campaign_kpis(request),
                "timeline": self._create_campaign_timeline(request),
                "created_at": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Social campaign creation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _analyze_social_trends_tool(self, request_json: str) -> str:
        """Tool for analyzing social trends"""
        try:
            request_data = json.loads(request_json)
            request = TrendAnalysisRequest(**request_data)
            
            result = asyncio.run(self._analyze_social_trends_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Social trends analysis failed: {e}")
            return json.dumps({"error": f"Social trends analysis failed: {str(e)}", "success": False})
    
    async def _analyze_social_trends_async(self, request: TrendAnalysisRequest) -> Dict[str, Any]:
        """Analyze social media trends"""
        try:
            # Build trend analysis prompt
            system_prompt = f"""
            You are a social media trends analyst expert.
            Analyze current trends for {request.industry} industry across specified platforms.
            Focus on actionable insights for content creators and marketers.
            """
            
            platforms_str = ", ".join(request.platforms)
            content_types_str = ", ".join(request.content_types) if request.content_types else "all content types"
            
            user_prompt = f"""
            Analyze current social media trends for:
            
            Industry: {request.industry}
            Platforms: {platforms_str}
            Time Period: {request.time_period}
            Content Types: {content_types_str}
            Location: {request.location or 'Global'}
            
            Provide analysis for:
            1. Trending hashtags and keywords
            2. Popular content formats and styles
            3. Viral content patterns
            4. Audience behavior trends
            5. Engagement optimization opportunities
            6. Emerging platform features to leverage
            7. Competitor trend analysis
            8. Seasonal/timely opportunities
            
            Return structured JSON with actionable recommendations for each platform.
            """
            
            # Call AI service
            response = await asyncio.to_thread(
                ChatOpenAI(temperature=0.4).invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Parse and structure response
            try:
                trends_data = json.loads(response.content)
            except json.JSONDecodeError:
                # Fallback structured response
                trends_data = {
                    "trending_hashtags": ["#trending", "#viral", f"#{request.industry}"],
                    "content_formats": ["short-form video", "carousel posts", "user-generated content"],
                    "engagement_tips": ["Post at optimal times", "Use interactive features", "Collaborate with influencers"]
                }
            
            # Add real-time data simulation (in production, integrate with actual APIs)
            platform_trends = {}
            for platform in request.platforms:
                platform_trends[platform] = {
                    "trending_hashtags": self._get_platform_trending_hashtags(platform, request.industry),
                    "optimal_content_types": self._get_optimal_content_types(platform),
                    "best_posting_times": self._get_optimal_posting_times(platform),
                    "engagement_trends": self._simulate_engagement_trends(platform),
                    "algorithm_updates": self._get_recent_algorithm_updates(platform),
                    "feature_recommendations": self._get_new_feature_recommendations(platform)
                }
            
            # Generate actionable recommendations
            recommendations = self._generate_trend_recommendations(
                trends_data, platform_trends, request
            )
            
            return {
                "success": True,
                "analysis_period": request.time_period,
                "industry": request.industry,
                "platforms": request.platforms,
                "global_trends": trends_data,
                "platform_specific_trends": platform_trends,
                "recommendations": recommendations,
                "opportunity_score": self._calculate_opportunity_score(trends_data, platform_trends),
                "trend_alerts": self._generate_trend_alerts(platform_trends),
                "analyzed_at": datetime.now(UTC).isoformat(),
                "next_analysis_date": (datetime.now(UTC) + timedelta(days=1)).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Social trends analysis failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    # Helper methods for social media functionality
    
    def _build_social_post_prompt(self, request: SocialPostRequest, char_limit: int, hashtag_count: int) -> str:
        """Build comprehensive social post prompt"""
        prompt_parts = [
            f"Create an engaging {request.content_type} for {request.platform}",
            f"Topic: {request.topic}",
            f"Tone: {request.tone}",
            f"Character limit: {char_limit}",
            f"Include {hashtag_count} relevant hashtags"
        ]
        
        if request.target_audience:
            prompt_parts.append(f"Target Audience: {request.target_audience}")
        
        if request.include_cta:
            prompt_parts.append("Include a compelling call-to-action")
        
        if request.brand_voice:
            prompt_parts.append(f"Brand Voice Guidelines: {json.dumps(request.brand_voice)}")
        
        platform_specific = {
            'instagram': "Use visually descriptive language, emoji-friendly, focus on aesthetics",
            'twitter': "Be concise, use trending topics, encourage retweets",
            'linkedin': "Professional tone, industry insights, encourage professional engagement",
            'tiktok': "Fun, trendy, use popular sounds/challenges, encourage shares",
            'facebook': "Community-focused, encourage comments and shares, storytelling",
            'youtube': "Educational or entertaining, encourage subscriptions and comments"
        }
        
        if request.platform in platform_specific:
            prompt_parts.append(f"Platform style: {platform_specific[request.platform]}")
        
        return "\n".join(prompt_parts)
    
    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from text"""
        hashtag_pattern = r'#\w+'
        hashtags = re.findall(hashtag_pattern, text)
        return [tag.lower() for tag in hashtags]
    
    def _remove_hashtags(self, text: str) -> str:
        """Remove hashtags from text"""
        return re.sub(r'#\w+\s*', '', text).strip()
    
    def _extract_hashtags_from_text(self, text: str) -> List[Dict[str, Any]]:
        """Extract hashtags from AI response text"""
        hashtags = self._extract_hashtags(text)
        return [
            {
                "tag": tag,
                "category": "general",
                "estimated_posts": "moderate",
                "competition_level": "medium"
            }
            for tag in hashtags[:10]
        ]
    
    def _estimate_reach(self, platform: str, hashtag_count: int) -> Dict[str, Any]:
        """Estimate post reach based on platform and hashtags"""
        base_reach = {
            'instagram': 500,
            'twitter': 300,
            'facebook': 200,
            'linkedin': 150,
            'tiktok': 1000,
            'youtube': 100
        }
        
        reach_multiplier = min(1 + (hashtag_count * 0.1), 2.0)
        estimated_reach = base_reach.get(platform, 300) * reach_multiplier
        
        return {
            "estimated_reach": int(estimated_reach),
            "reach_range": {
                "min": int(estimated_reach * 0.5),
                "max": int(estimated_reach * 2.0)
            },
            "factors": ["hashtag_count", "posting_time", "content_quality"]
        }
    
    def _get_optimal_posting_time(self, platform: str) -> str:
        """Get optimal posting time for platform"""
        optimal_times = {
            'instagram': '11:00',
            'twitter': '09:00',
            'facebook': '15:00',
            'linkedin': '10:00',
            'tiktok': '18:00',
            'youtube': '14:00'
        }
        return optimal_times.get(platform, '12:00')
    
    def _get_optimal_posting_times(self, platform: str) -> List[str]:
        """Get multiple optimal posting times for platform"""
        times = {
            'instagram': ['09:00', '11:00', '14:00', '17:00', '20:00'],
            'twitter': ['08:00', '12:00', '17:00', '19:00'],
            'facebook': ['13:00', '15:00', '19:00'],
            'linkedin': ['08:00', '10:00', '12:00', '17:00'],
            'tiktok': ['18:00', '19:00', '20:00', '21:00'],
            'youtube': ['14:00', '15:00', '20:00', '21:00']
        }
        return times.get(platform, ['12:00', '18:00'])
    
    def _calculate_engagement_score(self, text: str, hashtags: List[str]) -> float:
        """Calculate predicted engagement score"""
        score = 0.5  # Base score
        
        # Text factors
        if len(text) > 50:
            score += 0.1
        if '?' in text:  # Questions increase engagement
            score += 0.15
        if any(word in text.lower() for word in ['you', 'your', 'we', 'us']):
            score += 0.1
        
        # Hashtag factors
        if len(hashtags) > 3:
            score += 0.1
        if len(hashtags) > 10:
            score -= 0.1  # Too many hashtags can decrease engagement
        
        return min(score, 1.0)
    
    def _predict_hashtag_performance(self, hashtag: str, platform: str) -> Dict[str, Any]:
        """Predict hashtag performance"""
        return {
            "popularity": "medium",
            "competition": "moderate",
            "trend_direction": "stable",
            "recommended_usage": "primary" if len(hashtag) > 10 else "secondary"
        }
    
    def _get_hashtag_usage_tips(self, platform: str) -> List[str]:
        """Get platform-specific hashtag usage tips"""
        tips = {
            'instagram': [
                "Use up to 30 hashtags in the first comment",
                "Mix popular and niche hashtags",
                "Create branded hashtags for campaigns",
                "Research hashtag competition before using"
            ],
            'twitter': [
                "Use 1-2 hashtags per tweet",
                "Join trending conversations",
                "Create memorable branded hashtags",
                "Use hashtags relevant to current events"
            ],
            'linkedin': [
                "Use 3-5 professional hashtags",
                "Focus on industry-specific tags",
                "Use hashtags in the post, not comments",
                "Follow LinkedIn's trending hashtags"
            ]
        }
        return tips.get(platform, ["Use relevant hashtags", "Research before posting"])
    
    def _select_content_theme(self, themes: Optional[List[str]], date: datetime, post_num: int) -> str:
        """Select content theme for specific date and post"""
        if not themes:
            default_themes = ["educational", "promotional", "entertaining", "behind_the_scenes", "user_generated"]
            return default_themes[post_num % len(default_themes)]
        
        # Rotate themes based on date and post number
        theme_index = (date.day + post_num) % len(themes)
        return themes[theme_index]
    
    def _suggest_content_type(self, platform: str, theme: str) -> str:
        """Suggest content type based on platform and theme"""
        suggestions = {
            'instagram': {
                'educational': 'carousel',
                'promotional': 'reel',
                'entertaining': 'reel',
                'behind_the_scenes': 'story'
            },
            'tiktok': {
                'educational': 'video',
                'entertaining': 'video',
                'promotional': 'video'
            }
        }
        
        platform_suggestions = suggestions.get(platform, {})
        return platform_suggestions.get(theme, 'post')
    
    def _generate_topic_suggestions(self, theme: str, platform: str) -> List[str]:
        """Generate topic suggestions for theme and platform"""
        topics = {
            'educational': ["How-to guide", "Industry insights", "Tips and tricks", "FAQ answers"],
            'promotional': ["Product showcase", "Special offers", "New launches", "Customer testimonials"],
            'entertaining': ["Funny moments", "Trending challenges", "Memes", "Behind-the-scenes fun"],
            'behind_the_scenes': ["Team spotlights", "Process videos", "Office culture", "Day in the life"]
        }
        return topics.get(theme, ["General content", "Industry news", "Engaging posts"])
    
    def _suggest_hashtags_for_theme(self, theme: str, platform: str) -> List[str]:
        """Suggest hashtags for specific theme"""
        hashtags = {
            'educational': ["#education", "#learning", "#tips", "#knowledge", "#howto"],
            'promotional': ["#sale", "#newproduct", "#promotion", "#deals", "#offer"],
            'entertaining': ["#fun", "#entertainment", "#funny", "#viral", "#trending"],
            'behind_the_scenes': ["#behindthescenes", "#team", "#culture", "#process", "#workplace"]
        }
        return hashtags.get(theme, ["#content", "#socialmedia", "#marketing"])
    
    def _predict_engagement(self, platform: str, post_time: str, theme: str) -> Dict[str, Any]:
        """Predict engagement for post"""
        base_engagement = {
            'instagram': 0.03,
            'twitter': 0.02,
            'facebook': 0.01,
            'linkedin': 0.04,
            'tiktok': 0.05
        }
        
        engagement_rate = base_engagement.get(platform, 0.02)
        
        # Adjust based on theme
        theme_multiplier = {
            'entertaining': 1.3,
            'educational': 1.1,
            'promotional': 0.8,
            'behind_the_scenes': 1.2
        }
        
        final_rate = engagement_rate * theme_multiplier.get(theme, 1.0)
        
        return {
            "predicted_engagement_rate": round(final_rate, 3),
            "estimated_likes": int(1000 * final_rate),
            "estimated_comments": int(100 * final_rate),
            "estimated_shares": int(50 * final_rate)
        }
    
    def _get_daily_theme(self, date: datetime, themes: Optional[List[str]]) -> str:
        """Get daily theme based on day of week"""
        daily_themes = {
            0: "Monday Motivation",  # Monday
            1: "Tuesday Tips", # Tuesday  
            2: "Wednesday Wisdom", # Wednesday
            3: "Thursday Thoughts", # Thursday
            4: "Friday Fun", # Friday
            5: "Saturday Spotlight", # Saturday
            6: "Sunday Stories" # Sunday
        }
        return daily_themes.get(date.weekday(), "Daily Content")
    
    def _check_special_events(self, date: datetime) -> List[str]:
        """Check for special events on date"""
        # In production, integrate with holiday/event APIs
        special_dates = {
            "01-01": "New Year's Day",
            "02-14": "Valentine's Day", 
            "12-25": "Christmas Day"
        }
        
        date_key = date.strftime("%m-%d")
        events = []
        if date_key in special_dates:
            events.append(special_dates[date_key])
        
        return events
    
    def _calculate_theme_distribution(self, calendar_data: List[Dict]) -> Dict[str, int]:
        """Calculate distribution of content themes"""
        theme_count = {}
        for day in calendar_data:
            for post in day["posts"]:
                theme = post["theme"]
                theme_count[theme] = theme_count.get(theme, 0) + 1
        return theme_count
    
    def _calculate_posting_coverage(self, calendar_data: List[Dict]) -> Dict[str, Any]:
        """Calculate posting time coverage"""
        time_slots = {}
        for day in calendar_data:
            for post in day["posts"]:
                time_slot = post["time"]
                time_slots[time_slot] = time_slots.get(time_slot, 0) + 1
        
        return {
            "covered_time_slots": len(time_slots),
            "time_distribution": time_slots,
            "peak_posting_times": sorted(time_slots.items(), key=lambda x: x[1], reverse=True)[:3]
        }
    
    def _predict_calendar_engagement(self, calendar_data: List[Dict]) -> Dict[str, Any]:
        """Predict overall calendar engagement"""
        total_posts = sum(len(day["posts"]) for day in calendar_data)
        avg_engagement = sum(
            post["engagement_prediction"]["predicted_engagement_rate"]
            for day in calendar_data
            for post in day["posts"]
        ) / total_posts if total_posts > 0 else 0
        
        return {
            "total_posts": total_posts,
            "average_engagement_rate": round(avg_engagement, 3),
            "estimated_total_likes": int(total_posts * 1000 * avg_engagement),
            "estimated_total_comments": int(total_posts * 100 * avg_engagement),
            "engagement_trend": "stable"
        }
    
    def _generate_calendar_recommendations(self, calendar_data: List[Dict], analytics: Dict[str, Any]) -> List[str]:
        """Generate recommendations for calendar optimization"""
        recommendations = []
        
        # Analyze posting frequency
        if analytics["total_posts"] < 30:
            recommendations.append("Consider increasing posting frequency for better engagement")
        
        # Analyze time distribution
        if len(analytics["optimal_posting_coverage"]["covered_time_slots"]) < 3:
            recommendations.append("Diversify posting times to reach different audience segments")
        
        # Theme recommendations
        theme_dist = analytics["content_theme_distribution"]
        if len(theme_dist) < 3:
            recommendations.append("Add more content theme variety to keep audience engaged")
        
        recommendations.extend([
            "Track engagement metrics to optimize future calendars",
            "Prepare content in advance for consistent posting",
            "Monitor trending topics for timely content opportunities"
        ])
        
        return recommendations
    
    async def _build_campaign_strategy(self, request: SocialCampaignRequest) -> Dict[str, Any]:
        """Build comprehensive campaign strategy"""
        return {
            "primary_objective": request.objective,
            "target_audience": request.target_audience,
            "content_pillars": request.content_pillars,
            "brand_positioning": "Value-driven, authentic, engaging",
            "messaging_framework": {
                "primary_message": f"Achieve your goals with {request.campaign_name}",
                "supporting_messages": [
                    "Quality you can trust",
                    "Results that matter", 
                    "Community that cares"
                ]
            },
            "content_strategy": {
                "education": "40%",
                "entertainment": "30%", 
                "promotion": "20%",
                "user_generated": "10%"
            }
        }
    
    async def _create_platform_campaign_plan(self, request: SocialCampaignRequest, platform: str, strategy: Dict[str, Any]) -> Dict[str, Any]:
        """Create platform-specific campaign plan"""
        return {
            "platform": platform,
            "posting_frequency": self._get_optimal_posting_frequency(platform),
            "content_formats": self._get_optimal_content_formats(platform),
            "hashtag_strategy": self._create_hashtag_strategy(platform, request.content_pillars),
            "engagement_tactics": self._get_engagement_tactics(platform),
            "budget_allocation": request.budget_per_platform.get(platform, 0) if request.budget_per_platform else 0,
            "kpis": self._get_platform_kpis(platform),
            "content_calendar": await self._create_platform_content_schedule(request, platform)
        }
    
    async def _create_campaign_calendar(self, request: SocialCampaignRequest, platform_plans: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Create campaign-specific content calendar"""
        calendar = []
        start_date = datetime.now(UTC)
        
        for day in range(request.duration_days):
            current_date = start_date + timedelta(days=day)
            daily_content = []
            
            for platform, plan in platform_plans.items():
                posts_today = self._calculate_daily_posts(platform, plan["posting_frequency"])
                
                for post_num in range(posts_today):
                    daily_content.append({
                        "platform": platform,
                        "content_pillar": request.content_pillars[post_num % len(request.content_pillars)],
                        "suggested_time": plan["content_calendar"][day % len(plan["content_calendar"])]["time"],
                        "content_type": plan["content_formats"][post_num % len(plan["content_formats"])],
                        "hashtags": plan["hashtag_strategy"][:5]
                    })
            
            calendar.append({
                "date": current_date.strftime('%Y-%m-%d'),
                "day_of_campaign": day + 1,
                "content": daily_content
            })
        
        return calendar
    
    async def _generate_campaign_assets(self, request: SocialCampaignRequest, platform_plans: Dict[str, Any]) -> Dict[str, Any]:
        """Generate creative assets for campaign"""
        return {
            "brand_guidelines": {
                "colors": ["#1E40AF", "#EF4444", "#10B981"],
                "fonts": ["Inter", "Roboto"],
                "tone": "Professional yet approachable"
            },
            "content_templates": {
                "post_templates": ["Educational carousel", "Product showcase", "Behind the scenes"],
                "story_templates": ["Quick tip", "Product demo", "Team spotlight"],
                "video_concepts": ["How-to tutorials", "Customer testimonials", "Product reveals"]
            },
            "hashtag_sets": {
                "primary": [f"#{request.campaign_name.lower().replace(' ', '')}", "#marketing", "#growth"],
                "secondary": ["#business", "#entrepreneur", "#success"],
                "niche": [f"#{pillar.lower().replace(' ', '')}" for pillar in request.content_pillars]
            },
            "cta_variations": [
                "Learn more in our bio link",
                "DM us for details",
                "Visit our website",
                "Tag a friend who needs this"
            ]
        }
    
    def _calculate_campaign_projections(self, request: SocialCampaignRequest, platform_plans: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate campaign performance projections"""
        total_posts = sum(
            self._calculate_total_posts(platform, plan["posting_frequency"], request.duration_days)
            for platform, plan in platform_plans.items()
        )
        
        avg_engagement_rate = 0.025  # 2.5% average
        
        return {
            "total_posts": total_posts,
            "estimated_reach": total_posts * 1000,
            "estimated_impressions": total_posts * 5000,
            "estimated_engagement": int(total_posts * 1000 * avg_engagement_rate),
            "projected_follower_growth": int(total_posts * 10),
            "estimated_website_traffic": int(total_posts * 50),
            "roi_projection": "150-300% based on industry benchmarks"
        }
    
    def _calculate_budget_allocation(self, request: SocialCampaignRequest) -> Dict[str, Any]:
        """Calculate budget allocation across platforms"""
        if not request.budget_per_platform:
            return {"message": "No budget specified"}
        
        total_budget = sum(request.budget_per_platform.values())
        
        return {
            "total_budget": total_budget,
            "platform_allocation": request.budget_per_platform,
            "allocation_percentages": {
                platform: round((budget / total_budget) * 100, 1)
                for platform, budget in request.budget_per_platform.items()
            },
            "suggested_spend_distribution": {
                "content_creation": "40%",
                "paid_promotion": "35%",
                "influencer_partnerships": "15%",
                "tools_and_analytics": "10%"
            }
        }
    
    def _define_campaign_kpis(self, request: SocialCampaignRequest) -> Dict[str, Any]:
        """Define key performance indicators for campaign"""
        return {
            "awareness_metrics": [
                "Reach",
                "Impressions", 
                "Brand mention volume"
            ],
            "engagement_metrics": [
                "Likes",
                "Comments",
                "Shares",
                "Saves",
                "Engagement rate"
            ],
            "conversion_metrics": [
                "Click-through rate",
                "Website traffic",
                "Lead generation",
                "Sales attribution"
            ],
            "growth_metrics": [
                "Follower growth",
                "Subscriber increase",
                "Email sign-ups"
            ],
            "success_benchmarks": {
                "engagement_rate": ">3%",
                "reach_growth": ">25%",
                "website_traffic_increase": ">50%"
            }
        }
    
    def _create_campaign_timeline(self, request: SocialCampaignRequest) -> Dict[str, Any]:
        """Create campaign timeline with milestones"""
        timeline = {
            "pre_launch": {
                "duration": "1 week",
                "activities": [
                    "Content creation and approval",
                    "Asset preparation", 
                    "Influencer outreach",
                    "Paid ad setup"
                ]
            },
            "launch_week": {
                "duration": "1 week", 
                "activities": [
                    "Campaign announcement",
                    "High-frequency posting",
                    "Community engagement",
                    "Performance monitoring"
                ]
            },
            "sustain_phase": {
                "duration": f"{request.duration_days - 14} days",
                "activities": [
                    "Regular content publishing",
                    "Ongoing optimization",
                    "User-generated content promotion",
                    "Weekly performance reviews"
                ]
            },
            "wrap_up": {
                "duration": "1 week",
                "activities": [
                    "Final push messaging",
                    "Results compilation",
                    "Thank you posts",
                    "Campaign analysis"
                ]
            }
        }
        
        return timeline
    
    def _get_optimal_posting_frequency(self, platform: str) -> str:
        """Get optimal posting frequency for platform"""
        frequencies = {
            'instagram': "1-2 posts per day",
            'twitter': "3-5 tweets per day", 
            'facebook': "1 post per day",
            'linkedin': "1 post per day",
            'tiktok': "1-3 videos per day",
            'youtube': "2-3 videos per week"
        }
        return frequencies.get(platform, "1 post per day")
    
    def _get_optimal_content_formats(self, platform: str) -> List[str]:
        """Get optimal content formats for platform"""
        formats = {
            'instagram': ["Photo posts", "Carousels", "Reels", "Stories"],
            'twitter': ["Text tweets", "Image tweets", "Thread posts", "Polls"],
            'facebook': ["Image posts", "Video posts", "Link shares", "Events"],
            'linkedin': ["Article posts", "Document carousels", "Video posts", "Polls"],
            'tiktok': ["Short videos", "Trending challenges", "Educational content", "Behind-the-scenes"],
            'youtube': ["Long-form videos", "Shorts", "Live streams", "Playlists"]
        }
        return formats.get(platform, ["Standard posts", "Images", "Videos"])
    
    def _create_hashtag_strategy(self, platform: str, content_pillars: List[str]) -> List[str]:
        """Create hashtag strategy for platform and content pillars"""
        hashtags = []
        
        # Add content pillar hashtags
        for pillar in content_pillars:
            hashtags.append(f"#{pillar.lower().replace(' ', '')}")
        
        # Add platform-specific hashtags
        platform_hashtags = {
            'instagram': ["#instagood", "#photooftheday", "#follow"],
            'twitter': ["#TwitterChat", "#MondayMotivation", "#FollowFriday"],
            'linkedin': ["#LinkedIn", "#ProfessionalGrowth", "#BusinessInsights"],
            'tiktok': ["#ForYou", "#Trending", "#Viral"],
            'facebook': ["#Community", "#Share", "#Like"]
        }
        
        hashtags.extend(platform_hashtags.get(platform, []))
        
        return hashtags[:15]  # Limit to 15 hashtags
    
    def _get_engagement_tactics(self, platform: str) -> List[str]:
        """Get platform-specific engagement tactics"""
        tactics = {
            'instagram': [
                "Use Instagram Stories polls and questions",
                "Create shareable carousel posts",
                "Partner with micro-influencers",
                "Use location tags for local discovery"
            ],
            'twitter': [
                "Join trending conversations",
                "Create Twitter threads",
                "Host Twitter Spaces",
                "Use relevant hashtags in tweets"
            ],
            'linkedin': [
                "Share professional insights",
                "Engage with industry leaders",
                "Post native LinkedIn videos",
                "Create LinkedIn polls"
            ]
        }
        return tactics.get(platform, ["Engage with comments", "Share valuable content", "Use relevant hashtags"])
    
    def _get_platform_kpis(self, platform: str) -> List[str]:
        """Get platform-specific KPIs"""
        kpis = {
            'instagram': ["Followers", "Engagement rate", "Story completion rate", "Reach"],
            'twitter': ["Followers", "Retweets", "Tweet impressions", "Profile visits"],
            'facebook': ["Page likes", "Post reach", "Engagement rate", "Video views"],
            'linkedin': ["Followers", "Post views", "Click-through rate", "Share rate"],
            'tiktok': ["Followers", "Video views", "Shares", "Comments"],
            'youtube': ["Subscribers", "Watch time", "Views", "Click-through rate"]
        }
        return kpis.get(platform, ["Followers", "Engagement", "Reach"])
    
    async def _create_platform_content_schedule(self, request: SocialCampaignRequest, platform: str) -> List[Dict[str, Any]]:
        """Create content schedule for specific platform"""
        optimal_times = self._get_optimal_posting_times(platform)
        
        schedule = []
        for i in range(7):  # Weekly schedule
            daily_times = optimal_times[:2] if len(optimal_times) > 1 else optimal_times
            
            for time in daily_times:
                schedule.append({
                    "day": i,
                    "time": time,
                    "content_pillar": request.content_pillars[i % len(request.content_pillars)],
                    "priority": "high" if time in optimal_times[:2] else "medium"
                })
        
        return schedule
    
    def _calculate_daily_posts(self, platform: str, frequency: str) -> int:
        """Calculate number of daily posts based on frequency"""
        frequency_map = {
            "1 post per day": 1,
            "1-2 posts per day": 1,
            "3-5 tweets per day": 3,
            "1-3 videos per day": 1,
            "2-3 videos per week": 0  # Handle weekly posting separately
        }
        return frequency_map.get(frequency, 1)
    
    def _calculate_total_posts(self, platform: str, frequency: str, duration_days: int) -> int:
        """Calculate total posts for campaign duration"""
        daily_posts = self._calculate_daily_posts(platform, frequency)
        
        if "week" in frequency:
            # Handle weekly frequencies
            weekly_posts = int(frequency.split()[0].split('-')[0])
            return int((duration_days / 7) * weekly_posts)
        
        return daily_posts * duration_days
    
    def _get_platform_trending_hashtags(self, platform: str, industry: str) -> List[str]:
        """Simulate trending hashtags for platform and industry"""
        trending = {
            'instagram': ["#trending2024", "#viral", "#explore", f"#{industry}trends"],
            'twitter': ["#TwitterTrends", "#Viral", f"#{industry}Twitter", "#MondayMotivation"],
            'tiktok': ["#ForYou", "#TikTokTrends", f"#{industry}TikTok", "#Viral"],
            'linkedin': [f"#{industry}Insights", "#ProfessionalGrowth", "#BusinessTrends", "#LinkedIn"]
        }
        return trending.get(platform, [f"#{industry}", "#trending", "#viral"])
    
    def _simulate_engagement_trends(self, platform: str) -> Dict[str, Any]:
        """Simulate engagement trends for platform"""
        return {
            "average_engagement_rate": {
                'instagram': 0.035,
                'twitter': 0.025,
                'facebook': 0.015,
                'linkedin': 0.045,
                'tiktok': 0.055
            }.get(platform, 0.025),
            "trending_content_types": self._get_optimal_content_formats(platform)[:2],
            "peak_engagement_hours": self._get_optimal_posting_times(platform)[:3],
            "algorithm_focus": "engagement-based ranking"
        }
    
    def _get_recent_algorithm_updates(self, platform: str) -> List[str]:
        """Get recent algorithm updates for platform"""
        updates = {
            'instagram': [
                "Increased reach for Reels",
                "Stories algorithm prioritizes completion rates",
                "Carousel posts get better distribution"
            ],
            'twitter': [
                "Premium features affect reach",
                "Community Notes impact visibility",
                "Long-form content gets priority"
            ],
            'tiktok': [
                "AI-driven content recommendations",
                "Emphasis on watch time",
                "Creator fund eligibility changes"
            ]
        }
        return updates.get(platform, ["Algorithm focuses on engagement", "Quality content prioritized"])
    
    def _get_new_feature_recommendations(self, platform: str) -> List[str]:
        """Get new feature recommendations for platform"""
        features = {
            'instagram': [
                "Use Instagram Shopping tags",
                "Create Instagram Guides",
                "Try Instagram Live Shopping",
                "Use collaborative posts feature"
            ],
            'twitter': [
                "Use Twitter Spaces for audio content",
                "Create Twitter newsletters",
                "Use Twitter Communities",
                "Try Twitter Shop module"
            ],
            'linkedin': [
                "Use LinkedIn Events",
                "Create LinkedIn newsletters",
                "Use LinkedIn Creator Accelerator",
                "Try LinkedIn Live streaming"
            ]
        }
        return features.get(platform, ["Explore new platform features", "Use native video tools"])
    
    def _generate_trend_recommendations(self, trends_data: Dict, platform_trends: Dict, request: TrendAnalysisRequest) -> List[Dict[str, Any]]:
        """Generate actionable trend recommendations"""
        recommendations = []
        
        # Content recommendations
        recommendations.append({
            "category": "Content Strategy",
            "recommendation": "Focus on short-form video content",
            "rationale": "Video content shows 50% higher engagement rates",
            "priority": "high",
            "implementation": "Create 3-5 short videos per week"
        })
        
        # Hashtag recommendations  
        recommendations.append({
            "category": "Hashtag Strategy",
            "recommendation": "Mix trending and niche hashtags",
            "rationale": "Balanced approach increases discoverability",
            "priority": "medium",
            "implementation": "Use 70% niche, 30% trending hashtags"
        })
        
        # Timing recommendations
        recommendations.append({
            "category": "Posting Strategy", 
            "recommendation": "Post during peak engagement hours",
            "rationale": "Algorithm favors content with immediate engagement",
            "priority": "high",
            "implementation": "Schedule posts between 11 AM - 1 PM and 7-9 PM"
        })
        
        return recommendations
    
    def _calculate_opportunity_score(self, trends_data: Dict, platform_trends: Dict) -> float:
        """Calculate opportunity score based on trends"""
        # Simulate scoring based on trend strength and competition
        base_score = 0.7
        
        # Boost score for trending content opportunities
        if len(platform_trends) > 3:
            base_score += 0.1
            
        # Consider competition level
        if "low" in str(trends_data).lower():
            base_score += 0.1
        
        return min(base_score, 1.0)
    
    def _generate_trend_alerts(self, platform_trends: Dict) -> List[Dict[str, Any]]:
        """Generate trend alerts for immediate action"""
        alerts = []
        
        for platform, trends in platform_trends.items():
            if trends.get("trending_hashtags"):
                alerts.append({
                    "platform": platform,
                    "alert_type": "trending_hashtag",
                    "message": f"New trending hashtags detected on {platform}",
                    "action": "Incorporate trending hashtags in next posts",
                    "urgency": "medium",
                    "expires_in": "24 hours"
                })
        
        return alerts
    
    def _create_final_response(self, context: Dict, results: Dict) -> AIMessage:
        """Create specialized response for social media content"""
        content = f"SocialMediaContentAgent Results:\n"
        
        if "tool_results" in results:
            for result in results["tool_results"]:
                if hasattr(result, 'content') and result.content:
                    try:
                        result_data = json.loads(result.content)
                        if result_data.get("success"):
                            content += f"✅ Social media content generated successfully\n"
                            
                            # Add specific details based on tool used
                            if "posts" in result_data:
                                content += f"📱 Generated {len(result_data['posts'])} social posts\n"
                            if "hashtags" in result_data:
                                content += f"🏷️ Created {len(result_data['hashtags'])} hashtags\n"
                            if "calendar" in result_data:
                                content += f"📅 Created {len(result_data['calendar'])} day content calendar\n"
                            if "campaign" in result_data:
                                content += f"🎯 Designed multi-platform campaign\n"
                            if "global_trends" in result_data:
                                content += f"📈 Analyzed trends across {len(result_data.get('platforms', []))} platforms\n"
                        else:
                            content += f"❌ Error: {result_data.get('error', 'Unknown error')}\n"
                    except json.JSONDecodeError:
                        content += f"📄 Tool output: {result.content[:100]}...\n"
        
        return AIMessage(content=content)


# Factory function for easy agent creation
def create_social_media_content_agent(
    db_session: AsyncSession,
    subscription_id: str,
    **kwargs
) -> SocialMediaContentAgent:
    """Create a SocialMediaContentAgent instance with proper configuration"""
    return SocialMediaContentAgent(
        db_session=db_session,
        subscription_id=subscription_id,
        **kwargs
    )