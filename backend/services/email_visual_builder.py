"""
Email Visual Builder Service
Drag-and-drop email template builder with AI assistance
"""

import json
import uuid
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import base64
from PIL import Image, ImageDraw, ImageFont
import io
from bs4 import BeautifulSoup
import cssutils
import re
from loguru import logger

from services.ai_content_service import AIContentService
from services.gohighlevel_service import GoHighLevelService


class EmailVisualBuilderService:
    """Visual email template builder with AI-powered design assistance."""
    
    def __init__(self):
        self.ai_service = AIContentService()
        self.ghl_service = GoHighLevelService()
        
        # Template blocks configuration
        self.block_types = {
            "header": {
                "name": "Header",
                "icon": "header",
                "default_content": {
                    "logo": True,
                    "menu": False,
                    "social_links": True
                }
            },
            "hero": {
                "name": "Hero Section",
                "icon": "image",
                "default_content": {
                    "image": "placeholder",
                    "headline": "Your Headline Here",
                    "subheadline": "Supporting text goes here",
                    "cta_button": "Get Started"
                }
            },
            "text": {
                "name": "Text Block",
                "icon": "text",
                "default_content": {
                    "content": "Add your content here..."
                }
            },
            "image": {
                "name": "Image",
                "icon": "image",
                "default_content": {
                    "src": "placeholder",
                    "alt": "Image description",
                    "link": ""
                }
            },
            "button": {
                "name": "Button",
                "icon": "button",
                "default_content": {
                    "text": "Click Here",
                    "url": "#",
                    "style": "primary"
                }
            },
            "divider": {
                "name": "Divider",
                "icon": "minus",
                "default_content": {
                    "style": "solid",
                    "color": "#e0e0e0",
                    "margin": "20px"
                }
            },
            "columns": {
                "name": "Columns",
                "icon": "columns",
                "default_content": {
                    "columns": 2,
                    "gap": "20px",
                    "content": []
                }
            },
            "social": {
                "name": "Social Links",
                "icon": "share",
                "default_content": {
                    "facebook": "",
                    "twitter": "",
                    "instagram": "",
                    "linkedin": ""
                }
            },
            "footer": {
                "name": "Footer",
                "icon": "footer",
                "default_content": {
                    "company_info": True,
                    "unsubscribe": True,
                    "address": True
                }
            },
            "video": {
                "name": "Video",
                "icon": "video",
                "default_content": {
                    "thumbnail": "placeholder",
                    "video_url": "",
                    "play_button": True
                }
            },
            "testimonial": {
                "name": "Testimonial",
                "icon": "quote",
                "default_content": {
                    "quote": "Customer testimonial here",
                    "author": "Customer Name",
                    "title": "Company/Title",
                    "avatar": "placeholder"
                }
            },
            "product": {
                "name": "Product Card",
                "icon": "shopping",
                "default_content": {
                    "image": "placeholder",
                    "name": "Product Name",
                    "price": "$99.99",
                    "description": "Product description",
                    "cta": "Shop Now"
                }
            },
            "countdown": {
                "name": "Countdown Timer",
                "icon": "clock",
                "default_content": {
                    "end_date": "",
                    "message": "Offer ends in:",
                    "style": "boxes"
                }
            },
            "survey": {
                "name": "Survey/Poll",
                "icon": "poll",
                "default_content": {
                    "question": "How likely are you to recommend us?",
                    "type": "nps",
                    "options": []
                }
            },
            "dynamic": {
                "name": "Dynamic Content",
                "icon": "code",
                "default_content": {
                    "condition": "subscriber.segment",
                    "variants": []
                }
            }
        }
        
        # Pre-built templates
        self.templates = {
            "welcome": {
                "name": "Welcome Series",
                "category": "onboarding",
                "blocks": ["header", "hero", "text", "columns", "footer"]
            },
            "newsletter": {
                "name": "Newsletter",
                "category": "engagement",
                "blocks": ["header", "hero", "text", "divider", "columns", "social", "footer"]
            },
            "promotional": {
                "name": "Promotional",
                "category": "sales",
                "blocks": ["header", "hero", "countdown", "product", "button", "footer"]
            },
            "abandoned_cart": {
                "name": "Abandoned Cart",
                "category": "recovery",
                "blocks": ["header", "text", "product", "button", "testimonial", "footer"]
            },
            "event": {
                "name": "Event Invitation",
                "category": "events",
                "blocks": ["header", "hero", "text", "button", "divider", "footer"]
            }
        }
        
        # Design system
        self.design_system = {
            "colors": {
                "primary": "#007bff",
                "secondary": "#6c757d",
                "success": "#28a745",
                "danger": "#dc3545",
                "warning": "#ffc107",
                "info": "#17a2b8",
                "light": "#f8f9fa",
                "dark": "#343a40"
            },
            "fonts": {
                "heading": "Arial, sans-serif",
                "body": "Arial, sans-serif",
                "sizes": {
                    "h1": "32px",
                    "h2": "28px",
                    "h3": "24px",
                    "h4": "20px",
                    "body": "16px",
                    "small": "14px"
                }
            },
            "spacing": {
                "xs": "4px",
                "sm": "8px",
                "md": "16px",
                "lg": "24px",
                "xl": "32px"
            }
        }
    
    async def create_template(
        self,
        workspace_id: str,
        name: str,
        category: str,
        blocks: List[Dict[str, Any]] = None,
        design_settings: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Create a new email template."""
        template_id = str(uuid.uuid4())
        
        # Use default design system or custom settings
        design = self.design_system.copy()
        if design_settings:
            design.update(design_settings)
        
        # Initialize with default blocks if none provided
        if not blocks:
            blocks = self._get_default_blocks(category)
        
        template = {
            "id": template_id,
            "workspace_id": workspace_id,
            "name": name,
            "category": category,
            "blocks": blocks,
            "design": design,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "version": 1,
            "is_responsive": True,
            "preview_text": "",
            "subject_line": ""
        }
        
        # Generate HTML from blocks
        html = await self._blocks_to_html(blocks, design)
        template["html"] = html
        
        # Generate plain text version
        template["text"] = self._html_to_text(html)
        
        # Generate preview image
        template["preview_url"] = await self._generate_preview(html)
        
        return template
    
    async def update_block(
        self,
        template_id: str,
        block_id: str,
        content: Dict[str, Any],
        settings: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Update a specific block in the template."""
        # This would fetch template from database
        # For now, we'll simulate the update
        
        updated_block = {
            "id": block_id,
            "type": content.get("type"),
            "content": content,
            "settings": settings or {},
            "updated_at": datetime.now().isoformat()
        }
        
        # Regenerate HTML for the block
        block_html = await self._block_to_html(updated_block, self.design_system)
        
        return {
            "block": updated_block,
            "html": block_html,
            "preview_url": await self._generate_preview(block_html)
        }
    
    async def add_block(
        self,
        template_id: str,
        block_type: str,
        position: int,
        content: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Add a new block to the template."""
        block_id = str(uuid.uuid4())
        
        # Get default content for block type
        default_content = self.block_types[block_type]["default_content"].copy()
        if content:
            default_content.update(content)
        
        new_block = {
            "id": block_id,
            "type": block_type,
            "content": default_content,
            "settings": {},
            "created_at": datetime.now().isoformat()
        }
        
        # Generate HTML for the new block
        block_html = await self._block_to_html(new_block, self.design_system)
        
        return {
            "block": new_block,
            "html": block_html,
            "position": position
        }
    
    async def remove_block(
        self,
        template_id: str,
        block_id: str
    ) -> Dict[str, Any]:
        """Remove a block from the template."""
        return {
            "removed": True,
            "block_id": block_id,
            "template_id": template_id
        }
    
    async def reorder_blocks(
        self,
        template_id: str,
        block_order: List[str]
    ) -> Dict[str, Any]:
        """Reorder blocks in the template."""
        return {
            "template_id": template_id,
            "new_order": block_order,
            "updated_at": datetime.now().isoformat()
        }
    
    async def apply_ai_design(
        self,
        template_id: str,
        business_info: Dict[str, Any],
        campaign_goal: str
    ) -> Dict[str, Any]:
        """Apply AI-powered design suggestions."""
        # Get AI recommendations
        ai_suggestions = await self.ai_service.generate_email_content(
            business_profile=business_info,
            content_type="email_design",
            tone="professional",
            additional_params={
                "campaign_goal": campaign_goal,
                "design_preferences": business_info.get("brand_guidelines", {})
            }
        )
        
        # Parse AI suggestions
        design_updates = {
            "colors": {
                "primary": ai_suggestions.get("primary_color", "#007bff"),
                "secondary": ai_suggestions.get("secondary_color", "#6c757d")
            },
            "fonts": {
                "heading": ai_suggestions.get("heading_font", "Arial, sans-serif"),
                "body": ai_suggestions.get("body_font", "Arial, sans-serif")
            },
            "content_suggestions": ai_suggestions.get("content_improvements", []),
            "layout_recommendations": ai_suggestions.get("layout_tips", [])
        }
        
        return design_updates
    
    async def generate_responsive_version(
        self,
        template_id: str,
        target_devices: List[str] = ["mobile", "tablet", "desktop"]
    ) -> Dict[str, Any]:
        """Generate responsive versions of the template."""
        responsive_versions = {}
        
        for device in target_devices:
            if device == "mobile":
                breakpoint = "max-width: 480px"
                adjustments = {
                    "font_scale": 0.9,
                    "padding_scale": 0.8,
                    "column_stack": True,
                    "image_width": "100%"
                }
            elif device == "tablet":
                breakpoint = "max-width: 768px"
                adjustments = {
                    "font_scale": 0.95,
                    "padding_scale": 0.9,
                    "column_stack": False,
                    "image_width": "100%"
                }
            else:  # desktop
                breakpoint = "min-width: 769px"
                adjustments = {
                    "font_scale": 1.0,
                    "padding_scale": 1.0,
                    "column_stack": False,
                    "image_width": "auto"
                }
            
            responsive_versions[device] = {
                "breakpoint": breakpoint,
                "adjustments": adjustments,
                "css": self._generate_responsive_css(breakpoint, adjustments)
            }
        
        return {
            "template_id": template_id,
            "responsive_versions": responsive_versions,
            "css": self._combine_responsive_css(responsive_versions)
        }
    
    async def save_as_ghl_template(
        self,
        template_id: str,
        workspace_id: str,
        ghl_location_id: str,
        template_name: str
    ) -> Dict[str, Any]:
        """Save template to GoHighLevel."""
        # Get template data
        # For now, using mock data
        template_html = "<html>...</html>"  # Would get from database
        
        # Save to GHL
        ghl_template = await self.ghl_service.create_email_template(
            location_id=ghl_location_id,
            name=template_name,
            html=template_html,
            category="custom"
        )
        
        return {
            "ghl_template_id": ghl_template.get("id"),
            "sync_status": "completed",
            "synced_at": datetime.now().isoformat()
        }
    
    async def import_from_html(
        self,
        html_content: str,
        workspace_id: str,
        template_name: str
    ) -> Dict[str, Any]:
        """Import HTML email as editable template."""
        # Parse HTML into blocks
        blocks = self._parse_html_to_blocks(html_content)
        
        # Extract design system from HTML
        design = self._extract_design_from_html(html_content)
        
        # Create template
        template = await self.create_template(
            workspace_id=workspace_id,
            name=template_name,
            category="imported",
            blocks=blocks,
            design_settings=design
        )
        
        return template
    
    async def preview_template(
        self,
        template_id: str,
        preview_data: Dict[str, Any] = None,
        device: str = "desktop"
    ) -> Dict[str, Any]:
        """Generate template preview with sample data."""
        # Get template (would fetch from database)
        template_html = "<html>...</html>"  # Mock
        
        # Apply preview data (merge tags)
        if preview_data:
            for key, value in preview_data.items():
                template_html = template_html.replace(f"{{{{{key}}}}}", str(value))
        
        # Apply device-specific styling
        if device != "desktop":
            template_html = self._apply_device_preview(template_html, device)
        
        # Generate preview image
        preview_url = await self._generate_preview(template_html)
        
        return {
            "html": template_html,
            "preview_url": preview_url,
            "device": device,
            "merge_tags_used": list(preview_data.keys()) if preview_data else []
        }
    
    # Helper methods
    
    def _get_default_blocks(self, category: str) -> List[Dict[str, Any]]:
        """Get default blocks for a category."""
        if category in self.templates:
            block_types = self.templates[category]["blocks"]
            blocks = []
            for block_type in block_types:
                blocks.append({
                    "id": str(uuid.uuid4()),
                    "type": block_type,
                    "content": self.block_types[block_type]["default_content"].copy(),
                    "settings": {}
                })
            return blocks
        
        # Default minimal template
        return [
            {
                "id": str(uuid.uuid4()),
                "type": "header",
                "content": self.block_types["header"]["default_content"].copy(),
                "settings": {}
            },
            {
                "id": str(uuid.uuid4()),
                "type": "text",
                "content": self.block_types["text"]["default_content"].copy(),
                "settings": {}
            },
            {
                "id": str(uuid.uuid4()),
                "type": "footer",
                "content": self.block_types["footer"]["default_content"].copy(),
                "settings": {}
            }
        ]
    
    async def _blocks_to_html(
        self,
        blocks: List[Dict[str, Any]],
        design: Dict[str, Any]
    ) -> str:
        """Convert blocks to HTML email template."""
        html_parts = [self._get_email_header(design)]
        
        for block in blocks:
            block_html = await self._block_to_html(block, design)
            html_parts.append(block_html)
        
        html_parts.append(self._get_email_footer())
        
        return "\n".join(html_parts)
    
    async def _block_to_html(
        self,
        block: Dict[str, Any],
        design: Dict[str, Any]
    ) -> str:
        """Convert a single block to HTML."""
        block_type = block["type"]
        content = block["content"]
        settings = block.get("settings", {})
        
        # Generate HTML based on block type
        if block_type == "header":
            return self._generate_header_html(content, design, settings)
        elif block_type == "hero":
            return self._generate_hero_html(content, design, settings)
        elif block_type == "text":
            return self._generate_text_html(content, design, settings)
        elif block_type == "button":
            return self._generate_button_html(content, design, settings)
        elif block_type == "columns":
            return self._generate_columns_html(content, design, settings)
        elif block_type == "product":
            return self._generate_product_html(content, design, settings)
        elif block_type == "footer":
            return self._generate_footer_html(content, design, settings)
        # Add more block types as needed
        else:
            return f"<!-- {block_type} block not implemented -->"
    
    def _get_email_header(self, design: Dict[str, Any]) -> str:
        """Get email HTML header."""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Email Template</title>
    <!--[if mso]>
    <noscript>
        <xml>
            <o:OfficeDocumentSettings>
                <o:PixelsPerInch>96</o:PixelsPerInch>
            </o:OfficeDocumentSettings>
        </xml>
    </noscript>
    <![endif]-->
    <style>
        body {{
            margin: 0;
            padding: 0;
            font-family: {design['fonts']['body']};
            font-size: {design['fonts']['sizes']['body']};
            line-height: 1.6;
            color: {design['colors']['dark']};
            background-color: #f4f4f4;
        }}
        .email-container {{
            max-width: 600px;
            margin: 0 auto;
            background-color: #ffffff;
        }}
        @media only screen and (max-width: 600px) {{
            .email-container {{
                width: 100% !important;
            }}
        }}
    </style>
</head>
<body>
    <div class="email-container">"""
    
    def _get_email_footer(self) -> str:
        """Get email HTML footer."""
        return """    </div>
</body>
</html>"""
    
    def _generate_header_html(
        self,
        content: Dict[str, Any],
        design: Dict[str, Any],
        settings: Dict[str, Any]
    ) -> str:
        """Generate header block HTML."""
        html = '<table width="100%" cellpadding="0" cellspacing="0" border="0">'
        html += '<tr><td style="padding: 20px; text-align: center;">'
        
        if content.get("logo"):
            html += '<img src="{{company.logo}}" alt="{{company.name}}" style="max-width: 200px; height: auto;">'
        
        if content.get("menu"):
            html += '<div style="margin-top: 10px;">'
            html += '<a href="#" style="margin: 0 10px; color: ' + design['colors']['primary'] + ';">Home</a>'
            html += '<a href="#" style="margin: 0 10px; color: ' + design['colors']['primary'] + ';">Products</a>'
            html += '<a href="#" style="margin: 0 10px; color: ' + design['colors']['primary'] + ';">Contact</a>'
            html += '</div>'
        
        html += '</td></tr></table>'
        return html
    
    def _generate_hero_html(
        self,
        content: Dict[str, Any],
        design: Dict[str, Any],
        settings: Dict[str, Any]
    ) -> str:
        """Generate hero block HTML."""
        html = '<table width="100%" cellpadding="0" cellspacing="0" border="0">'
        html += '<tr><td style="padding: 0;">'
        
        if content.get("image") != "placeholder":
            html += f'<img src="{content["image"]}" alt="" style="width: 100%; height: auto; display: block;">'
        else:
            html += '<div style="background-color: #f0f0f0; height: 300px; text-align: center; line-height: 300px;">Hero Image</div>'
        
        html += f'<div style="padding: 40px 20px; text-align: center;">'
        html += f'<h1 style="margin: 0 0 10px 0; font-size: {design["fonts"]["sizes"]["h1"]}; color: {design["colors"]["dark"]};">{content["headline"]}</h1>'
        html += f'<p style="margin: 0 0 20px 0; color: {design["colors"]["secondary"]};">{content["subheadline"]}</p>'
        
        if content.get("cta_button"):
            html += self._generate_button_html(
                {"text": content["cta_button"], "url": "#"},
                design,
                {}
            )
        
        html += '</div></td></tr></table>'
        return html
    
    def _generate_text_html(
        self,
        content: Dict[str, Any],
        design: Dict[str, Any],
        settings: Dict[str, Any]
    ) -> str:
        """Generate text block HTML."""
        padding = settings.get("padding", "20px")
        alignment = settings.get("alignment", "left")
        
        return f'''<table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr>
                <td style="padding: {padding}; text-align: {alignment};">
                    {content["content"]}
                </td>
            </tr>
        </table>'''
    
    def _generate_button_html(
        self,
        content: Dict[str, Any],
        design: Dict[str, Any],
        settings: Dict[str, Any]
    ) -> str:
        """Generate button HTML."""
        style = content.get("style", "primary")
        bg_color = design["colors"].get(style, design["colors"]["primary"])
        text_color = "#ffffff" if style != "light" else design["colors"]["dark"]
        
        return f'''<table cellpadding="0" cellspacing="0" border="0" style="margin: 0 auto;">
            <tr>
                <td style="border-radius: 4px; background-color: {bg_color};">
                    <a href="{content["url"]}" style="display: inline-block; padding: 12px 24px; color: {text_color}; text-decoration: none; border-radius: 4px;">
                        {content["text"]}
                    </a>
                </td>
            </tr>
        </table>'''
    
    def _generate_columns_html(
        self,
        content: Dict[str, Any],
        design: Dict[str, Any],
        settings: Dict[str, Any]
    ) -> str:
        """Generate columns HTML."""
        num_columns = content.get("columns", 2)
        gap = content.get("gap", "20px")
        
        html = '<table width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
        
        width_percent = 100 / num_columns
        for i in range(num_columns):
            html += f'<td width="{width_percent}%" valign="top" style="padding: 0 {gap};">'
            html += '<div>Column content</div>'
            html += '</td>'
        
        html += '</tr></table>'
        return html
    
    def _generate_product_html(
        self,
        content: Dict[str, Any],
        design: Dict[str, Any],
        settings: Dict[str, Any]
    ) -> str:
        """Generate product card HTML."""
        html = '<table width="100%" cellpadding="0" cellspacing="0" border="0">'
        html += '<tr><td style="padding: 20px;">'
        html += '<table width="100%" cellpadding="0" cellspacing="0" border="0" style="border: 1px solid #e0e0e0; border-radius: 8px;">'
        
        # Product image
        html += '<tr><td style="padding: 0;">'
        if content.get("image") != "placeholder":
            html += f'<img src="{content["image"]}" alt="{content["name"]}" style="width: 100%; height: auto; border-radius: 8px 8px 0 0;">'
        else:
            html += '<div style="background-color: #f0f0f0; height: 200px; text-align: center; line-height: 200px; border-radius: 8px 8px 0 0;">Product Image</div>'
        html += '</td></tr>'
        
        # Product details
        html += '<tr><td style="padding: 20px;">'
        html += f'<h3 style="margin: 0 0 10px 0;">{content["name"]}</h3>'
        html += f'<p style="margin: 0 0 10px 0; font-size: 24px; color: {design["colors"]["primary"]}; font-weight: bold;">{content["price"]}</p>'
        html += f'<p style="margin: 0 0 20px 0; color: {design["colors"]["secondary"]};">{content["description"]}</p>'
        html += self._generate_button_html(
            {"text": content["cta"], "url": "#"},
            design,
            {}
        )
        html += '</td></tr>'
        
        html += '</table></td></tr></table>'
        return html
    
    def _generate_footer_html(
        self,
        content: Dict[str, Any],
        design: Dict[str, Any],
        settings: Dict[str, Any]
    ) -> str:
        """Generate footer HTML."""
        html = '<table width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color: #f8f9fa;">'
        html += '<tr><td style="padding: 40px 20px; text-align: center;">'
        
        if content.get("company_info"):
            html += '<p style="margin: 0 0 10px 0;">{{company.name}}</p>'
        
        if content.get("address"):
            html += '<p style="margin: 0 0 10px 0; font-size: 14px; color: #6c757d;">{{company.address}}</p>'
        
        if content.get("unsubscribe"):
            html += '<p style="margin: 20px 0 0 0; font-size: 12px; color: #6c757d;">'
            html += 'You received this email because you signed up for our newsletter. '
            html += '<a href="{{unsubscribe_url}}" style="color: #6c757d;">Unsubscribe</a>'
            html += '</p>'
        
        html += '</td></tr></table>'
        return html
    
    def _html_to_text(self, html: str) -> str:
        """Convert HTML to plain text."""
        soup = BeautifulSoup(html, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.extract()
        
        # Get text
        text = soup.get_text()
        
        # Break into lines and remove leading/trailing space
        lines = (line.strip() for line in text.splitlines())
        
        # Break multi-headlines into a line each
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        
        # Drop blank lines
        text = '\n'.join(chunk for chunk in chunks if chunk)
        
        return text
    
    def _parse_html_to_blocks(self, html: str) -> List[Dict[str, Any]]:
        """Parse HTML into editable blocks."""
        soup = BeautifulSoup(html, 'html.parser')
        blocks = []
        
        # Simple parsing logic - would be more sophisticated in production
        # Look for common patterns
        
        # Header
        header = soup.find('header') or soup.find('div', class_='header')
        if header:
            blocks.append({
                "id": str(uuid.uuid4()),
                "type": "header",
                "content": {
                    "logo": bool(header.find('img')),
                    "menu": bool(header.find('nav')),
                    "social_links": False
                },
                "settings": {}
            })
        
        # Hero sections
        hero = soup.find('section', class_='hero') or soup.find('div', class_='hero')
        if hero:
            blocks.append({
                "id": str(uuid.uuid4()),
                "type": "hero",
                "content": {
                    "image": hero.find('img')['src'] if hero.find('img') else "placeholder",
                    "headline": hero.find('h1').text if hero.find('h1') else "Headline",
                    "subheadline": hero.find('p').text if hero.find('p') else "Subheadline",
                    "cta_button": hero.find('a', class_='btn').text if hero.find('a', class_='btn') else ""
                },
                "settings": {}
            })
        
        # Text blocks
        for p in soup.find_all('p'):
            if p.parent.name not in ['header', 'footer'] and len(p.text.strip()) > 50:
                blocks.append({
                    "id": str(uuid.uuid4()),
                    "type": "text",
                    "content": {
                        "content": str(p)
                    },
                    "settings": {}
                })
        
        # Footer
        footer = soup.find('footer') or soup.find('div', class_='footer')
        if footer:
            blocks.append({
                "id": str(uuid.uuid4()),
                "type": "footer",
                "content": {
                    "company_info": True,
                    "unsubscribe": bool(footer.find(text=re.compile('unsubscribe', re.I))),
                    "address": bool(footer.find(text=re.compile('address|street', re.I)))
                },
                "settings": {}
            })
        
        return blocks
    
    def _extract_design_from_html(self, html: str) -> Dict[str, Any]:
        """Extract design system from HTML."""
        soup = BeautifulSoup(html, 'html.parser')
        design = self.design_system.copy()
        
        # Try to extract colors from inline styles
        style_tags = soup.find_all('style')
        for style in style_tags:
            css_text = style.string
            if css_text:
                # Simple regex to find color values
                colors = re.findall(r'color:\s*(#[0-9a-fA-F]{6}|rgb\([^)]+\))', css_text)
                if colors:
                    design['colors']['primary'] = colors[0]
        
        return design
    
    async def _generate_preview(self, html: str) -> str:
        """Generate preview image of email template."""
        # In production, this would use a headless browser or service
        # For now, return a placeholder
        return f"data:image/png;base64,{self._create_placeholder_image()}"
    
    def _create_placeholder_image(self) -> str:
        """Create a placeholder preview image."""
        img = Image.new('RGB', (600, 800), color='white')
        draw = ImageDraw.Draw(img)
        
        # Draw placeholder content
        draw.rectangle([0, 0, 600, 100], fill='#f0f0f0')
        draw.text((300, 50), "Email Preview", fill='black', anchor='mm')
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        return base64.b64encode(buffer.getvalue()).decode()
    
    def _generate_responsive_css(
        self,
        breakpoint: str,
        adjustments: Dict[str, Any]
    ) -> str:
        """Generate responsive CSS rules."""
        css = f"@media ({breakpoint}) {{\n"
        
        if adjustments['font_scale'] != 1.0:
            css += f"  body {{ font-size: {adjustments['font_scale']}em !important; }}\n"
        
        if adjustments['column_stack']:
            css += "  .column { width: 100% !important; display: block !important; }\n"
        
        if adjustments['image_width'] == "100%":
            css += "  img { width: 100% !important; height: auto !important; }\n"
        
        css += "}\n"
        return css
    
    def _combine_responsive_css(
        self,
        responsive_versions: Dict[str, Dict[str, Any]]
    ) -> str:
        """Combine all responsive CSS rules."""
        combined = ""
        for device, version in responsive_versions.items():
            combined += version['css'] + "\n"
        return combined
    
    def _apply_device_preview(self, html: str, device: str) -> str:
        """Apply device-specific styling for preview."""
        if device == "mobile":
            viewport = '<meta name="viewport" content="width=320, initial-scale=1">'
        elif device == "tablet":
            viewport = '<meta name="viewport" content="width=768, initial-scale=1">'
        else:
            viewport = '<meta name="viewport" content="width=1200, initial-scale=1">'
        
        # Replace viewport meta tag
        html = re.sub(
            r'<meta name="viewport"[^>]*>',
            viewport,
            html
        )
        
        return html