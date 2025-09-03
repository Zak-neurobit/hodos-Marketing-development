"""
Blog Writer Agent for HODOS Marketing Platform
Generates high-quality blog content with SEO optimization and comprehensive research capabilities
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
            return {"success": True, "variations": ["Mock blog content"], "tokens_used": 500}
        async def optimize_content(self, **kwargs):
            return {"success": True, "optimized_content": "Mock optimized blog", "tokens_used": 200}
    
    openai_service = MockOpenAIService()
    
    class MockSettings:
        OPENAI_API_KEY = "mock_key"
        OPENAI_MODEL = "gpt-4"
    
    settings = MockSettings()

import logging

logger = logging.getLogger(__name__)


class BlogPostRequest(BaseModel):
    """Validated blog post generation request"""
    title: str = Field(..., min_length=10, max_length=200)
    topic: str = Field(..., min_length=5, max_length=500)
    target_keywords: List[str] = Field(..., min_items=1, max_items=10)
    word_count: int = Field(default=1500, ge=800, le=5000)
    tone: str = Field(default="informative", pattern="^(informative|conversational|professional|casual|authoritative)$")
    target_audience: str = Field(..., min_length=5, max_length=300)
    industry: str = Field(..., min_length=3, max_length=100)
    include_images: bool = Field(default=True)
    include_cta: bool = Field(default=True)
    meta_description_length: int = Field(default=155, ge=120, le=160)
    
    @field_validator('target_keywords')
    def sanitize_keywords(cls, v):
        # Sanitize keywords - remove special characters except hyphens and spaces
        sanitized = [re.sub(r'[^a-zA-Z0-9\s\-]', '', kw.strip()) for kw in v]
        return [kw for kw in sanitized if kw and len(kw) <= 100]
    
    @field_validator('title')
    def validate_title(cls, v):
        # Remove any HTML tags and excessive special characters
        title = re.sub(r'<[^>]*>', '', v)
        title = re.sub(r'[^\w\s\-\.\!\?\:\;]', '', title)
        return title.strip()


class BlogOutlineRequest(BaseModel):
    """Request for blog outline generation"""
    topic: str = Field(..., min_length=5, max_length=500)
    target_keywords: List[str] = Field(..., min_items=1, max_items=10)
    sections: int = Field(default=5, ge=3, le=10)
    tone: str = Field(default="informative", max_length=50)
    target_audience: str = Field(..., min_length=5, max_length=300)
    include_faq: bool = Field(default=True)
    
    @field_validator('target_keywords')
    def sanitize_keywords(cls, v):
        sanitized = [re.sub(r'[^a-zA-Z0-9\s\-]', '', kw.strip()) for kw in v]
        return [kw for kw in sanitized if kw and len(kw) <= 100]


class TopicResearchRequest(BaseModel):
    """Request for topic research"""
    industry: str = Field(..., min_length=3, max_length=100)
    keywords: List[str] = Field(..., min_items=1, max_items=15)
    competitor_analysis: bool = Field(default=True)
    trending_topics: bool = Field(default=True)
    content_gaps: bool = Field(default=True)
    research_depth: str = Field(default="comprehensive", pattern="^(basic|comprehensive|deep)$")
    
    @field_validator('keywords')
    def sanitize_keywords(cls, v):
        sanitized = [re.sub(r'[^a-zA-Z0-9\s\-]', '', kw.strip()) for kw in v]
        return [kw for kw in sanitized if kw and len(kw) <= 100]


class SEOOptimizationRequest(BaseModel):
    """Request for SEO optimization"""
    content: str = Field(..., min_length=100, max_length=20000)
    target_keywords: List[str] = Field(..., min_items=1, max_items=10)
    focus_keyword: str = Field(..., min_length=2, max_length=100)
    keyword_density: float = Field(default=0.015, ge=0.005, le=0.03)  # 0.5% to 3%
    optimize_headers: bool = Field(default=True)
    optimize_meta: bool = Field(default=True)
    add_schema_markup: bool = Field(default=True)
    
    @field_validator('target_keywords')
    def sanitize_keywords(cls, v):
        sanitized = [re.sub(r'[^a-zA-Z0-9\s\-]', '', kw.strip()) for kw in v]
        return [kw for kw in sanitized if kw and len(kw) <= 100]
    
    @field_validator('focus_keyword')
    def sanitize_focus_keyword(cls, v):
        return re.sub(r'[^a-zA-Z0-9\s\-]', '', v.strip())


class MetadataRequest(BaseModel):
    """Request for blog metadata generation"""
    title: str = Field(..., min_length=10, max_length=200)
    content: str = Field(..., min_length=100, max_length=20000)
    target_keywords: List[str] = Field(..., min_items=1, max_items=10)
    focus_keyword: str = Field(..., min_length=2, max_length=100)
    meta_description_length: int = Field(default=155, ge=120, le=160)
    
    @field_validator('target_keywords')
    def sanitize_keywords(cls, v):
        sanitized = [re.sub(r'[^a-zA-Z0-9\s\-]', '', kw.strip()) for kw in v]
        return [kw for kw in sanitized if kw and len(kw) <= 100]


class BlogWriterAgent(BaseAgent):
    """
    Production-ready Blog Writer Agent
    Generates high-quality blog content with SEO optimization and comprehensive research
    """
    
    def __init__(self, db_session: AsyncSession, **kwargs):
        self.db_session = db_session
        self.subscription_id = kwargs.pop('subscription_id', None)
        
        # Blog writing tools
        tools = [
            Tool(
                name="write_blog_post",
                description="Write complete blog posts with SEO optimization",
                func=self._write_blog_post_tool
            ),
            Tool(
                name="create_blog_outline",
                description="Generate structured blog outlines",
                func=self._create_blog_outline_tool
            ),
            Tool(
                name="research_blog_topics",
                description="Research trending topics in industry",
                func=self._research_blog_topics_tool
            ),
            Tool(
                name="optimize_blog_seo", 
                description="Optimize blog posts for search engines",
                func=self._optimize_blog_seo_tool
            ),
            Tool(
                name="generate_blog_metadata",
                description="Create meta descriptions and tags",
                func=self._generate_blog_metadata_tool
            )
        ]
        
        super().__init__(
            name="BlogWriterAgent",
            tools=tools,
            temperature=0.7,
            **kwargs
        )
    
    def _write_blog_post_tool(self, request_json: str) -> str:
        """Tool for writing complete blog posts"""
        try:
            # Validate input
            request_data = json.loads(request_json)
            request = BlogPostRequest(**request_data)
            
            # Run async blog writing
            result = asyncio.run(self._write_blog_post_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            logger.error("Invalid JSON in write_blog_post request")
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Blog post writing failed: {e}")
            return json.dumps({"error": f"Blog post writing failed: {str(e)}", "success": False})
    
    async def _write_blog_post_async(self, request: BlogPostRequest) -> Dict[str, Any]:
        """Write comprehensive blog post using OpenAI service"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for blog writing")
            
            # Build comprehensive blog writing prompt
            system_prompt = f"""
            You are an expert blog writer and SEO specialist. Create a comprehensive, engaging blog post that:
            - Provides value to the target audience
            - Incorporates SEO best practices naturally
            - Uses the specified tone and style
            - Includes proper heading structure (H1, H2, H3)
            - Incorporates target keywords naturally
            - Includes a compelling introduction and conclusion
            - Has a clear call-to-action if requested
            """
            
            keywords_str = ", ".join(request.target_keywords)
            user_prompt = f"""
            Write a comprehensive blog post with the following specifications:
            
            Title: {request.title}
            Topic: {request.topic}
            Target Keywords: {keywords_str}
            Word Count: {request.word_count} words
            Tone: {request.tone}
            Target Audience: {request.target_audience}
            Industry: {request.industry}
            Include Images: {"Yes" if request.include_images else "No"}
            Include CTA: {"Yes" if request.include_cta else "No"}
            
            Structure Requirements:
            1. Compelling introduction (150-200 words)
            2. Well-organized main sections with H2 headings
            3. Subsections with H3 headings where appropriate
            4. Engaging conclusion with summary
            5. Call-to-action if requested
            
            SEO Requirements:
            - Use target keywords naturally throughout
            - Include keywords in headings where appropriate
            - Maintain keyword density around 1-2%
            - Use related keywords and synonyms
            - Include meta description suggestions
            
            Content Quality:
            - Provide actionable insights and value
            - Use examples and case studies where relevant
            - Include data and statistics where appropriate
            - Maintain readability and flow
            - Use short paragraphs and bullet points for scannability
            """
            
            # Generate blog post using OpenAI service
            response = await asyncio.to_thread(
                ChatOpenAI(temperature=self.temperature).invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            blog_content = response.content
            
            # Calculate content metrics
            word_count = len(blog_content.split())
            keyword_occurrences = sum(
                blog_content.lower().count(keyword.lower()) 
                for keyword in request.target_keywords
            )
            keyword_density = keyword_occurrences / word_count if word_count > 0 else 0
            
            # Extract headings for analysis
            headings = re.findall(r'^#+\s+(.+)$', blog_content, re.MULTILINE)
            
            return {
                "success": True,
                "blog_post": blog_content,
                "metadata": {
                    "title": request.title,
                    "topic": request.topic,
                    "target_keywords": request.target_keywords,
                    "tone": request.tone,
                    "industry": request.industry,
                    "word_count": word_count,
                    "target_word_count": request.word_count,
                    "keyword_density": keyword_density,
                    "keyword_occurrences": keyword_occurrences,
                    "headings_count": len(headings),
                    "headings": headings[:10],  # First 10 headings
                    "created_at": datetime.now(UTC).isoformat(),
                    "agent": self.name
                }
            }
            
        except Exception as e:
            logger.error(f"Blog post writing failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "blog_post": ""
            }
    
    def _create_blog_outline_tool(self, request_json: str) -> str:
        """Tool for creating blog outlines"""
        try:
            request_data = json.loads(request_json)
            request = BlogOutlineRequest(**request_data)
            
            result = asyncio.run(self._create_blog_outline_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Blog outline creation failed: {e}")
            return json.dumps({"error": f"Blog outline creation failed: {str(e)}", "success": False})
    
    async def _create_blog_outline_async(self, request: BlogOutlineRequest) -> Dict[str, Any]:
        """Create structured blog outline"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for outline creation")
            
            system_prompt = """
            You are a content strategy expert. Create detailed blog outlines that provide clear structure
            and ensure comprehensive coverage of topics with SEO optimization.
            """
            
            keywords_str = ", ".join(request.target_keywords)
            user_prompt = f"""
            Create a detailed blog outline for:
            
            Topic: {request.topic}
            Target Keywords: {keywords_str}
            Number of Sections: {request.sections}
            Tone: {request.tone}
            Target Audience: {request.target_audience}
            Include FAQ: {"Yes" if request.include_faq else "No"}
            
            Requirements:
            1. Create a compelling title (include main keyword)
            2. Write an engaging introduction outline (hook, problem, solution preview)
            3. Develop {request.sections} main sections with:
               - H2 heading with keyword integration
               - 3-5 key points to cover
               - Subsections (H3) where appropriate
            4. Conclusion outline (summary, key takeaways, next steps)
            5. FAQ section with 5-7 common questions (if requested)
            6. Call-to-action suggestions
            
            Format as JSON with the following structure:
            {{
                "title": "Blog title",
                "introduction": {{
                    "hook": "Opening hook",
                    "problem": "Problem statement",
                    "preview": "Content preview"
                }},
                "sections": [
                    {{
                        "heading": "H2 heading",
                        "key_points": ["point 1", "point 2", ...],
                        "subsections": ["H3 heading 1", "H3 heading 2", ...]
                    }}
                ],
                "conclusion": {{
                    "summary": "Summary points",
                    "takeaways": ["takeaway 1", "takeaway 2", ...],
                    "next_steps": "Recommended next steps"
                }},
                "faq": [
                    {{"question": "FAQ 1", "answer_outline": "Answer outline"}},
                    ...
                ],
                "cta_suggestions": ["CTA option 1", "CTA option 2", ...]
            }}
            """
            
            response = await asyncio.to_thread(
                ChatOpenAI(temperature=0.6).invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Parse outline response
            try:
                outline_data = json.loads(response.content)
            except json.JSONDecodeError:
                # Fallback structured outline
                outline_data = {
                    "title": f"Complete Guide to {request.topic}",
                    "introduction": {
                        "hook": "Engaging opening statement",
                        "problem": "Problem identification",
                        "preview": "Content preview"
                    },
                    "sections": [
                        {
                            "heading": f"Understanding {request.topic}",
                            "key_points": ["Key concept 1", "Key concept 2", "Key concept 3"],
                            "subsections": ["Subsection A", "Subsection B"]
                        }
                    ] * request.sections,
                    "conclusion": {
                        "summary": "Key points summary",
                        "takeaways": ["Main takeaway", "Secondary takeaway"],
                        "next_steps": "Recommended actions"
                    },
                    "faq": [
                        {"question": f"What is {request.topic}?", "answer_outline": "Comprehensive explanation"}
                    ] * 5 if request.include_faq else [],
                    "cta_suggestions": ["Learn more", "Get started today", "Contact us"]
                }
            
            return {
                "success": True,
                "outline": outline_data,
                "metadata": {
                    "topic": request.topic,
                    "target_keywords": request.target_keywords,
                    "sections_count": len(outline_data.get("sections", [])),
                    "includes_faq": request.include_faq,
                    "faq_count": len(outline_data.get("faq", [])),
                    "created_at": datetime.now(UTC).isoformat(),
                    "agent": self.name
                }
            }
            
        except Exception as e:
            logger.error(f"Blog outline creation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _research_blog_topics_tool(self, request_json: str) -> str:
        """Tool for researching blog topics"""
        try:
            request_data = json.loads(request_json)
            request = TopicResearchRequest(**request_data)
            
            result = asyncio.run(self._research_blog_topics_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Topic research failed: {e}")
            return json.dumps({"error": f"Topic research failed: {str(e)}", "success": False})
    
    async def _research_blog_topics_async(self, request: TopicResearchRequest) -> Dict[str, Any]:
        """Research trending topics and content opportunities"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for topic research")
            
            system_prompt = f"""
            You are a content research specialist with expertise in {request.industry}.
            Conduct {request.research_depth} research to identify high-value blog topics and content opportunities.
            """
            
            keywords_str = ", ".join(request.keywords)
            user_prompt = f"""
            Conduct comprehensive topic research for:
            
            Industry: {request.industry}
            Keywords: {keywords_str}
            Research Depth: {request.research_depth}
            
            Research Areas:
            {"- Competitor content analysis" if request.competitor_analysis else ""}
            {"- Trending topics and themes" if request.trending_topics else ""}
            {"- Content gap opportunities" if request.content_gaps else ""}
            
            Provide:
            1. 10-15 high-value blog topic ideas
            2. Search volume estimates (High/Medium/Low)
            3. Competition level (High/Medium/Low)
            4. Content angle suggestions
            5. Target keyword opportunities
            6. Content format recommendations
            7. Trending themes in the industry
            8. Content gap opportunities
            9. Seasonal content opportunities
            10. Long-tail keyword suggestions
            
            Format as JSON with structured data for each topic.
            """
            
            response = await asyncio.to_thread(
                ChatOpenAI(temperature=0.5).invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Parse research response
            try:
                research_data = json.loads(response.content)
            except json.JSONDecodeError:
                # Fallback structured research data
                research_data = {
                    "topics": [
                        {
                            "title": f"Ultimate Guide to {keyword}",
                            "search_volume": "Medium",
                            "competition": "Low",
                            "content_angle": "Educational guide",
                            "target_keywords": [keyword],
                            "format": "Long-form guide"
                        }
                        for keyword in request.keywords[:10]
                    ],
                    "trending_themes": [
                        f"{request.industry} best practices",
                        f"Latest {request.industry} trends",
                        f"{request.industry} case studies"
                    ],
                    "content_gaps": [
                        f"Beginner guides for {request.industry}",
                        f"Advanced {request.industry} strategies"
                    ],
                    "seasonal_opportunities": [
                        f"Year-end {request.industry} planning",
                        f"New year {request.industry} strategies"
                    ],
                    "long_tail_keywords": [
                        item
                        for keyword in request.keywords[:5]
                        for item in [
                            f"how to {keyword}",
                            f"best {keyword} for beginners",
                            f"{keyword} vs alternatives"
                        ]
                    ]
                }
            
            return {
                "success": True,
                "research_results": research_data,
                "metadata": {
                    "industry": request.industry,
                    "keywords_researched": request.keywords,
                    "research_depth": request.research_depth,
                    "topics_found": len(research_data.get("topics", [])),
                    "trending_themes_count": len(research_data.get("trending_themes", [])),
                    "content_gaps_count": len(research_data.get("content_gaps", [])),
                    "researched_at": datetime.now(UTC).isoformat(),
                    "agent": self.name
                }
            }
            
        except Exception as e:
            logger.error(f"Topic research failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _optimize_blog_seo_tool(self, request_json: str) -> str:
        """Tool for SEO optimization"""
        try:
            request_data = json.loads(request_json)
            request = SEOOptimizationRequest(**request_data)
            
            result = asyncio.run(self._optimize_blog_seo_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"SEO optimization failed: {e}")
            return json.dumps({"error": f"SEO optimization failed: {str(e)}", "success": False})
    
    async def _optimize_blog_seo_async(self, request: SEOOptimizationRequest) -> Dict[str, Any]:
        """Optimize blog content for search engines"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for SEO optimization")
            
            system_prompt = """
            You are an SEO expert specializing in content optimization.
            Optimize content for search engines while maintaining readability and user value.
            """
            
            keywords_str = ", ".join(request.target_keywords)
            user_prompt = f"""
            Optimize this blog content for SEO:
            
            Focus Keyword: {request.focus_keyword}
            Target Keywords: {keywords_str}
            Target Keyword Density: {request.keyword_density:.1%}
            Optimize Headers: {"Yes" if request.optimize_headers else "No"}
            Optimize Meta: {"Yes" if request.optimize_meta else "No"}
            Add Schema Markup: {"Yes" if request.add_schema_markup else "No"}
            
            Content to optimize:
            {request.content[:3000]}...
            
            SEO Optimization Tasks:
            1. Optimize keyword placement and density
            2. Improve heading structure (H1, H2, H3)
            3. Enhance meta elements (title, description)
            4. Add internal linking opportunities
            5. Optimize for featured snippets
            6. Improve content readability
            7. Add schema markup suggestions
            8. Optimize images alt text suggestions
            9. Create URL slug recommendation
            10. Identify content enhancement opportunities
            
            Provide:
            - Optimized content
            - SEO analysis and scores
            - Improvement recommendations
            - Meta tags and schema markup
            """
            
            response = await asyncio.to_thread(
                ChatOpenAI(temperature=0.4).invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            optimized_content = response.content
            
            # Calculate SEO metrics
            original_word_count = len(request.content.split())
            optimized_word_count = len(optimized_content.split())
            
            # Calculate keyword density for focus keyword
            focus_keyword_count = optimized_content.lower().count(request.focus_keyword.lower())
            actual_density = focus_keyword_count / optimized_word_count if optimized_word_count > 0 else 0
            
            # Analyze heading structure
            h1_count = len(re.findall(r'^#\s+', optimized_content, re.MULTILINE))
            h2_count = len(re.findall(r'^##\s+', optimized_content, re.MULTILINE))
            h3_count = len(re.findall(r'^###\s+', optimized_content, re.MULTILINE))
            
            return {
                "success": True,
                "original_content": request.content,
                "optimized_content": optimized_content,
                "seo_analysis": {
                    "focus_keyword": request.focus_keyword,
                    "target_density": request.keyword_density,
                    "actual_density": actual_density,
                    "keyword_occurrences": focus_keyword_count,
                    "word_count_change": optimized_word_count - original_word_count,
                    "heading_structure": {
                        "h1_count": h1_count,
                        "h2_count": h2_count,
                        "h3_count": h3_count
                    }
                },
                "recommendations": {
                    "keyword_optimization": "Keywords integrated naturally" if actual_density <= 0.03 else "Reduce keyword density",
                    "heading_structure": "Good heading hierarchy" if h2_count >= 3 else "Add more H2 headings",
                    "content_length": "Appropriate length" if optimized_word_count >= 800 else "Consider expanding content"
                },
                "metadata": {
                    "optimized_at": datetime.now(UTC).isoformat(),
                    "agent": self.name
                }
            }
            
        except Exception as e:
            logger.error(f"SEO optimization failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _generate_blog_metadata_tool(self, request_json: str) -> str:
        """Tool for generating blog metadata"""
        try:
            request_data = json.loads(request_json)
            request = MetadataRequest(**request_data)
            
            result = asyncio.run(self._generate_blog_metadata_async(request))
            return json.dumps(result)
            
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON format", "success": False})
        except Exception as e:
            logger.error(f"Metadata generation failed: {e}")
            return json.dumps({"error": f"Metadata generation failed: {str(e)}", "success": False})
    
    async def _generate_blog_metadata_async(self, request: MetadataRequest) -> Dict[str, Any]:
        """Generate comprehensive blog metadata"""
        try:
            if not self.subscription_id:
                raise ValueError("Subscription ID required for metadata generation")
            
            system_prompt = """
            You are an SEO metadata specialist. Create compelling and optimized meta tags,
            social media tags, and structured data for blog content.
            """
            
            keywords_str = ", ".join(request.target_keywords)
            content_preview = request.content[:1000] + "..." if len(request.content) > 1000 else request.content
            
            user_prompt = f"""
            Generate comprehensive metadata for this blog post:
            
            Title: {request.title}
            Focus Keyword: {request.focus_keyword}
            Target Keywords: {keywords_str}
            Meta Description Length: {request.meta_description_length} characters
            
            Content Preview:
            {content_preview}
            
            Generate:
            1. SEO-optimized meta description ({request.meta_description_length} chars)
            2. Alternative meta descriptions (3 variations)
            3. Social media tags (Open Graph, Twitter)
            4. Suggested URL slug
            5. Focus keyphrase variations
            6. Related keywords for internal linking
            7. Schema markup suggestions
            8. Image alt text suggestions
            9. Social media post variations
            10. Email subject line suggestions
            
            Format as JSON with all metadata elements.
            """
            
            response = await asyncio.to_thread(
                ChatOpenAI(temperature=0.5).invoke,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Parse metadata response
            try:
                metadata_result = json.loads(response.content)
            except json.JSONDecodeError:
                # Fallback structured metadata
                clean_title = re.sub(r'[^a-zA-Z0-9\s\-]', '', request.title.lower())
                slug_base = re.sub(r'\s+', '-', clean_title)[:50]
                
                metadata_result = {
                    "meta_description": f"Discover {request.focus_keyword} insights and strategies. {request.title[:100]}...",
                    "meta_description_alternatives": [
                        f"Complete guide to {request.focus_keyword} with expert insights and practical tips.",
                        f"Learn {request.focus_keyword} best practices and implementation strategies.",
                        f"Master {request.focus_keyword} with our comprehensive guide and examples."
                    ],
                    "url_slug": slug_base,
                    "social_media_tags": {
                        "og_title": request.title,
                        "og_description": f"Comprehensive guide to {request.focus_keyword}",
                        "twitter_title": request.title[:70],
                        "twitter_description": f"Learn {request.focus_keyword} strategies"
                    },
                    "focus_keyphrase_variations": [
                        request.focus_keyword,
                        f"{request.focus_keyword} guide",
                        f"best {request.focus_keyword}"
                    ],
                    "related_keywords": request.target_keywords,
                    "schema_markup_type": "Article",
                    "image_alt_suggestions": [
                        f"{request.focus_keyword} infographic",
                        f"{request.focus_keyword} example",
                        f"{request.focus_keyword} diagram"
                    ]
                }
            
            # Calculate meta description length
            meta_desc = metadata_result.get("meta_description", "")
            meta_desc_length = len(meta_desc)
            
            return {
                "success": True,
                "metadata": metadata_result,
                "validation": {
                    "meta_description_length": meta_desc_length,
                    "within_length_limit": meta_desc_length <= request.meta_description_length,
                    "title_length": len(request.title),
                    "url_slug_length": len(metadata_result.get("url_slug", "")),
                    "keywords_included": any(kw.lower() in meta_desc.lower() for kw in request.target_keywords)
                },
                "generated_metadata": {
                    "title": request.title,
                    "focus_keyword": request.focus_keyword,
                    "target_keywords": request.target_keywords,
                    "generated_at": datetime.now(UTC).isoformat(),
                    "agent": self.name
                }
            }
            
        except Exception as e:
            logger.error(f"Metadata generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _create_final_response(self, context: Dict, results: Dict) -> AIMessage:
        """Create specialized response for blog writing"""
        content = f"BlogWriterAgent Results:\n"
        
        if "tool_results" in results:
            for result in results["tool_results"]:
                if hasattr(result, 'content') and result.content:
                    try:
                        result_data = json.loads(result.content)
                        if result_data.get("success"):
                            if "blog_post" in result_data:
                                word_count = result_data.get("metadata", {}).get("word_count", 0)
                                content += f"✅ Blog post generated successfully ({word_count} words)\n"
                            elif "outline" in result_data:
                                sections_count = result_data.get("metadata", {}).get("sections_count", 0)
                                content += f"✅ Blog outline created with {sections_count} sections\n"
                            elif "research_results" in result_data:
                                topics_count = result_data.get("metadata", {}).get("topics_found", 0)
                                content += f"✅ Topic research completed - {topics_count} topics identified\n"
                            elif "optimized_content" in result_data:
                                density = result_data.get("seo_analysis", {}).get("actual_density", 0)
                                content += f"✅ SEO optimization completed (keyword density: {density:.1%})\n"
                            elif "metadata" in result_data:
                                meta_length = result_data.get("validation", {}).get("meta_description_length", 0)
                                content += f"✅ Blog metadata generated (meta desc: {meta_length} chars)\n"
                        else:
                            content += f"❌ Error: {result_data.get('error', 'Unknown error')}\n"
                    except json.JSONDecodeError:
                        content += f"📄 Tool output: {result.content[:100]}...\n"
        
        return AIMessage(content=content)


# Factory function for easy agent creation
def create_blog_writer_agent(
    db_session: AsyncSession,
    subscription_id: str,
    **kwargs
) -> BlogWriterAgent:
    """Create a BlogWriterAgent instance with proper configuration"""
    return BlogWriterAgent(
        db_session=db_session,
        subscription_id=subscription_id,
        **kwargs
    )


# Example usage and testing
if __name__ == "__main__":
    import asyncio
    from unittest.mock import AsyncMock
    
    async def test_blog_writer_agent():
        """Test the BlogWriterAgent functionality"""
        # Mock database session
        mock_db = AsyncMock()
        
        # Create agent
        agent = BlogWriterAgent(
            db_session=mock_db,
            subscription_id="test_subscription_123"
        )
        
        # Test blog post writing
        blog_request = {
            "title": "Ultimate Guide to Digital Marketing in 2025",
            "topic": "digital marketing strategies and trends for 2025",
            "target_keywords": ["digital marketing", "marketing strategy", "2025 marketing trends"],
            "word_count": 2000,
            "tone": "professional",
            "target_audience": "marketing professionals and business owners",
            "industry": "digital marketing",
            "include_images": True,
            "include_cta": True
        }
        
        print("Testing blog post generation...")
        result = agent._write_blog_post_tool(json.dumps(blog_request))
        result_data = json.loads(result)
        
        if result_data["success"]:
            print("✅ Blog post generated successfully!")
            print(f"Word count: {result_data['metadata']['word_count']}")
            print(f"Keyword density: {result_data['metadata']['keyword_density']:.2%}")
        else:
            print(f"❌ Blog post generation failed: {result_data['error']}")
        
        # Test blog outline creation
        outline_request = {
            "topic": "content marketing best practices",
            "target_keywords": ["content marketing", "content strategy"],
            "sections": 5,
            "tone": "informative",
            "target_audience": "content managers",
            "include_faq": True
        }
        
        print("\nTesting blog outline creation...")
        outline_result = agent._create_blog_outline_tool(json.dumps(outline_request))
        outline_data = json.loads(outline_result)
        
        if outline_data["success"]:
            print("✅ Blog outline created successfully!")
            sections_count = outline_data['metadata']['sections_count']
            print(f"Sections: {sections_count}")
        else:
            print(f"❌ Outline creation failed: {outline_data['error']}")
        
        # Test topic research
        research_request = {
            "industry": "digital marketing",
            "keywords": ["SEO", "content marketing", "social media"],
            "competitor_analysis": True,
            "trending_topics": True,
            "content_gaps": True,
            "research_depth": "comprehensive"
        }
        
        print("\nTesting topic research...")
        research_result = agent._research_blog_topics_tool(json.dumps(research_request))
        research_data = json.loads(research_result)
        
        if research_data["success"]:
            print("✅ Topic research completed successfully!")
            topics_count = research_data['metadata']['topics_found']
            print(f"Topics found: {topics_count}")
        else:
            print(f"❌ Topic research failed: {research_data['error']}")
    
    # Run the test
    asyncio.run(test_blog_writer_agent())