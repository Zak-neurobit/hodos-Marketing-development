"""
OpenAI API integration for content generation
"""

import openai
from typing import List, Dict, Any, Optional
import json
import asyncio
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from core.config_secure import settings
from core.cache import cache, cached
from models.subscription import UsageRecord
from services.stripe_service import stripe_service

# Initialize OpenAI
openai.api_key = settings.OPENAI_API_KEY


class OpenAIService:
    """Real OpenAI API integration for content generation"""
    
    # Pricing per 1K tokens (GPT-4 Turbo)
    PRICING = {
        "gpt-4-turbo": {
            "input": 0.01,   # $0.01 per 1K input tokens
            "output": 0.03   # $0.03 per 1K output tokens
        },
        "gpt-3.5-turbo": {
            "input": 0.0005,
            "output": 0.0015
        },
        "dall-e-3": {
            "1024x1024": 0.040,  # $0.040 per image
            "1024x1792": 0.080,  # $0.080 per image
            "1792x1024": 0.080   # $0.080 per image
        }
    }
    
    async def generate_ad_copy(
        self,
        db: AsyncSession,
        subscription_id: str,
        prompt: str,
        platform: str,
        tone: str = "professional",
        length: str = "medium",
        include_cta: bool = True,
        brand_voice: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate ad copy using GPT-4"""
        
        # Build system prompt
        system_prompt = self._build_ad_copy_system_prompt(platform, tone, brand_voice)
        
        # Build user prompt
        user_prompt = f"""
        Create {platform} ad copy for: {prompt}
        
        Requirements:
        - Tone: {tone}
        - Length: {length} ({self._get_length_guidelines(platform, length)})
        - Include CTA: {'Yes' if include_cta else 'No'}
        
        Generate 3 variations with different angles.
        """
        
        # Make API call
        response = await asyncio.to_thread(
            openai.ChatCompletion.create,
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.8,
            max_tokens=1000,
            n=1,
            response_format={"type": "json_object"}
        )
        
        # Parse response
        content = json.loads(response.choices[0].message.content)
        
        # Track usage
        tokens_used = response.usage.total_tokens
        await self._track_usage(db, subscription_id, "ai_credits", tokens_used)
        
        # Calculate cost
        cost = self._calculate_cost(
            settings.OPENAI_MODEL,
            response.usage.prompt_tokens,
            response.usage.completion_tokens
        )
        
        return {
            "variations": content.get("variations", []),
            "tokens_used": tokens_used,
            "cost": cost,
            "model": settings.OPENAI_MODEL
        }
    
    async def generate_image(
        self,
        db: AsyncSession,
        subscription_id: str,
        prompt: str,
        size: str = "1024x1024",
        quality: str = "standard",
        style: str = "vivid",
        n: int = 1
    ) -> Dict[str, Any]:
        """Generate images using DALL-E 3"""
        
        # Enhance prompt for better results
        enhanced_prompt = self._enhance_image_prompt(prompt)
        
        # Make API call
        response = await asyncio.to_thread(
            openai.Image.create,
            model="dall-e-3",
            prompt=enhanced_prompt,
            size=size,
            quality=quality,
            style=style,
            n=n
        )
        
        # Track usage (1000 credits per image)
        credits_used = n * 1000
        await self._track_usage(db, subscription_id, "ai_credits", credits_used)
        
        # Calculate cost
        cost = self.PRICING["dall-e-3"].get(size, 0.040) * n
        
        return {
            "images": [
                {
                    "url": img.url,
                    "revised_prompt": img.revised_prompt if hasattr(img, 'revised_prompt') else enhanced_prompt
                }
                for img in response.data
            ],
            "credits_used": credits_used,
            "cost": cost,
            "original_prompt": prompt,
            "enhanced_prompt": enhanced_prompt
        }
    
    async def optimize_content(
        self,
        db: AsyncSession,
        subscription_id: str,
        content: str,
        goal: str,
        platform: str,
        target_audience: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Optimize existing content for better performance"""
        
        system_prompt = f"""
        You are an expert {platform} marketer specializing in content optimization.
        Your goal is to improve content for: {goal}
        """
        
        user_prompt = f"""
        Optimize this content:
        
        {content}
        
        Optimization goal: {goal}
        Platform: {platform}
        Target audience: {json.dumps(target_audience) if target_audience else 'General'}
        
        Provide:
        1. Optimized version
        2. Key changes made
        3. Expected improvement areas
        4. A/B test suggestions
        """
        
        response = await asyncio.to_thread(
            openai.ChatCompletion.create,
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=1500
        )
        
        # Track usage
        tokens_used = response.usage.total_tokens
        await self._track_usage(db, subscription_id, "ai_credits", tokens_used)
        
        return {
            "optimized_content": response.choices[0].message.content,
            "tokens_used": tokens_used,
            "model": settings.OPENAI_MODEL
        }
    
    async def analyze_competitors(
        self,
        db: AsyncSession,
        subscription_id: str,
        competitor_ads: List[Dict[str, str]],
        industry: str
    ) -> Dict[str, Any]:
        """Analyze competitor ads and provide insights"""
        
        system_prompt = f"""
        You are a marketing strategist specializing in competitive analysis for {industry}.
        Analyze competitor ads and provide actionable insights.
        """
        
        user_prompt = f"""
        Analyze these competitor ads:
        
        {json.dumps(competitor_ads, indent=2)}
        
        Provide:
        1. Common themes and strategies
        2. Unique selling propositions
        3. Gaps and opportunities
        4. Recommended differentiation strategies
        5. Content recommendations
        """
        
        response = await asyncio.to_thread(
            openai.ChatCompletion.create,
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=2000
        )
        
        # Track usage
        tokens_used = response.usage.total_tokens
        await self._track_usage(db, subscription_id, "ai_credits", tokens_used)
        
        return {
            "analysis": response.choices[0].message.content,
            "tokens_used": tokens_used,
            "model": settings.OPENAI_MODEL
        }
    
    async def generate_campaign_ideas(
        self,
        db: AsyncSession,
        subscription_id: str,
        business_info: Dict[str, Any],
        goals: List[str],
        budget_range: str,
        duration: str
    ) -> Dict[str, Any]:
        """Generate complete campaign ideas"""
        
        system_prompt = """
        You are a senior marketing strategist with expertise in multi-channel campaigns.
        Create comprehensive campaign strategies that are creative, practical, and results-driven.
        """
        
        user_prompt = f"""
        Create 3 campaign ideas for:
        
        Business: {json.dumps(business_info)}
        Goals: {', '.join(goals)}
        Budget: {budget_range}
        Duration: {duration}
        
        For each campaign provide:
        1. Campaign name and theme
        2. Target audience
        3. Key messages
        4. Channel strategy (with budget allocation)
        5. Content calendar outline
        6. Success metrics
        7. Creative concepts
        
        Format as JSON.
        """
        
        response = await asyncio.to_thread(
            openai.ChatCompletion.create,
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.8,
            max_tokens=3000,
            response_format={"type": "json_object"}
        )
        
        # Track usage
        tokens_used = response.usage.total_tokens
        await self._track_usage(db, subscription_id, "ai_credits", tokens_used)
        
        return {
            "campaigns": json.loads(response.choices[0].message.content),
            "tokens_used": tokens_used,
            "model": settings.OPENAI_MODEL
        }
    
    async def generate_landing_page_copy(
        self,
        db: AsyncSession,
        subscription_id: str,
        product_info: Dict[str, Any],
        page_type: str,
        conversion_goal: str
    ) -> Dict[str, Any]:
        """Generate complete landing page copy"""
        
        system_prompt = """
        You are a conversion rate optimization expert and copywriter.
        Create high-converting landing page copy using proven frameworks like AIDA, PAS, and FAB.
        """
        
        user_prompt = f"""
        Create landing page copy for:
        
        Product/Service: {json.dumps(product_info)}
        Page Type: {page_type}
        Conversion Goal: {conversion_goal}
        
        Include:
        1. Headline (with 2 variations)
        2. Subheadline
        3. Hero section copy
        4. Benefits section (3-5 benefits)
        5. Features list
        6. Social proof section
        7. FAQ (5 questions)
        8. CTA buttons (primary and secondary)
        9. Urgency/Scarcity elements
        
        Format as JSON.
        """
        
        response = await asyncio.to_thread(
            openai.ChatCompletion.create,
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=2500,
            response_format={"type": "json_object"}
        )
        
        # Track usage
        tokens_used = response.usage.total_tokens
        await self._track_usage(db, subscription_id, "ai_credits", tokens_used)
        
        return {
            "landing_page": json.loads(response.choices[0].message.content),
            "tokens_used": tokens_used,
            "model": settings.OPENAI_MODEL
        }
    
    def _build_ad_copy_system_prompt(
        self,
        platform: str,
        tone: str,
        brand_voice: Optional[Dict[str, Any]]
    ) -> str:
        """Build system prompt for ad copy generation"""
        
        base_prompt = f"""
        You are an expert {platform} advertiser and copywriter.
        You understand the platform's best practices, character limits, and what drives engagement.
        
        Platform specifics:
        """
        
        platform_guidelines = {
            "facebook": """
            - Primary text: 125 characters (before "See More")
            - Headline: 40 characters
            - Description: 30 characters
            - Focus on benefits, social proof, and clear CTAs
            - Avoid overly promotional language
            """,
            "google": """
            - Headlines: 30 characters each (3 headlines)
            - Descriptions: 90 characters each (2 descriptions)
            - Include keywords naturally
            - Focus on search intent and clear value propositions
            """,
            "linkedin": """
            - Introductory text: 150 characters (before "See More")
            - Professional tone
            - Focus on business value and ROI
            - Industry-specific language
            """,
            "tiktok": """
            - Caption: 150 characters optimal
            - Casual, trendy language
            - Include relevant hashtags
            - Focus on entertainment value
            """
        }
        
        prompt = base_prompt + platform_guidelines.get(platform, "")
        
        if brand_voice:
            prompt += f"\n\nBrand voice: {json.dumps(brand_voice)}"
        
        prompt += f"\n\nTone: {tone}"
        prompt += "\n\nAlways respond with valid JSON containing a 'variations' array."
        
        return prompt
    
    def _get_length_guidelines(self, platform: str, length: str) -> str:
        """Get character count guidelines"""
        
        guidelines = {
            "facebook": {
                "short": "Primary text: 40-80 characters",
                "medium": "Primary text: 80-125 characters",
                "long": "Primary text: 125-250 characters"
            },
            "google": {
                "short": "Focus on 2 headlines, 1 description",
                "medium": "Use all 3 headlines, 2 descriptions",
                "long": "Maximize all available fields with variations"
            }
        }
        
        return guidelines.get(platform, {}).get(length, "Standard length")
    
    def _enhance_image_prompt(self, prompt: str) -> str:
        """Enhance image prompt for better DALL-E 3 results"""
        
        enhancements = [
            "high quality",
            "professional",
            "detailed",
            "vibrant colors",
            "sharp focus"
        ]
        
        # Add style and quality enhancers
        enhanced = f"{prompt}, {', '.join(enhancements)}"
        
        # Add photography terms for realism
        if "photo" in prompt.lower() or "realistic" in prompt.lower():
            enhanced += ", shot on professional camera, natural lighting"
        
        return enhanced
    
    def _calculate_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost of API call"""
        
        pricing = self.PRICING.get(model, self.PRICING["gpt-4-turbo"])
        
        input_cost = (input_tokens / 1000) * pricing["input"]
        output_cost = (output_tokens / 1000) * pricing["output"]
        
        return round(input_cost + output_cost, 4)
    
    async def _track_usage(
        self,
        db: AsyncSession,
        subscription_id: str,
        metric: str,
        quantity: int
    ):
        """Track AI usage for billing"""
        
        await stripe_service.record_usage(
            db,
            subscription_id,
            metric,
            Decimal(str(quantity)),
            metadata={
                "service": "openai",
                "timestamp": datetime.utcnow().isoformat()
            }
        )
    
    @cached(ttl=3600, key_prefix="ai_templates")
    async def get_content_templates(self, platform: str, category: str) -> List[Dict[str, Any]]:
        """Get pre-built content templates"""
        
        templates = {
            "facebook": {
                "ecommerce": [
                    {
                        "name": "Flash Sale",
                        "template": "⚡ {discount}% OFF Everything! ⚡\n\n{urgency} Don't miss out on {product_category}.\n\n✅ Free Shipping\n✅ Easy Returns\n\n{cta} →",
                        "variables": ["discount", "urgency", "product_category", "cta"]
                    },
                    {
                        "name": "New Arrival",
                        "template": "NEW: {product_name} is here! 🎉\n\n{key_benefit}\n\n{social_proof}\n\n{cta} before it sells out →",
                        "variables": ["product_name", "key_benefit", "social_proof", "cta"]
                    }
                ],
                "services": [
                    {
                        "name": "Free Consultation",
                        "template": "Struggling with {pain_point}? 🤔\n\nGet a FREE {consultation_type} consultation and discover how to {benefit}.\n\n📅 Limited spots available\n\n{cta} →",
                        "variables": ["pain_point", "consultation_type", "benefit", "cta"]
                    }
                ]
            }
        }
        
        return templates.get(platform, {}).get(category, [])


# Global instance
openai_service = OpenAIService()