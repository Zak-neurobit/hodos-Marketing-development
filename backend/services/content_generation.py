"""
AI Content Generation Service
Handles all AI-powered content creation including ad copy, images, videos, and voice
"""

from typing import Dict, List, Optional, Any
from enum import Enum
import json
from datetime import datetime
import httpx
from loguru import logger

from core.config import settings


class ContentType(Enum):
    AD_COPY = "ad_copy"
    SOCIAL_POST = "social_post"
    EMAIL = "email"
    BLOG_POST = "blog_post"
    VIDEO_SCRIPT = "video_script"
    PRODUCT_DESCRIPTION = "product_description"


class Platform(Enum):
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    GOOGLE = "google"
    TIKTOK = "tiktok"
    LINKEDIN = "linkedin"
    TWITTER = "twitter"
    EMAIL = "email"
    GENERAL = "general"


class ToneOfVoice(Enum):
    PROFESSIONAL = "professional"
    CASUAL = "casual"
    FRIENDLY = "friendly"
    URGENT = "urgent"
    HUMOROUS = "humorous"
    INSPIRATIONAL = "inspirational"
    EDUCATIONAL = "educational"


class ContentGenerationService:
    """Service for generating AI-powered marketing content"""
    
    def __init__(self):
        self.openai_base_url = "https://api.openai.com/v1"
        self.openai_headers = {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}
        
        # Platform-specific constraints
        self.platform_constraints = {
            Platform.FACEBOOK: {
                "headline_max": 40,
                "primary_text_max": 125,
                "description_max": 30
            },
            Platform.INSTAGRAM: {
                "caption_max": 2200,
                "hashtag_limit": 30
            },
            Platform.GOOGLE: {
                "headline_max": 30,
                "description_max": 90,
                "path_max": 15
            },
            Platform.TIKTOK: {
                "caption_max": 2200,
                "hashtag_limit": 100
            },
            Platform.LINKEDIN: {
                "post_max": 3000,
                "article_headline_max": 150
            },
            Platform.TWITTER: {
                "tweet_max": 280,
                "thread_max": 25  # tweets per thread
            }
        }
    
    async def generate_ad_copy(
        self,
        product_name: str,
        product_description: str,
        target_audience: str,
        platform: Platform,
        tone: ToneOfVoice,
        keywords: Optional[List[str]] = None,
        call_to_action: Optional[str] = None,
        special_offer: Optional[str] = None,
        brand_voice_examples: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Generate platform-specific ad copy"""
        
        # Build the prompt
        prompt = self._build_ad_copy_prompt(
            product_name=product_name,
            product_description=product_description,
            target_audience=target_audience,
            platform=platform,
            tone=tone,
            keywords=keywords,
            call_to_action=call_to_action,
            special_offer=special_offer,
            brand_voice_examples=brand_voice_examples
        )
        
        try:
            async with httpx.AsyncClient(base_url=self.openai_base_url, headers=self.openai_headers) as client:
                response = await client.post(
                    "/chat/completions",
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are an expert copywriter specializing in digital marketing. You create compelling, conversion-focused ad copy that follows platform best practices."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7
                }
            )
                response.raise_for_status()
                
                data = response.json()
                result = json.loads(data["choices"][0]["message"]["content"])
            
                # Add metadata
                result["metadata"] = {
                    "platform": platform.value,
                    "tone": tone.value,
                    "generated_at": datetime.utcnow().isoformat(),
                    "model": settings.OPENAI_MODEL
                }
                
                return result
            
        except Exception as e:
            logger.error(f"Error generating ad copy: {e}")
            raise
    
    def _build_ad_copy_prompt(
        self,
        product_name: str,
        product_description: str,
        target_audience: str,
        platform: Platform,
        tone: ToneOfVoice,
        keywords: Optional[List[str]] = None,
        call_to_action: Optional[str] = None,
        special_offer: Optional[str] = None,
        brand_voice_examples: Optional[List[str]] = None
    ) -> str:
        """Build the prompt for ad copy generation"""
        
        constraints = self.platform_constraints.get(platform, {})
        
        prompt = f"""Generate {platform.value} ad copy for the following:

Product: {product_name}
Description: {product_description}
Target Audience: {target_audience}
Tone of Voice: {tone.value}
"""
        
        if keywords:
            prompt += f"\nKeywords to include: {', '.join(keywords)}"
        
        if call_to_action:
            prompt += f"\nCall to Action: {call_to_action}"
        
        if special_offer:
            prompt += f"\nSpecial Offer: {special_offer}"
        
        if brand_voice_examples:
            prompt += "\n\nBrand Voice Examples:"
            for example in brand_voice_examples[:3]:
                prompt += f"\n- {example}"
        
        # Platform-specific requirements
        if platform == Platform.FACEBOOK:
            prompt += f"""

Generate Facebook ad copy with:
- Primary Text (max {constraints['primary_text_max']} chars): Engaging opening that captures attention
- Headline (max {constraints['headline_max']} chars): Clear value proposition
- Description (max {constraints['description_max']} chars): Supporting details
- 3 alternative versions for A/B testing

Return ONLY valid JSON with structure (no other text):
{{
    "primary_version": {{
        "primary_text": "...",
        "headline": "...",
        "description": "..."
    }},
    "alternatives": [
        {{"primary_text": "...", "headline": "...", "description": "..."}},
        {{"primary_text": "...", "headline": "...", "description": "..."}},
        {{"primary_text": "...", "headline": "...", "description": "..."}}
    ],
    "hashtags": ["#relevant", "#hashtags"],
    "notes": "Strategy explanation"
}}"""
        
        elif platform == Platform.GOOGLE:
            prompt += f"""

Generate Google Ads copy with:
- Headlines (max {constraints['headline_max']} chars each): 5 compelling headlines
- Descriptions (max {constraints['description_max']} chars each): 3 benefit-focused descriptions
- Display Path (max {constraints['path_max']} chars each): 2 paths

Return ONLY valid JSON with structure (no other text):
{{
    "headlines": ["Headline 1", "Headline 2", "Headline 3", "Headline 4", "Headline 5"],
    "descriptions": ["Description 1", "Description 2", "Description 3"],
    "display_paths": ["Path1", "Path2"],
    "responsive_search_ad": {{
        "headlines": ["15 headlines for RSA"],
        "descriptions": ["4 descriptions for RSA"]
    }},
    "keywords_suggestions": ["keyword1", "keyword2", "..."],
    "notes": "Strategy explanation"
}}"""
        
        elif platform == Platform.INSTAGRAM:
            prompt += f"""

Generate Instagram post copy with:
- Caption (max {constraints['caption_max']} chars): Engaging story or message
- Hashtags (max {constraints['hashtag_limit']}): Mix of branded, niche, and trending
- First Comment: Additional hashtags or info

Return ONLY valid JSON with structure (no other text):
{{
    "caption": "...",
    "hashtags": ["#hashtag1", "#hashtag2", "..."],
    "first_comment": "...",
    "story_text": "Text overlay for Stories",
    "reel_hook": "First 3 seconds hook text",
    "cta_sticker_text": "Swipe Up / Link text",
    "notes": "Content strategy"
}}"""
        
        elif platform == Platform.TIKTOK:
            prompt += f"""

Generate TikTok video copy with:
- Caption (max {constraints['caption_max']} chars): Native, trendy language
- Hashtags: Mix of trending and niche tags
- Video Script: Hook, body, CTA structure

Return ONLY valid JSON with structure (no other text):
{{
    "caption": "...",
    "hashtags": ["#fyp", "#trending", "..."],
    "video_script": {{
        "hook": "First 3 seconds",
        "body": ["Scene 1", "Scene 2", "..."],
        "cta": "Call to action"
    }},
    "on_screen_text": ["Text overlay 1", "Text overlay 2"],
    "sounds_suggestions": ["Trending sound suggestions"],
    "notes": "Content strategy"
}}"""
        
        return prompt
    
    async def generate_email_copy(
        self,
        campaign_type: str,
        product_info: str,
        target_audience: str,
        tone: ToneOfVoice,
        personalization_fields: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Generate email marketing copy"""
        
        prompt = f"""Generate email marketing copy for:
Campaign Type: {campaign_type}
Product/Service: {product_info}
Target Audience: {target_audience}
Tone: {tone.value}
Personalization Fields Available: {personalization_fields or ['first_name']}

Create a complete email with:
1. Subject line (compelling, 30-50 chars)
2. Preview text (complements subject, 35-90 chars)
3. Email body (HTML-ready with clear structure)
4. Alternative subject lines for A/B testing

Return ONLY valid JSON with structure (no other text):
{{
    "subject_line": "...",
    "preview_text": "...",
    "body": {{
        "greeting": "...",
        "opening": "...",
        "main_content": ["paragraph1", "paragraph2", "..."],
        "cta_button_text": "...",
        "closing": "...",
        "signature": "..."
    }},
    "alternative_subjects": ["Alt 1", "Alt 2", "Alt 3"],
    "personalization_strategy": "How to use personalization",
    "notes": "Email strategy explanation"
}}"""
        
        try:
            async with httpx.AsyncClient(base_url=self.openai_base_url, headers=self.openai_headers) as client:
                response = await client.post(
                    "/chat/completions",
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are an email marketing expert who creates high-converting email campaigns."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7
                }
            )
                response.raise_for_status()
                
                data = response.json()
                return json.loads(data["choices"][0]["message"]["content"])
            
        except Exception as e:
            logger.error(f"Error generating email copy: {e}")
            raise
    
    async def generate_social_posts(
        self,
        topic: str,
        brand_info: str,
        platforms: List[Platform],
        tone: ToneOfVoice,
        post_count: int = 5,
        include_hashtags: bool = True
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Generate multiple social media posts for content calendar"""
        
        prompt = f"""Generate {post_count} social media posts about:
Topic: {topic}
Brand: {brand_info}
Tone: {tone.value}
Platforms: {', '.join([p.value for p in platforms])}

Create varied, engaging posts with different angles and formats.
Include relevant hashtags: {include_hashtags}

Return ONLY valid JSON with structure (no other text):
{{
    "posts": [
        {{
            "content": "Post text",
            "platforms": ["platform1", "platform2"],
            "media_suggestion": "Image/video description",
            "hashtags": ["#tag1", "#tag2"],
            "best_time_to_post": "Morning/Afternoon/Evening",
            "content_type": "educational/promotional/engaging/ugc"
        }}
    ],
    "content_calendar_notes": "Overall strategy"
}}"""
        
        try:
            async with httpx.AsyncClient(base_url=self.openai_base_url, headers=self.openai_headers) as client:
                response = await client.post(
                    "/chat/completions",
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are a social media expert who creates engaging, platform-optimized content."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.8
                }
            )
                response.raise_for_status()
                
                data = response.json()
                return json.loads(data["choices"][0]["message"]["content"])
            
        except Exception as e:
            logger.error(f"Error generating social posts: {e}")
            raise
    
    async def optimize_existing_copy(
        self,
        original_copy: str,
        platform: Platform,
        performance_data: Optional[Dict[str, float]] = None,
        optimization_goal: str = "increase_ctr"
    ) -> Dict[str, Any]:
        """Optimize existing ad copy based on performance data"""
        
        prompt = f"""Optimize this {platform.value} ad copy:

Original Copy:
{original_copy}

Optimization Goal: {optimization_goal}
"""
        
        if performance_data:
            prompt += f"""
Current Performance:
- CTR: {performance_data.get('ctr', 'N/A')}%
- Conversion Rate: {performance_data.get('conversion_rate', 'N/A')}%
- CPA: ${performance_data.get('cpa', 'N/A')}
"""
        
        prompt += """
Provide optimized versions with:
1. Explanation of changes
2. Expected improvement
3. A/B testing recommendations

Return ONLY valid JSON with structure (no other text):
{
    "optimized_versions": [
        {
            "copy": "...",
            "changes_made": ["change1", "change2"],
            "expected_improvement": "X% increase in CTR"
        }
    ],
    "testing_strategy": "How to test these variations",
    "notes": "Optimization rationale"
}"""
        
        try:
            async with httpx.AsyncClient(base_url=self.openai_base_url, headers=self.openai_headers) as client:
                response = await client.post(
                    "/chat/completions",
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are a conversion optimization expert who improves ad performance through copy optimization."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.6
                }
            )
                response.raise_for_status()
                
                data = response.json()
                return json.loads(data["choices"][0]["message"]["content"])
            
        except Exception as e:
            logger.error(f"Error optimizing copy: {e}")
            raise