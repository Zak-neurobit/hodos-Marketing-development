"""
AI Service - Core AI functionality for content generation
Centralized AI service for all content generation needs
"""

import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import json
from loguru import logger
from openai import AsyncOpenAI

from .config import settings


class AIService:
    """Core AI service for content generation"""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL or "gpt-4-turbo-preview"
    
    async def generate_video_script(
        self,
        business_info: Dict[str, Any],
        campaign_goal: str,
        video_type: str,
        target_audience: Dict[str, Any],
        duration: int
    ) -> Dict[str, Any]:
        """Generate AI-powered video ad script"""
        
        # Video type specific instructions
        video_instructions = {
            "skippable_instream": {
                "structure": "Hook (0-5s) → Problem (5-10s) → Solution (10-20s) → CTA (20-30s)",
                "key_points": [
                    "Capture attention in first 5 seconds before skip button",
                    "Front-load key message",
                    "Use pattern interrupts",
                    "Include clear CTA throughout"
                ]
            },
            "non_skippable_instream": {
                "structure": "Hook (0-3s) → Message (3-12s) → CTA (12-15s)",
                "key_points": [
                    "Every second counts in 15-20 second format",
                    "Single focused message",
                    "Strong visual storytelling",
                    "End with clear next step"
                ]
            },
            "bumper": {
                "structure": "Single message + brand (6s total)",
                "key_points": [
                    "Think billboard - one simple message",
                    "Strong audio/visual combination",
                    "Memorable brand moment",
                    "No time for complex stories"
                ]
            },
            "video_discovery": {
                "structure": "Hook → Story → Value → CTA",
                "key_points": [
                    "Compelling thumbnail and title crucial",
                    "Educational or entertaining content",
                    "Deliver value upfront",
                    "Include end screen elements"
                ]
            }
        }
        
        instructions = video_instructions.get(video_type, video_instructions["skippable_instream"])
        
        prompt = f"""
        Create a compelling {duration}-second {video_type} YouTube video ad script for:
        
        Business: {business_info.get('name', 'Business')}
        Industry: {business_info.get('industry', 'General')}
        Product/Service: {business_info.get('product_description', 'Product')}
        Campaign Goal: {campaign_goal}
        Target Audience: {json.dumps(target_audience)}
        
        Video Structure: {instructions['structure']}
        
        Key Requirements:
        {chr(10).join(f"- {point}" for point in instructions['key_points'])}
        
        Generate a detailed script with:
        1. Scene-by-scene breakdown with timestamps
        2. Visual descriptions for each scene
        3. Dialogue/voiceover text
        4. On-screen text/graphics
        5. Music/sound effect notes
        6. Multiple hook variations (3-5 options)
        7. CTA variations (2-3 options)
        8. Production notes and tips
        
        Make it engaging, authentic, and optimized for YouTube's algorithm.
        Format as a structured JSON object.
        """
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert video scriptwriter specializing in YouTube ads that convert. You understand viewer psychology and platform best practices."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=2500,
                response_format={"type": "json_object"}
            )
            
            script_data = json.loads(response.choices[0].message.content)
            
            # Ensure all required fields
            return {
                "video_type": video_type,
                "duration": duration,
                "structure": instructions['structure'],
                "scenes": script_data.get("scenes", []),
                "hooks": script_data.get("hooks", []),
                "ctas": script_data.get("ctas", []),
                "voiceover_script": script_data.get("voiceover_script", ""),
                "visual_notes": script_data.get("visual_notes", []),
                "production_tips": script_data.get("production_tips", []),
                "estimated_cost": script_data.get("estimated_cost", "Varies by production quality")
            }
            
        except Exception as e:
            logger.error(f"Error generating video script: {e}")
            raise
    
    async def generate_video_script_detailed(
        self,
        business_info: Dict[str, Any],
        campaign_goal: str,
        video_type: str,
        target_audience: Dict[str, Any],
        duration: int,
        structure: str
    ) -> Dict[str, Any]:
        """Generate detailed video script with specific structure"""
        
        prompt = f"""
        Create a detailed {duration}-second {video_type} YouTube video script.
        
        Context:
        - Business: {json.dumps(business_info)}
        - Goal: {campaign_goal}
        - Audience: {json.dumps(target_audience)}
        - Structure: {structure}
        
        Provide a complete production-ready script with:
        
        1. SCENES (timestamp, visuals, action, text overlays)
        2. DIALOGUE (word-for-word voiceover/dialogue)
        3. HOOKS (5 tested variations for A/B testing)
        4. MUSIC (specific mood/genre for each section)
        5. TRANSITIONS (how scenes connect)
        6. GRAPHICS (lower thirds, titles, animations)
        7. COLOR PALETTE (brand-aligned colors)
        8. SHOT LIST (specific camera angles/movements)
        
        Output as detailed JSON with all production elements.
        """
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a YouTube video production expert who creates scripts that have generated millions of views and conversions."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=3000,
                response_format={"type": "json_object"}
            )
            
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            logger.error(f"Error generating detailed script: {e}")
            raise
    
    async def analyze_video_script(
        self,
        script: Dict[str, Any],
        video_type: str,
        target_metrics: List[str]
    ) -> Dict[str, Any]:
        """Analyze video script for effectiveness"""
        
        prompt = f"""
        Analyze this {video_type} YouTube video script for effectiveness:
        
        Script: {json.dumps(script)}
        
        Evaluate against these metrics: {', '.join(target_metrics)}
        
        Provide detailed analysis:
        1. Strengths (what works well)
        2. Weaknesses (what needs improvement)
        3. Hook effectiveness score (1-10)
        4. Retention prediction (% likely to watch full video)
        5. CTA clarity score (1-10)
        6. Brand alignment assessment
        7. Platform optimization (YouTube-specific factors)
        8. Specific improvements with examples
        
        Be brutally honest and specific.
        Format as JSON with scores and recommendations.
        """
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a video marketing analyst who evaluates scripts for maximum impact and conversion."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.6,
                max_tokens=2000,
                response_format={"type": "json_object"}
            )
            
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            logger.error(f"Error analyzing script: {e}")
            raise
    
    async def generate_video_hooks(
        self,
        current_hook: str,
        business_info: Dict[str, Any],
        target_audience: Dict[str, Any],
        num_variations: int = 5
    ) -> List[Dict[str, Any]]:
        """Generate multiple video hook variations"""
        
        prompt = f"""
        Create {num_variations} powerful video hooks for YouTube ads.
        
        Current Hook: {current_hook or 'None provided'}
        Business: {json.dumps(business_info)}
        Audience: {json.dumps(target_audience)}
        
        Generate hooks that:
        1. Stop scrolling immediately (pattern interrupt)
        2. Create curiosity or urgency
        3. Speak directly to audience pain points
        4. Are 5 seconds or less
        5. Work with or without sound
        
        For each hook provide:
        - Text: The exact words/visuals
        - Type: Question/Statement/Statistic/Story/Challenge
        - Psychology: Why it works
        - Visual: What to show on screen
        - Expected retention: Predicted 5-second view rate
        
        Format as JSON array of hook objects.
        """
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a master of creating video hooks that achieve 50%+ view rates on YouTube."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.9,
                max_tokens=2000,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            return result.get("hooks", [])
            
        except Exception as e:
            logger.error(f"Error generating hooks: {e}")
            raise
    
    async def generate_ad_copy(
        self,
        platform: str,
        business_info: Dict[str, Any],
        campaign_goal: str,
        target_audience: Dict[str, Any],
        tone: str = "professional",
        variations: int = 3
    ) -> Dict[str, Any]:
        """Generate ad copy for any platform"""
        
        platform_limits = {
            "facebook": {"headline": 40, "text": 125, "description": 30},
            "google": {"headline": 30, "description": 90},
            "youtube": {"title": 100, "description": 5000},
            "linkedin": {"headline": 70, "text": 150},
            "tiktok": {"caption": 150}
        }
        
        limits = platform_limits.get(platform, platform_limits["facebook"])
        
        prompt = f"""
        Create {variations} high-converting ad copy variations for {platform}.
        
        Business: {json.dumps(business_info)}
        Goal: {campaign_goal}
        Audience: {json.dumps(target_audience)}
        Tone: {tone}
        
        Character limits:
        {json.dumps(limits)}
        
        For each variation provide:
        1. Headlines (multiple options)
        2. Primary text/description
        3. Call-to-action options
        4. Hashtags (if applicable)
        5. Emoji usage (if appropriate)
        
        Focus on benefits, urgency, and clear value proposition.
        Format as JSON with all variations.
        """
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"You are an expert {platform} ads copywriter with proven track record of high CTR and conversions."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=2000,
                response_format={"type": "json_object"}
            )
            
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            logger.error(f"Error generating ad copy: {e}")
            raise
    
    async def generate_landing_page_copy(
        self,
        business_info: Dict[str, Any],
        offer: str,
        target_audience: Dict[str, Any],
        page_type: str = "standard"
    ) -> Dict[str, Any]:
        """Generate landing page copy"""
        
        prompt = f"""
        Create high-converting landing page copy for:
        
        Business: {json.dumps(business_info)}
        Offer: {offer}
        Audience: {json.dumps(target_audience)}
        Page Type: {page_type}
        
        Generate:
        1. Hero section (headline, subheadline, CTA)
        2. Problem/solution section
        3. Benefits section (3-5 key benefits)
        4. Social proof section
        5. FAQ section (5 questions)
        6. Final CTA section
        7. Meta title and description
        
        Use proven copywriting formulas (AIDA, PAS, etc).
        Format as structured JSON.
        """
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a conversion copywriter specializing in landing pages that convert at 30%+ rates."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=3000,
                response_format={"type": "json_object"}
            )
            
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            logger.error(f"Error generating landing page copy: {e}")
            raise
    
    async def optimize_content(
        self,
        content: str,
        optimization_goal: str,
        platform: str
    ) -> Dict[str, Any]:
        """Optimize existing content for better performance"""
        
        prompt = f"""
        Optimize this {platform} content for {optimization_goal}:
        
        Current content: {content}
        
        Provide:
        1. Optimized version
        2. Key changes made
        3. Expected improvement (%)
        4. A/B test suggestions
        5. Additional variations to test
        
        Focus on proven optimization techniques.
        Format as JSON with before/after comparison.
        """
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a content optimization specialist who improves conversion rates through strategic copywriting."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.6,
                max_tokens=1500,
                response_format={"type": "json_object"}
            )
            
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            logger.error(f"Error optimizing content: {e}")
            raise
    
    async def generate_email_sequence(
        self,
        business_info: Dict[str, Any],
        sequence_type: str,
        num_emails: int,
        goal: str
    ) -> List[Dict[str, Any]]:
        """Generate email sequence"""
        
        prompt = f"""
        Create a {num_emails}-email {sequence_type} sequence for:
        
        Business: {json.dumps(business_info)}
        Goal: {goal}
        
        For each email provide:
        1. Subject line (2-3 variations)
        2. Preview text
        3. Email body (HTML-friendly)
        4. CTA buttons
        5. Timing (days after previous email)
        6. Personalization tokens
        
        Follow email marketing best practices.
        Format as JSON array of email objects.
        """
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an email marketing expert who creates sequences with 40%+ open rates and 10%+ CTR."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=4000,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            return result.get("emails", [])
            
        except Exception as e:
            logger.error(f"Error generating email sequence: {e}")
            raise