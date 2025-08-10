"""
AI Video Generation Service
Handles video creation, scripts, and UGC-style content for marketing
"""

from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from datetime import datetime
import json
import httpx
from loguru import logger

from core.config import settings


class VideoStyle(Enum):
    UGC_TESTIMONIAL = "ugc_testimonial"
    PRODUCT_DEMO = "product_demo"
    EXPLAINER = "explainer"
    SOCIAL_AD = "social_ad"
    TUTORIAL = "tutorial"
    BRAND_STORY = "brand_story"
    MEME_VIDEO = "meme_video"


class VideoFormat(Enum):
    VERTICAL_9_16 = (1080, 1920)  # TikTok, Reels, Shorts
    SQUARE_1_1 = (1080, 1080)     # Instagram Feed
    HORIZONTAL_16_9 = (1920, 1080) # YouTube, Facebook
    STORY = (1080, 1920)          # Stories format


class VoiceStyle(Enum):
    CONVERSATIONAL = "conversational"
    PROFESSIONAL = "professional"
    ENERGETIC = "energetic"
    CALM = "calm"
    FUNNY = "funny"
    DRAMATIC = "dramatic"


class VideoGenerationService:
    """Service for AI-powered video generation and editing"""
    
    def __init__(self):
        self.openai_client = httpx.AsyncClient(
            base_url="https://api.openai.com/v1",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}
        )
    
    async def generate_video_script(
        self,
        product_name: str,
        product_benefits: List[str],
        video_style: VideoStyle,
        duration_seconds: int = 30,
        target_platform: str = "tiktok",
        include_hook: bool = True,
        include_cta: bool = True
    ) -> Dict[str, Any]:
        """Generate a video script optimized for engagement"""
        
        prompt = f"""Create a {duration_seconds}-second video script for {product_name}.
Style: {video_style.value}
Platform: {target_platform}
Product benefits: {', '.join(product_benefits)}

Requirements:
- Hook in first 3 seconds: {include_hook}
- Clear CTA at end: {include_cta}
- Platform-optimized language and pacing
- Scene-by-scene breakdown with timing

Return as JSON:
{{
    "hook": "Opening line to grab attention",
    "scenes": [
        {{
            "scene_number": 1,
            "duration": 3,
            "visual": "What's shown on screen",
            "dialogue": "What's said",
            "text_overlay": "Any on-screen text",
            "music_direction": "Music/sound notes"
        }}
    ],
    "cta": {{
        "dialogue": "Call to action speech",
        "visual": "CTA visual",
        "duration": 3
    }},
    "total_duration": {duration_seconds},
    "hashtags": ["#relevant", "#hashtags"],
    "caption": "Video caption for platform"
}}"""
        
        try:
            response = await self.openai_client.post(
                "/chat/completions",
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are a viral video script writer specializing in short-form content."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.8,
                    "response_format": {"type": "json_object"}
                }
            )
            response.raise_for_status()
            
            data = response.json()
            return json.loads(data["choices"][0]["message"]["content"])
            
        except Exception as e:
            logger.error(f"Error generating video script: {e}")
            raise
    
    async def generate_ugc_script(
        self,
        product_name: str,
        customer_problem: str,
        solution_benefits: List[str],
        testimonial_style: str = "authentic",
        include_b_roll: bool = True
    ) -> Dict[str, Any]:
        """Generate UGC-style testimonial video script"""
        
        prompt = f"""Create an authentic UGC testimonial script for {product_name}.

Customer Problem: {customer_problem}
Key Benefits: {', '.join(solution_benefits)}
Style: {testimonial_style}

Create a natural, conversational script that doesn't sound scripted.
Include specific details and emotional moments.

Return as JSON:
{{
    "opening": {{
        "setting": "Where/how video starts",
        "dialogue": "Natural opening line",
        "emotion": "Happy/frustrated/excited"
    }},
    "problem_story": {{
        "dialogue": "Personal story about the problem",
        "b_roll_suggestions": ["B-roll shot ideas"] if {include_b_roll} else []
    }},
    "discovery": {{
        "dialogue": "How they found the product",
        "reaction": "Initial thoughts"
    }},
    "transformation": {{
        "dialogue": "How product helped",
        "specific_examples": ["Concrete examples"],
        "b_roll_suggestions": ["Product in use shots"]
    }},
    "recommendation": {{
        "dialogue": "Why others should try",
        "authenticity_tips": ["Make it real"]
    }},
    "video_notes": "Director notes for authentic feel"
}}"""
        
        try:
            response = await self.openai_client.post(
                "/chat/completions",
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are a UGC content specialist who creates authentic, relatable testimonial scripts."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "response_format": {"type": "json_object"}
                }
            )
            response.raise_for_status()
            
            data = response.json()
            return json.loads(data["choices"][0]["message"]["content"])
            
        except Exception as e:
            logger.error(f"Error generating UGC script: {e}")
            raise
    
    async def generate_voice_over(
        self,
        text: str,
        voice_style: VoiceStyle,
        voice_gender: str = "neutral",
        pace: float = 1.0,
        emotion: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate AI voice-over for video content"""
        
        # Using OpenAI's TTS API
        voice_map = {
            "neutral": "nova",
            "male": "onyx",
            "female": "shimmer"
        }
        
        selected_voice = voice_map.get(voice_gender, "nova")
        
        try:
            response = await self.openai_client.post(
                "/audio/speech",
                json={
                    "model": "tts-1",
                    "input": text,
                    "voice": selected_voice,
                    "speed": pace
                }
            )
            response.raise_for_status()
            
            # Get audio data
            audio_data = response.content
            
            return {
                "audio_data": audio_data,
                "duration_estimate": len(text.split()) / 150 * 60,  # Rough estimate
                "voice_used": selected_voice,
                "style": voice_style.value,
                "generated_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error generating voice-over: {e}")
            raise
    
    async def create_video_storyboard(
        self,
        script: Dict[str, Any],
        include_shot_list: bool = True,
        include_props: bool = True,
        include_talent_direction: bool = True
    ) -> Dict[str, Any]:
        """Create detailed storyboard from script"""
        
        prompt = f"""Create a detailed video storyboard from this script:
{json.dumps(script, indent=2)}

Include:
- Shot list: {include_shot_list}
- Props needed: {include_props}
- Talent direction: {include_talent_direction}

Return as JSON:
{{
    "pre_production": {{
        "location": "Where to shoot",
        "props": ["List of props needed"],
        "wardrobe": "Clothing suggestions",
        "equipment": ["Camera", "Lighting", "Audio"]
    }},
    "shot_list": [
        {{
            "shot_number": 1,
            "shot_type": "Close-up/Wide/Medium",
            "duration": 3,
            "description": "What happens",
            "camera_movement": "Static/Pan/Zoom",
            "talent_direction": "What talent should do",
            "props_in_shot": ["Props visible"]
        }}
    ],
    "post_production": {{
        "editing_style": "Quick cuts/Smooth transitions",
        "color_grade": "Bright/Moody/Natural",
        "music_style": "Upbeat/Calm/Dramatic",
        "effects": ["Text overlays", "Transitions"]
    }},
    "production_tips": ["Pro tips for better video"]
}}"""
        
        try:
            response = await self.openai_client.post(
                "/chat/completions",
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are a video production expert who creates detailed storyboards."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.6,
                    "response_format": {"type": "json_object"}
                }
            )
            response.raise_for_status()
            
            data = response.json()
            return json.loads(data["choices"][0]["message"]["content"])
            
        except Exception as e:
            logger.error(f"Error creating storyboard: {e}")
            raise
    
    async def generate_video_variations(
        self,
        base_script: Dict[str, Any],
        num_variations: int = 3,
        vary_elements: List[str] = ["hook", "cta", "pacing"]
    ) -> List[Dict[str, Any]]:
        """Generate variations of video script for A/B testing"""
        
        prompt = f"""Create {num_variations} variations of this video script:
{json.dumps(base_script, indent=2)}

Vary these elements: {', '.join(vary_elements)}
Keep the core message but test different approaches.

Return as JSON:
{{
    "variations": [
        {{
            "variation_id": 1,
            "changes_made": ["What was changed"],
            "expected_impact": "Why this might work better",
            "script": {{
                // Full script with changes
            }}
        }}
    ],
    "testing_strategy": "How to test these variations"
}}"""
        
        try:
            response = await self.openai_client.post(
                "/chat/completions",
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are a video optimization expert who creates high-converting variations."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.8,
                    "response_format": {"type": "json_object"}
                }
            )
            response.raise_for_status()
            
            data = response.json()
            result = json.loads(data["choices"][0]["message"]["content"])
            return result.get("variations", [])
            
        except Exception as e:
            logger.error(f"Error generating video variations: {e}")
            raise
    
    async def analyze_competitor_video(
        self,
        video_url: str,
        analysis_focus: List[str] = ["hook", "structure", "cta", "engagement"]
    ) -> Dict[str, Any]:
        """Analyze competitor video for insights"""
        
        # In production, this would:
        # 1. Download/access video
        # 2. Use video analysis APIs
        # 3. Extract insights
        
        prompt = f"""Analyze this competitor video URL: {video_url}
Focus areas: {', '.join(analysis_focus)}

Provide insights on:
1. What makes it effective/ineffective
2. Key techniques used
3. How we can improve on it

Return as JSON:
{{
    "video_breakdown": {{
        "hook_analysis": "First 3 seconds effectiveness",
        "structure": "How video flows",
        "engagement_techniques": ["Techniques used"],
        "cta_effectiveness": "How CTA is presented"
    }},
    "strengths": ["What works well"],
    "weaknesses": ["What could improve"],
    "opportunities": ["How to do better"],
    "recommended_approach": "Strategy to outperform"
}}"""
        
        try:
            response = await self.openai_client.post(
                "/chat/completions",
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are a video marketing analyst who identifies winning strategies."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "response_format": {"type": "json_object"}
                }
            )
            response.raise_for_status()
            
            data = response.json()
            return json.loads(data["choices"][0]["message"]["content"])
            
        except Exception as e:
            logger.error(f"Error analyzing competitor video: {e}")
            raise