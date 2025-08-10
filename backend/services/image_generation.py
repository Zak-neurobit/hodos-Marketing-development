"""
AI Image Generation Service
Handles image creation, editing, and optimization for marketing content
"""

from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import io
import base64
from datetime import datetime
import httpx
from PIL import Image, ImageDraw, ImageFont
import aiofiles
from loguru import logger

from core.config import settings


class ImageStyle(Enum):
    REALISTIC = "realistic"
    ILLUSTRATION = "illustration"
    MINIMAL = "minimal"
    CARTOON = "cartoon"
    PROFESSIONAL = "professional"
    CREATIVE = "creative"
    PHOTOGRAPHIC = "photographic"


class ImageSize(Enum):
    # Social Media Sizes
    INSTAGRAM_SQUARE = (1080, 1080)
    INSTAGRAM_PORTRAIT = (1080, 1350)
    INSTAGRAM_STORY = (1080, 1920)
    FACEBOOK_POST = (1200, 630)
    FACEBOOK_COVER = (820, 312)
    TWITTER_POST = (1024, 512)
    LINKEDIN_POST = (1200, 627)
    TIKTOK_VIDEO = (1080, 1920)
    
    # Ad Sizes
    DISPLAY_SQUARE = (250, 250)
    DISPLAY_BANNER = (728, 90)
    DISPLAY_LEADERBOARD = (728, 90)
    DISPLAY_RECTANGLE = (336, 280)
    DISPLAY_SKYSCRAPER = (120, 600)


