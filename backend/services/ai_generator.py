import asyncio
from typing import Dict, List, Any
from openai import AsyncOpenAI
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
import json

from core.config import settings


class AdCopyOutput(BaseModel):
    headline: str = Field(description="The main headline for the ad")
    body: str = Field(description="The body text of the ad")
    cta: str = Field(description="Call to action text")
    hooks: List[str] = Field(description="Alternative hooks for A/B testing")
    platform_specific: Dict[str, Dict[str, str]] = Field(description="Platform-specific variations")


class AIContentGenerator:
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.langchain_model = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            temperature=0.8,
            api_key=settings.OPENAI_API_KEY
        )
        self.json_parser = JsonOutputParser(pydantic_object=AdCopyOutput)
        
    async def generate_ad_copy(self, request) -> Dict[str, Any]:
        prompt = self._build_ad_copy_prompt(request)
        
        variations = []
        for i in range(request.variations):
            response = await self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an expert digital marketing copywriter."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=500
            )
            
            content = response.choices[0].message.content
            try:
                parsed = json.loads(content)
                variations.append(parsed)
            except:
                variations.append({
                    "headline": content.split("\n")[0],
                    "body": "\n".join(content.split("\n")[1:]),
                    "cta": request.call_to_action or "Learn More"
                })
        
        return {
            "primary": variations[0] if variations else {},
            "variations": variations[1:] if len(variations) > 1 else []
        }
    
    def _build_ad_copy_prompt(self, request) -> str:
        return f"""
        Create compelling ad copy for {request.platform} with the following details:
        
        Brand: {request.brand_name}
        Product/Service: {request.product_description}
        Target Audience: {request.target_audience}
        Tone: {request.tone}
        Call to Action: {request.call_to_action or 'Create an appropriate CTA'}
        
        Platform requirements:
        - Facebook/Instagram: Headline (40 chars), Body (125 chars), CTA
        - Google Ads: Headline (30 chars), Description (90 chars)
        - LinkedIn: Headline (70 chars), Body (150 chars)
        
        Return the response in JSON format:
        {{
            "headline": "...",
            "body": "...",
            "cta": "...",
            "hooks": ["hook1", "hook2"],
            "platform_specific": {{
                "facebook": {{"headline": "...", "body": "..."}},
                "google": {{"headline": "...", "description": "..."}}
            }}
        }}
        """
    
    async def generate_images(self, request) -> Dict[str, List[Dict]]:
        # For now, return placeholder data
        # In production, integrate with DALL-E or Stable Diffusion
        return {
            "images": [
                {
                    "url": f"https://placeholder.com/400x400?text=Generated+Image+{i}",
                    "prompt": request.prompt,
                    "style": request.style,
                    "metadata": {
                        "width": 1024,
                        "height": 1024,
                        "format": "png"
                    }
                }
                for i in range(request.variations)
            ]
        }
    
    async def optimize_content_for_platform(self, content: str, platform: str) -> str:
        prompt = f"""
        Optimize this content for {platform}:
        
        {content}
        
        Consider platform-specific requirements:
        - Character limits
        - Best practices
        - Audience behavior
        - Platform algorithms
        
        Return optimized version.
        """
        
        response = await self.client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": "You are a social media optimization expert."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=300
        )
        
        return response.choices[0].message.content