class ImageGenerationService:
    """Service for AI-powered image generation and editing"""
    
    def __init__(self):
        self.openai_base_url = "https://api.openai.com/v1"
        self.openai_headers = {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}
        
        # Image optimization settings
        self.optimization_settings = {
            "quality": 85,
            "progressive": True,
            "optimize": True
        }
    
    async def generate_image(
        self,
        prompt: str,
        style: ImageStyle,
        size: ImageSize,
        brand_colors: Optional[List[str]] = None,
        avoid_elements: Optional[List[str]] = None,
        enhance_prompt: bool = True
    ) -> Dict[str, Any]:
        """Generate an image using DALL-E 3"""
        
        # Enhance prompt if requested
        if enhance_prompt:
            full_prompt = self._enhance_prompt(prompt, style, brand_colors, avoid_elements)
        else:
            full_prompt = prompt
        
        # Determine DALL-E size (1024x1024, 1024x1792, or 1792x1024)
        dalle_size = self._get_dalle_size(size)
        
        try:
            async with httpx.AsyncClient(base_url=self.openai_base_url, headers=self.openai_headers) as client:
                response = await client.post(
                    "/images/generations",
                json={
                    "model": "dall-e-3",
                    "prompt": full_prompt,
                    "size": dalle_size,
                    "quality": "standard",
                    "n": 1
                }
            )
                response.raise_for_status()
                
                data = response.json()
                image_url = data["data"][0]["url"]
                
                # Download and process the image
                image_data = await self._download_image(image_url)
                
                # Resize to target dimensions if needed
                final_image = await self._resize_image(image_data, size)
                
                return {
                    "image_data": final_image,
                    "prompt_used": full_prompt,
                    "original_size": dalle_size,
                    "final_size": size.value,
                    "style": style.value,
                    "generated_at": datetime.utcnow().isoformat()
                }
            
        except Exception as e:
            logger.error(f"Error generating image: {e}")
            raise
    
    def _enhance_prompt(
        self,
        base_prompt: str,
        style: ImageStyle,
        brand_colors: Optional[List[str]] = None,
        avoid_elements: Optional[List[str]] = None
    ) -> str:
        """Enhance prompt with style and brand guidelines"""
        
        style_modifiers = {
            ImageStyle.REALISTIC: "photorealistic, high quality photography, professional lighting",
            ImageStyle.ILLUSTRATION: "digital illustration, vector art style, clean lines",
            ImageStyle.MINIMAL: "minimalist design, simple shapes, clean composition, lots of white space",
            ImageStyle.CARTOON: "cartoon style, vibrant colors, playful design",
            ImageStyle.PROFESSIONAL: "corporate style, professional, clean, modern design",
            ImageStyle.CREATIVE: "creative, artistic, unique composition, eye-catching",
            ImageStyle.PHOTOGRAPHIC: "professional photography, depth of field, natural lighting"
        }
        
        enhanced = f"{base_prompt}, {style_modifiers.get(style, '')}"
        
        if brand_colors:
            enhanced += f", color palette: {', '.join(brand_colors)}"
        
        if avoid_elements:
            enhanced += f", avoid: {', '.join(avoid_elements)}"
        
        # Add quality modifiers
        enhanced += ", high quality, professional, suitable for advertising"
        
        return enhanced
    
    def _get_dalle_size(self, target_size: ImageSize) -> str:
        """Map target size to closest DALL-E 3 supported size"""
        width, height = target_size.value
        aspect_ratio = width / height
        
        if aspect_ratio > 1.5:  # Wide
            return "1792x1024"
        elif aspect_ratio < 0.7:  # Tall
            return "1024x1792"
        else:  # Square-ish
            return "1024x1024"
    
    async def _download_image(self, url: str) -> bytes:
        """Download image from URL"""
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.content
    
    async def _resize_image(self, image_data: bytes, target_size: ImageSize) -> str:
        """Resize image to target dimensions"""
        # Open image
        image = Image.open(io.BytesIO(image_data))
        
        # Get target dimensions
        target_width, target_height = target_size.value
        
        # Resize with high quality
        resized = image.resize(
            (target_width, target_height),
            Image.Resampling.LANCZOS
        )
        
        # Convert to base64
        buffer = io.BytesIO()
        resized.save(buffer, format="PNG", **self.optimization_settings)
        buffer.seek(0)
        
        return base64.b64encode(buffer.getvalue()).decode()
    
    async def add_text_overlay(
        self,
        image_data: str,
        text: str,
        position: str = "center",
        font_size: int = 48,
        color: str = "#FFFFFF",
        background_color: Optional[str] = None,
        font_family: str = "Arial"
    ) -> str:
        """Add text overlay to an image"""
        
        # Decode base64 image
        image_bytes = base64.b64decode(image_data)
        image = Image.open(io.BytesIO(image_bytes))
        
        # Create drawing context
        draw = ImageDraw.Draw(image)
        
        # Try to load font (fallback to default if not available)
        try:
            font = ImageFont.truetype(font_family, font_size)
        except:
            font = ImageFont.load_default()
        
        # Get text dimensions
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # Calculate position
        if position == "center":
            x = (image.width - text_width) // 2
            y = (image.height - text_height) // 2
        elif position == "top":
            x = (image.width - text_width) // 2
            y = 50
        elif position == "bottom":
            x = (image.width - text_width) // 2
            y = image.height - text_height - 50
        else:
            x, y = 50, 50
        
        # Add background if specified
        if background_color:
            padding = 20
            draw.rectangle(
                [x - padding, y - padding, x + text_width + padding, y + text_height + padding],
                fill=background_color
            )
        
        # Draw text
        draw.text((x, y), text, fill=color, font=font)
        
        # Convert back to base64
        buffer = io.BytesIO()
        image.save(buffer, format="PNG", **self.optimization_settings)
        buffer.seek(0)
        
        return base64.b64encode(buffer.getvalue()).decode()
    
    async def create_product_mockup(
        self,
        product_image: str,
        template: str = "device",
        background_style: str = "gradient"
    ) -> str:
        """Create product mockups for ads"""
        
        # This would integrate with a mockup generation service
        # For now, returning a placeholder implementation
        
        logger.info(f"Creating {template} mockup with {background_style} background")
        
        # In production, this would:
        # 1. Use a mockup template library
        # 2. Apply product image to template
        # 3. Generate background
        # 4. Compose final image
        
        return product_image
    
    async def generate_meme(
        self,
        template_name: str,
        top_text: str,
        bottom_text: str,
        brand_watermark: Optional[str] = None
    ) -> str:
        """Generate memes for social media marketing"""
        
        # This would use a meme template library
        # For now, creating a simple text-on-image meme
        
        # Popular meme templates mapping
        templates = {
            "drake": {"width": 600, "height": 795},
            "distracted_boyfriend": {"width": 800, "height": 600},
            "woman_yelling_cat": {"width": 800, "height": 450},
            "expanding_brain": {"width": 600, "height": 800}
        }
        
        # Create base image (in production, load actual template)
        template_info = templates.get(template_name, {"width": 600, "height": 600})
        image = Image.new("RGB", (template_info["width"], template_info["height"]), "white")
        draw = ImageDraw.Draw(image)
        
        # Add text
        font_size = 40
        try:
            font = ImageFont.truetype("Arial", font_size)
        except:
            font = ImageFont.load_default()
        
        # Top text
        draw.text((template_info["width"] // 2, 30), top_text, fill="white", font=font, anchor="mt")
        
        # Bottom text
        draw.text((template_info["width"] // 2, template_info["height"] - 30), bottom_text, fill="white", font=font, anchor="mb")
        
        # Add watermark if provided
        if brand_watermark:
            watermark_font = ImageFont.load_default()
            draw.text((10, template_info["height"] - 20), brand_watermark, fill="gray", font=watermark_font)
        
        # Convert to base64
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)
        
        return base64.b64encode(buffer.getvalue()).decode()
    
    async def optimize_for_platform(
        self,
        image_data: str,
        platform: str,
        add_safe_zones: bool = True
    ) -> Dict[str, str]:
        """Optimize image for specific platform requirements"""
        
        platform_specs = {
            "instagram": {
                "formats": ["square", "portrait", "story"],
                "safe_zones": {"story": {"top": 150, "bottom": 250}}
            },
            "facebook": {
                "formats": ["landscape", "square"],
                "text_limit": 0.2  # 20% text rule
            },
            "tiktok": {
                "formats": ["vertical"],
                "safe_zones": {"vertical": {"top": 100, "bottom": 150}}
            }
        }
        
        # Decode image
        image_bytes = base64.b64decode(image_data)
        image = Image.open(io.BytesIO(image_bytes))
        
        specs = platform_specs.get(platform, {})
        optimized_versions = {}
        
        # Create versions for each format
        for format_name in specs.get("formats", ["original"]):
            if format_name == "square":
                size = (1080, 1080)
            elif format_name == "portrait":
                size = (1080, 1350)
            elif format_name == "story" or format_name == "vertical":
                size = (1080, 1920)
            elif format_name == "landscape":
                size = (1200, 630)
            else:
                size = image.size
            
            # Resize
            resized = image.resize(size, Image.Resampling.LANCZOS)
            
            # Add safe zone indicators if requested
            if add_safe_zones and format_name in specs.get("safe_zones", {}):
                draw = ImageDraw.Draw(resized)
                zones = specs["safe_zones"][format_name]
                
                # Draw semi-transparent overlay for unsafe zones
                if "top" in zones:
                    draw.rectangle([0, 0, size[0], zones["top"]], fill=(255, 0, 0, 50))
                if "bottom" in zones:
                    draw.rectangle([0, size[1] - zones["bottom"], size[0], size[1]], fill=(255, 0, 0, 50))
            
            # Convert to base64
            buffer = io.BytesIO()
            resized.save(buffer, format="PNG", **self.optimization_settings)
            buffer.seek(0)
            
            optimized_versions[format_name] = base64.b64encode(buffer.getvalue()).decode()
        
        return optimized_versions