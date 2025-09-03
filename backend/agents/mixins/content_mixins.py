"""Content Mixins - Specialized capabilities for content creation and management

This module provides mixins for content-related functionality, eliminating duplication
across content agents while maintaining specialized features for different content types.

Key Features:
- Content generation and optimization
- SEO content creation
- Social media content management
- Email marketing content
- Video script generation
- Blog writing capabilities
"""

import asyncio
import json
import logging
import re
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional, Protocol, Union
from enum import Enum
from abc import ABC, abstractmethod

# Optional dependencies with fallbacks
try:
    from loguru import logger
except ImportError:
    logger = logging.getLogger(__name__)

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    openai = None


class ContentType(Enum):
    """Types of content that can be generated."""
    BLOG_POST = "blog_post"
    SOCIAL_MEDIA = "social_media"
    EMAIL = "email"
    VIDEO_SCRIPT = "video_script"
    AD_COPY = "ad_copy"
    PRODUCT_DESCRIPTION = "product_description"
    LANDING_PAGE = "landing_page"
    SEO_CONTENT = "seo_content"
    PRESS_RELEASE = "press_release"
    NEWSLETTER = "newsletter"


class ContentTone(Enum):
    """Tone variations for content."""
    PROFESSIONAL = "professional"
    CASUAL = "casual"
    FRIENDLY = "friendly"
    AUTHORITATIVE = "authoritative"
    CONVERSATIONAL = "conversational"
    URGENT = "urgent"
    EDUCATIONAL = "educational"
    ENTERTAINING = "entertaining"
    INSPIRATIONAL = "inspirational"
    TECHNICAL = "technical"


class ContentLength(Enum):
    """Standard content lengths."""
    SHORT = "short"  # < 300 words
    MEDIUM = "medium"  # 300-800 words
    LONG = "long"  # 800-2000 words
    EXTENDED = "extended"  # > 2000 words


class ContentGenerationMixin:
    """Mixin for AI-powered content generation capabilities."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.content_templates = self._load_content_templates()
        self.supported_languages = ["en", "es", "fr", "de", "it", "pt"]
        self.content_quality_checks = True
    
    async def generate_content(
        self,
        content_type: ContentType,
        topic: str,
        target_audience: Dict[str, Any],
        brand_guidelines: Dict[str, Any],
        tone: ContentTone = ContentTone.PROFESSIONAL,
        length: ContentLength = ContentLength.MEDIUM,
        keywords: Optional[List[str]] = None,
        custom_instructions: Optional[str] = None,
        language: str = "en",
    ) -> Dict[str, Any]:
        """Generate content based on specifications."""
        start_time = datetime.now(UTC)
        
        try:
            # Prepare generation context
            context = self._prepare_generation_context(
                content_type, topic, target_audience, brand_guidelines,
                tone, length, keywords, custom_instructions, language
            )
            
            # Generate content using appropriate method
            if OPENAI_AVAILABLE and hasattr(self, 'llm'):
                content = await self._generate_with_llm(context)
            else:
                content = self._generate_with_templates(context)
            
            # Post-process and validate content
            processed_content = self._post_process_content(content, context)
            
            # Quality checks
            quality_score = self._assess_content_quality(processed_content, context)
            
            generation_time = (datetime.now(UTC) - start_time).total_seconds()
            
            return {
                "success": True,
                "content": processed_content,
                "metadata": {
                    "content_type": content_type.value,
                    "topic": topic,
                    "tone": tone.value,
                    "length": length.value,
                    "language": language,
                    "word_count": len(processed_content.get("body", "").split()),
                    "quality_score": quality_score,
                    "generation_time": generation_time,
                    "keywords_used": keywords or [],
                },
                "recommendations": self._generate_content_recommendations(
                    processed_content, quality_score
                ),
            }
            
        except Exception as e:
            logger.error(f"Content generation failed: {e}")
            return {
                "success": False,
                "error": f"Content generation failed: {str(e)}",
                "content_type": content_type.value,
                "topic": topic,
            }
    
    def _prepare_generation_context(
        self,
        content_type: ContentType,
        topic: str,
        target_audience: Dict[str, Any],
        brand_guidelines: Dict[str, Any],
        tone: ContentTone,
        length: ContentLength,
        keywords: Optional[List[str]],
        custom_instructions: Optional[str],
        language: str,
    ) -> Dict[str, Any]:
        """Prepare context for content generation."""
        # Word count targets
        word_counts = {
            ContentLength.SHORT: {"min": 100, "max": 300, "target": 200},
            ContentLength.MEDIUM: {"min": 300, "max": 800, "target": 550},
            ContentLength.LONG: {"min": 800, "max": 2000, "target": 1200},
            ContentLength.EXTENDED: {"min": 2000, "max": 5000, "target": 3000},
        }
        
        return {
            "content_type": content_type,
            "topic": topic,
            "target_audience": target_audience,
            "brand_guidelines": brand_guidelines,
            "tone": tone,
            "length": length,
            "word_count": word_counts[length],
            "keywords": keywords or [],
            "custom_instructions": custom_instructions,
            "language": language,
            "generation_timestamp": datetime.now(UTC).isoformat(),
        }
    
    async def _generate_with_llm(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate content using LLM (OpenAI/Anthropic)."""
        if not hasattr(self, 'llm') or not self.llm:
            raise ValueError("LLM not available for content generation")
        
        # Create prompt based on content type
        prompt = self._create_generation_prompt(context)
        
        try:
            from langchain_core.messages import HumanMessage
            
            response = await self.llm.ainvoke([HumanMessage(content=prompt)])
            
            # Parse structured response
            content = self._parse_llm_response(response.content, context["content_type"])
            
            return content
            
        except Exception as e:
            logger.error(f"LLM content generation failed: {e}")
            # Fallback to template generation
            return self._generate_with_templates(context)
    
    def _create_generation_prompt(self, context: Dict[str, Any]) -> str:
        """Create generation prompt based on content type and context."""
        content_type = context["content_type"]
        topic = context["topic"]
        tone = context["tone"].value
        target_audience = context["target_audience"]
        brand_guidelines = context["brand_guidelines"]
        keywords = context["keywords"]
        word_count = context["word_count"]["target"]
        
        # Base prompt structure
        prompt_parts = [
            f"Create {content_type.value.replace('_', ' ')} content about: {topic}",
            f"Target word count: {word_count} words",
            f"Tone: {tone}",
        ]
        
        # Add audience context
        if target_audience:
            audience_desc = self._describe_target_audience(target_audience)
            prompt_parts.append(f"Target audience: {audience_desc}")
        
        # Add brand guidelines
        if brand_guidelines:
            brand_desc = self._describe_brand_guidelines(brand_guidelines)
            prompt_parts.append(f"Brand guidelines: {brand_desc}")
        
        # Add keywords
        if keywords:
            prompt_parts.append(f"Include these keywords naturally: {', '.join(keywords)}")
        
        # Add content-specific requirements
        content_requirements = self._get_content_type_requirements(content_type)
        if content_requirements:
            prompt_parts.append(f"Requirements: {content_requirements}")
        
        # Add custom instructions
        if context.get("custom_instructions"):
            prompt_parts.append(f"Additional instructions: {context['custom_instructions']}")
        
        # Format requirements
        prompt_parts.append(
            "Please provide the response in JSON format with the following structure:"
        )
        
        json_structure = self._get_json_structure_for_content_type(content_type)
        prompt_parts.append(json.dumps(json_structure, indent=2))
        
        return "\n\n".join(prompt_parts)
    
    def _describe_target_audience(self, audience: Dict[str, Any]) -> str:
        """Create audience description for prompt."""
        parts = []
        
        if audience.get("demographics"):
            demo = audience["demographics"]
            if demo.get("age_range"):
                parts.append(f"Ages {demo['age_range']['min']}-{demo['age_range']['max']}")
            if demo.get("gender"):
                parts.append(f"Gender: {demo['gender']}")
        
        if audience.get("interests"):
            parts.append(f"Interests: {', '.join(audience['interests'][:3])}")
        
        if audience.get("pain_points"):
            parts.append(f"Pain points: {', '.join(audience['pain_points'][:2])}")
        
        if audience.get("goals"):
            parts.append(f"Goals: {', '.join(audience['goals'][:2])}")
        
        return "; ".join(parts) if parts else "General audience"
    
    def _describe_brand_guidelines(self, guidelines: Dict[str, Any]) -> str:
        """Create brand guidelines description for prompt."""
        parts = []
        
        if guidelines.get("brand_name"):
            parts.append(f"Brand: {guidelines['brand_name']}")
        
        if guidelines.get("brand_voice"):
            parts.append(f"Voice: {guidelines['brand_voice']}")
        
        if guidelines.get("key_messages"):
            parts.append(f"Key messages: {', '.join(guidelines['key_messages'][:2])}")
        
        if guidelines.get("values"):
            parts.append(f"Values: {', '.join(guidelines['values'][:2])}")
        
        if guidelines.get("avoid"):
            parts.append(f"Avoid: {', '.join(guidelines['avoid'][:2])}")
        
        return "; ".join(parts) if parts else "Standard professional brand"
    
    def _get_content_type_requirements(self, content_type: ContentType) -> str:
        """Get specific requirements for content type."""
        requirements = {
            ContentType.BLOG_POST: "Include engaging headline, introduction, main sections with subheadings, conclusion with call-to-action",
            ContentType.SOCIAL_MEDIA: "Engaging, shareable, include relevant hashtags, conversational tone",
            ContentType.EMAIL: "Compelling subject line, personalized greeting, clear value proposition, strong call-to-action",
            ContentType.VIDEO_SCRIPT: "Hook in first 5 seconds, clear structure, engaging dialogue, visual cues",
            ContentType.AD_COPY: "Attention-grabbing headline, benefits-focused, clear call-to-action, urgency if appropriate",
            ContentType.PRODUCT_DESCRIPTION: "Feature highlights, benefits, technical specifications, buying motivation",
            ContentType.LANDING_PAGE: "Compelling headline, value proposition, features/benefits, testimonials, CTA",
            ContentType.SEO_CONTENT: "Natural keyword integration, proper heading structure, meta description, readability",
            ContentType.PRESS_RELEASE: "Newsworthy angle, compelling headline, who/what/when/where/why, quotes",
            ContentType.NEWSLETTER: "Personal greeting, valuable content sections, clear CTAs, unsubscribe info",
        }
        
        return requirements.get(content_type, "High-quality, engaging, professional content")
    
    def _get_json_structure_for_content_type(self, content_type: ContentType) -> Dict[str, Any]:
        """Get JSON response structure for content type."""
        base_structure = {
            "title": "Content title/headline",
            "body": "Main content body",
            "meta_description": "SEO meta description",
            "tags": ["relevant", "tags"],
            "call_to_action": "Primary CTA text",
        }
        
        if content_type == ContentType.EMAIL:
            base_structure.update({
                "subject_line": "Email subject line",
                "preview_text": "Email preview text",
                "greeting": "Personalized greeting",
            })
        elif content_type == ContentType.SOCIAL_MEDIA:
            base_structure.update({
                "caption": "Social media caption",
                "hashtags": ["#relevant", "#hashtags"],
                "image_suggestion": "Suggested image/visual",
            })
        elif content_type == ContentType.VIDEO_SCRIPT:
            base_structure.update({
                "hook": "Opening hook (0-5 seconds)",
                "script_sections": [
                    {"timestamp": "0:00-0:15", "content": "Section content", "visual_notes": "Visual cues"}
                ],
                "outro": "Closing and CTA",
            })
        elif content_type == ContentType.BLOG_POST:
            base_structure.update({
                "introduction": "Engaging introduction",
                "sections": [
                    {"heading": "Section heading", "content": "Section content"}
                ],
                "conclusion": "Conclusion with CTA",
            })
        
        return base_structure
    
    def _parse_llm_response(self, response: str, content_type: ContentType) -> Dict[str, Any]:
        """Parse LLM response into structured format."""
        try:
            # Try to extract JSON from response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            else:
                # Fallback: structure the raw response
                return self._structure_raw_response(response, content_type)
                
        except json.JSONDecodeError:
            return self._structure_raw_response(response, content_type)
    
    def _structure_raw_response(self, response: str, content_type: ContentType) -> Dict[str, Any]:
        """Structure raw text response into appropriate format."""
        lines = response.strip().split('\n')
        
        # Basic structure for any content type
        structured = {
            "title": lines[0] if lines else "Generated Content",
            "body": '\n'.join(lines[1:]) if len(lines) > 1 else response,
            "meta_description": f"Learn about {lines[0][:50]}..." if lines else "",
            "tags": self._extract_tags_from_content(response),
            "call_to_action": "Learn More",
        }
        
        return structured
    
    def _extract_tags_from_content(self, content: str) -> List[str]:
        """Extract relevant tags from content."""
        # Simple keyword extraction (can be enhanced with NLP)
        words = re.findall(r'\b[a-zA-Z]{4,}\b', content.lower())
        
        # Common marketing/business terms that make good tags
        relevant_terms = [
            "marketing", "business", "strategy", "growth", "success",
            "innovation", "technology", "digital", "social", "content",
            "customer", "brand", "sales", "revenue", "optimization"
        ]
        
        tags = [word for word in set(words) if word in relevant_terms]
        return tags[:5]  # Limit to 5 tags
    
    def _generate_with_templates(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate content using templates as fallback."""
        content_type = context["content_type"]
        topic = context["topic"]
        tone = context["tone"]
        
        # Get template for content type
        template = self.content_templates.get(content_type.value, {})
        
        if not template:
            # Basic fallback content
            return {
                "title": f"About {topic}",
                "body": f"This content discusses {topic} and provides valuable insights for our audience.",
                "meta_description": f"Learn about {topic} and discover key insights.",
                "tags": [topic.lower()],
                "call_to_action": "Learn More",
            }
        
        # Fill template with context
        filled_content = self._fill_template(template, context)
        
        return filled_content
    
    def _fill_template(self, template: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Fill template with contextual information."""
        filled = {}
        
        for key, template_value in template.items():
            if isinstance(template_value, str):
                # Replace placeholders
                filled_value = template_value.format(
                    topic=context["topic"],
                    brand_name=context["brand_guidelines"].get("brand_name", "Our Company"),
                    tone=context["tone"].value,
                )
                filled[key] = filled_value
            else:
                filled[key] = template_value
        
        return filled
    
    def _load_content_templates(self) -> Dict[str, Dict[str, Any]]:
        """Load content templates for different types."""
        return {
            "blog_post": {
                "title": "The Complete Guide to {topic}",
                "body": "In today's competitive landscape, understanding {topic} is crucial for success. This comprehensive guide explores the key aspects of {topic} and provides actionable insights for implementation.",
                "meta_description": "Discover everything you need to know about {topic} with our comprehensive guide.",
                "tags": ["{topic}", "guide", "business"],
                "call_to_action": "Start implementing these {topic} strategies today",
            },
            "social_media": {
                "title": "🚀 Master {topic} Today!",
                "caption": "Ready to level up your {topic} game? Here's what you need to know...",
                "body": "Transform your approach to {topic} with these proven strategies.",
                "hashtags": ["#{topic}", "#business", "#success", "#growth"],
                "call_to_action": "Double-tap if you're ready to implement!",
            },
            "email": {
                "subject_line": "Your {topic} Success Starts Here",
                "greeting": "Hi there!",
                "body": "I wanted to share some insights about {topic} that could make a real difference for you.",
                "call_to_action": "Get started with {topic} today",
            },
            "ad_copy": {
                "title": "Revolutionary {topic} Solution",
                "body": "Discover the {topic} approach that's helping businesses achieve breakthrough results.",
                "call_to_action": "Learn More About {topic}",
            },
        }
    
    def _post_process_content(self, content: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Post-process generated content for quality and consistency."""
        processed = content.copy()
        
        # Ensure minimum quality standards
        if "title" not in processed or not processed["title"]:
            processed["title"] = f"About {context['topic']}"
        
        if "body" not in processed or not processed["body"]:
            processed["body"] = f"This content explores {context['topic']} and provides valuable insights."
        
        # Add missing meta description
        if "meta_description" not in processed:
            title = processed["title"][:50]
            processed["meta_description"] = f"{title}... Learn more about this topic."
        
        # Ensure tags exist
        if "tags" not in processed or not processed["tags"]:
            processed["tags"] = [context["topic"].lower()]
        
        # Add call-to-action if missing
        if "call_to_action" not in processed:
            processed["call_to_action"] = "Learn More"
        
        # Word count validation
        body_word_count = len(processed["body"].split())
        target_range = context["word_count"]
        
        if body_word_count < target_range["min"]:
            # Content too short - add padding
            processed["body"] = self._expand_content(processed["body"], target_range["min"])
        elif body_word_count > target_range["max"]:
            # Content too long - trim
            processed["body"] = self._trim_content(processed["body"], target_range["max"])
        
        return processed
    
    def _expand_content(self, content: str, target_words: int) -> str:
        """Expand content to meet minimum word count."""
        current_words = len(content.split())
        words_needed = target_words - current_words
        
        if words_needed <= 0:
            return content
        
        # Simple expansion by adding explanatory sentences
        expansion_phrases = [
            "This approach has been proven effective across various industries.",
            "Many businesses have seen significant improvements by implementing these strategies.",
            "The key to success lies in consistent application and continuous optimization.",
            "Understanding these principles will help you make informed decisions.",
            "Expert insights suggest that this methodology delivers sustainable results.",
        ]
        
        expanded = content
        for phrase in expansion_phrases:
            if len(expanded.split()) >= target_words:
                break
            expanded += f" {phrase}"
        
        return expanded
    
    def _trim_content(self, content: str, max_words: int) -> str:
        """Trim content to stay within word limit."""
        words = content.split()
        if len(words) <= max_words:
            return content
        
        # Trim to max words and ensure proper ending
        trimmed_words = words[:max_words]
        trimmed_content = ' '.join(trimmed_words)
        
        # Ensure proper sentence ending
        if not trimmed_content.endswith('.'):
            last_period = trimmed_content.rfind('.')
            if last_period > len(trimmed_content) * 0.8:  # If period is in last 20%
                trimmed_content = trimmed_content[:last_period + 1]
            else:
                trimmed_content += "..."
        
        return trimmed_content
    
    def _assess_content_quality(self, content: Dict[str, Any], context: Dict[str, Any]) -> float:
        """Assess content quality with scoring system."""
        score = 0.0
        max_score = 100.0
        
        # Title quality (20 points)
        title = content.get("title", "")
        if title:
            score += 10  # Has title
            if len(title.split()) >= 4:
                score += 5  # Descriptive title
            if context["topic"].lower() in title.lower():
                score += 5  # Relevant title
        
        # Content length (20 points)
        body = content.get("body", "")
        word_count = len(body.split())
        target_range = context["word_count"]
        
        if target_range["min"] <= word_count <= target_range["max"]:
            score += 20  # Perfect length
        elif word_count >= target_range["min"] * 0.8:
            score += 15  # Acceptable length
        elif word_count >= target_range["min"] * 0.5:
            score += 10  # Short but usable
        
        # Keyword usage (15 points)
        keywords = context.get("keywords", [])
        if keywords:
            keyword_usage = sum(
                1 for keyword in keywords 
                if keyword.lower() in body.lower()
            )
            score += min(15, (keyword_usage / len(keywords)) * 15)
        else:
            score += 10  # No keywords required
        
        # Structure quality (15 points)
        if "sections" in content or len(body.split('\n')) > 1:
            score += 10  # Has structure
        if "introduction" in content or "conclusion" in content:
            score += 5  # Has intro/conclusion
        
        # Meta elements (15 points)
        if content.get("meta_description"):
            score += 5
        if content.get("tags"):
            score += 5
        if content.get("call_to_action"):
            score += 5
        
        # Readability (15 points)
        readability_score = self._calculate_readability(body)
        score += readability_score * 15
        
        return min(1.0, score / max_score)
    
    def _calculate_readability(self, text: str) -> float:
        """Calculate basic readability score (simplified)."""
        if not text:
            return 0.0
        
        sentences = text.split('.')
        words = text.split()
        
        if not sentences or not words:
            return 0.0
        
        avg_sentence_length = len(words) / len(sentences)
        avg_word_length = sum(len(word) for word in words) / len(words)
        
        # Ideal ranges: 15-20 words per sentence, 4-5 chars per word
        sentence_score = max(0, 1 - abs(avg_sentence_length - 17.5) / 17.5)
        word_score = max(0, 1 - abs(avg_word_length - 4.5) / 4.5)
        
        return (sentence_score + word_score) / 2
    
    def _generate_content_recommendations(
        self, content: Dict[str, Any], quality_score: float
    ) -> List[str]:
        """Generate recommendations for content improvement."""
        recommendations = []
        
        if quality_score < 0.6:
            recommendations.append("Consider regenerating content with more specific instructions")
        
        if quality_score < 0.8:
            body = content.get("body", "")
            word_count = len(body.split())
            
            if word_count < 200:
                recommendations.append("Expand content with more detailed information")
            
            if not content.get("meta_description"):
                recommendations.append("Add meta description for SEO optimization")
            
            if not content.get("tags") or len(content.get("tags", [])) < 3:
                recommendations.append("Add more relevant tags for better categorization")
        
        if quality_score > 0.8:
            recommendations.append("Excellent content quality - ready for publication")
        
        return recommendations[:3]  # Limit to top 3 recommendations


class SEOContentMixin:
    """Mixin for SEO-optimized content creation capabilities."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.seo_best_practices = self._load_seo_guidelines()
    
    def optimize_content_for_seo(
        self,
        content: Dict[str, Any],
        primary_keyword: str,
        secondary_keywords: Optional[List[str]] = None,
        target_audience: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Optimize existing content for SEO."""
        secondary_keywords = secondary_keywords or []
        
        optimized = content.copy()
        
        # Optimize title
        optimized["title"] = self._optimize_title_for_seo(
            content.get("title", ""), primary_keyword
        )
        
        # Optimize body content
        optimized["body"] = self._optimize_body_for_seo(
            content.get("body", ""), primary_keyword, secondary_keywords
        )
        
        # Generate SEO meta elements
        optimized["meta_description"] = self._generate_meta_description(
            primary_keyword, content.get("body", "")
        )
        
        # Add structured data
        optimized["structured_data"] = self._generate_structured_data(
            optimized, primary_keyword
        )
        
        # Generate SEO-friendly URL slug
        optimized["url_slug"] = self._generate_url_slug(
            optimized["title"], primary_keyword
        )
        
        # SEO analysis
        seo_analysis = self._analyze_seo_performance(
            optimized, primary_keyword, secondary_keywords
        )
        
        return {
            "optimized_content": optimized,
            "seo_analysis": seo_analysis,
            "recommendations": self._generate_seo_recommendations(seo_analysis),
            "keyword_density": self._calculate_keyword_density(
                optimized["body"], [primary_keyword] + secondary_keywords
            ),
        }
    
    def _optimize_title_for_seo(self, title: str, primary_keyword: str) -> str:
        """Optimize title for SEO while maintaining readability."""
        if not title:
            return f"Complete Guide to {primary_keyword.title()}"
        
        # Check if primary keyword is already in title
        if primary_keyword.lower() not in title.lower():
            # Try to naturally incorporate the keyword
            if title.endswith('?'):
                title = title[:-1] + f" - {primary_keyword.title()}?"
            else:
                title = f"{primary_keyword.title()}: {title}"
        
        # Ensure title length is SEO-friendly (50-60 characters)
        if len(title) > 60:
            title = title[:57] + "..."
        
        return title
    
    def _optimize_body_for_seo(
        self, body: str, primary_keyword: str, secondary_keywords: List[str]
    ) -> str:
        """Optimize body content for keyword integration and SEO."""
        if not body:
            return f"This comprehensive guide explores {primary_keyword} and provides actionable insights."
        
        paragraphs = body.split('\n\n')
        optimized_paragraphs = []
        
        # Ensure primary keyword appears in first paragraph
        if paragraphs and primary_keyword.lower() not in paragraphs[0].lower():
            first_para = paragraphs[0]
            # Insert keyword naturally
            sentences = first_para.split('.')
            if sentences:
                sentences[0] = f"{sentences[0]} related to {primary_keyword}"
                paragraphs[0] = '.'.join(sentences)
        
        # Add keywords throughout content naturally
        all_keywords = [primary_keyword] + secondary_keywords
        keyword_index = 0
        
        for i, paragraph in enumerate(paragraphs):
            if i > 0 and keyword_index < len(all_keywords):
                keyword = all_keywords[keyword_index]
                if keyword.lower() not in paragraph.lower():
                    # Add keyword naturally to paragraph
                    sentences = paragraph.split('.')
                    if len(sentences) > 1:
                        sentences[-1] = f" This approach to {keyword} ensures optimal results."
                        paragraph = '.'.join(sentences)
                    keyword_index += 1
            
            optimized_paragraphs.append(paragraph)
        
        return '\n\n'.join(optimized_paragraphs)
    
    def _generate_meta_description(self, primary_keyword: str, body: str) -> str:
        """Generate SEO-optimized meta description."""
        # Extract first meaningful sentence
        sentences = body.split('.')
        first_sentence = sentences[0] if sentences else ""
        
        # Create meta description with keyword
        meta = f"Discover everything about {primary_keyword}. {first_sentence[:100]}"
        
        # Ensure optimal length (150-160 characters)
        if len(meta) > 160:
            meta = meta[:157] + "..."
        elif len(meta) < 120:
            meta += f" Learn more about {primary_keyword} best practices and strategies."
        
        return meta
    
    def _generate_structured_data(
        self, content: Dict[str, Any], primary_keyword: str
    ) -> Dict[str, Any]:
        """Generate structured data for rich snippets."""
        return {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": content.get("title", ""),
            "description": content.get("meta_description", ""),
            "keywords": [primary_keyword] + content.get("tags", []),
            "author": {
                "@type": "Organization",
                "name": "HODOS Marketing"
            },
            "datePublished": datetime.now(UTC).isoformat(),
            "dateModified": datetime.now(UTC).isoformat(),
        }
    
    def _generate_url_slug(self, title: str, primary_keyword: str) -> str:
        """Generate SEO-friendly URL slug."""
        if not title:
            slug_base = primary_keyword
        else:
            slug_base = title
        
        # Convert to lowercase and replace spaces/special chars
        slug = re.sub(r'[^\w\s-]', '', slug_base.lower())
        slug = re.sub(r'[-\s]+', '-', slug)
        slug = slug.strip('-')
        
        # Ensure primary keyword is in slug
        if primary_keyword.lower().replace(' ', '-') not in slug:
            slug = f"{primary_keyword.lower().replace(' ', '-')}-{slug}"
        
        # Limit length for SEO
        if len(slug) > 60:
            slug = slug[:60].rstrip('-')
        
        return slug
    
    def _analyze_seo_performance(
        self,
        content: Dict[str, Any],
        primary_keyword: str,
        secondary_keywords: List[str],
    ) -> Dict[str, Any]:
        """Analyze SEO performance of content."""
        body = content.get("body", "")
        title = content.get("title", "")
        meta_desc = content.get("meta_description", "")
        
        analysis = {
            "title_seo": self._analyze_title_seo(title, primary_keyword),
            "content_seo": self._analyze_content_seo(body, primary_keyword, secondary_keywords),
            "meta_seo": self._analyze_meta_seo(meta_desc, primary_keyword),
            "structure_seo": self._analyze_content_structure(body),
            "overall_score": 0.0,
        }
        
        # Calculate overall SEO score
        scores = [
            analysis["title_seo"]["score"],
            analysis["content_seo"]["score"],
            analysis["meta_seo"]["score"],
            analysis["structure_seo"]["score"],
        ]
        analysis["overall_score"] = sum(scores) / len(scores)
        
        return analysis
    
    def _analyze_title_seo(self, title: str, primary_keyword: str) -> Dict[str, Any]:
        """Analyze title SEO optimization."""
        issues = []
        score = 0.0
        
        if not title:
            issues.append("Missing title")
            return {"score": 0.0, "issues": issues}
        
        # Length check
        if 50 <= len(title) <= 60:
            score += 0.3
        elif 30 <= len(title) <= 70:
            score += 0.2
        else:
            issues.append(f"Title length ({len(title)}) not optimal (50-60 chars)")
        
        # Keyword presence
        if primary_keyword.lower() in title.lower():
            score += 0.4
        else:
            issues.append("Primary keyword not in title")
        
        # Keyword position
        if title.lower().startswith(primary_keyword.lower()):
            score += 0.3
        elif primary_keyword.lower() in title[:len(title)//2].lower():
            score += 0.2
        
        return {"score": score, "issues": issues}
    
    def _analyze_content_seo(
        self, body: str, primary_keyword: str, secondary_keywords: List[str]
    ) -> Dict[str, Any]:
        """Analyze content SEO optimization."""
        issues = []
        score = 0.0
        
        if not body:
            issues.append("Missing content body")
            return {"score": 0.0, "issues": issues}
        
        word_count = len(body.split())
        
        # Content length
        if word_count >= 300:
            score += 0.2
        else:
            issues.append(f"Content too short ({word_count} words, minimum 300)")
        
        # Primary keyword density
        primary_density = self._calculate_single_keyword_density(body, primary_keyword)
        if 0.5 <= primary_density <= 3.0:
            score += 0.3
        else:
            issues.append(f"Primary keyword density ({primary_density:.1f}%) not optimal (0.5-3%)")
        
        # Secondary keywords presence
        if secondary_keywords:
            present_keywords = sum(
                1 for kw in secondary_keywords 
                if kw.lower() in body.lower()
            )
            keyword_score = present_keywords / len(secondary_keywords)
            score += keyword_score * 0.3
            
            if keyword_score < 0.5:
                issues.append("Less than half of secondary keywords present")
        else:
            score += 0.15  # Partial score if no secondary keywords provided
        
        # Readability
        readability = self._calculate_readability(body)
        score += readability * 0.2
        
        if readability < 0.6:
            issues.append("Content readability could be improved")
        
        return {"score": score, "issues": issues}
    
    def _analyze_meta_seo(self, meta_desc: str, primary_keyword: str) -> Dict[str, Any]:
        """Analyze meta description SEO."""
        issues = []
        score = 0.0
        
        if not meta_desc:
            issues.append("Missing meta description")
            return {"score": 0.0, "issues": issues}
        
        # Length check
        if 150 <= len(meta_desc) <= 160:
            score += 0.4
        elif 120 <= len(meta_desc) <= 170:
            score += 0.3
        else:
            issues.append(f"Meta description length ({len(meta_desc)}) not optimal (150-160 chars)")
        
        # Keyword presence
        if primary_keyword.lower() in meta_desc.lower():
            score += 0.6
        else:
            issues.append("Primary keyword not in meta description")
        
        return {"score": score, "issues": issues}
    
    def _analyze_content_structure(self, body: str) -> Dict[str, Any]:
        """Analyze content structure for SEO."""
        issues = []
        score = 0.0
        
        if not body:
            return {"score": 0.0, "issues": ["No content to analyze"]}
        
        # Paragraph structure
        paragraphs = body.split('\n\n')
        if len(paragraphs) >= 3:
            score += 0.3
        else:
            issues.append("Content should have multiple paragraphs")
        
        # Sentence variety
        sentences = body.split('.')
        if sentences:
            avg_sentence_length = sum(len(s.split()) for s in sentences) / len(sentences)
            if 10 <= avg_sentence_length <= 20:
                score += 0.3
            else:
                issues.append("Sentence length could be more varied")
        
        # Word variety (simplified)
        words = body.lower().split()
        unique_words = set(words)
        word_variety = len(unique_words) / len(words) if words else 0
        if word_variety > 0.6:
            score += 0.4
        else:
            issues.append("Content could use more varied vocabulary")
        
        return {"score": score, "issues": issues}
    
    def _calculate_keyword_density(
        self, content: str, keywords: List[str]
    ) -> Dict[str, float]:
        """Calculate keyword density for multiple keywords."""
        densities = {}
        for keyword in keywords:
            densities[keyword] = self._calculate_single_keyword_density(content, keyword)
        return densities
    
    def _calculate_single_keyword_density(self, content: str, keyword: str) -> float:
        """Calculate density for a single keyword."""
        if not content or not keyword:
            return 0.0
        
        content_lower = content.lower()
        keyword_lower = keyword.lower()
        
        # Count keyword occurrences
        keyword_count = content_lower.count(keyword_lower)
        
        # Count total words
        total_words = len(content.split())
        
        if total_words == 0:
            return 0.0
        
        return (keyword_count / total_words) * 100
    
    def _generate_seo_recommendations(self, analysis: Dict[str, Any]) -> List[str]:
        """Generate SEO improvement recommendations."""
        recommendations = []
        
        # Title recommendations
        title_issues = analysis.get("title_seo", {}).get("issues", [])
        for issue in title_issues[:2]:  # Top 2 title issues
            recommendations.append(f"Title: {issue}")
        
        # Content recommendations
        content_issues = analysis.get("content_seo", {}).get("issues", [])
        for issue in content_issues[:2]:  # Top 2 content issues
            recommendations.append(f"Content: {issue}")
        
        # Meta recommendations
        meta_issues = analysis.get("meta_seo", {}).get("issues", [])
        for issue in meta_issues[:1]:  # Top meta issue
            recommendations.append(f"Meta: {issue}")
        
        # Overall score recommendations
        overall_score = analysis.get("overall_score", 0.0)
        if overall_score < 0.6:
            recommendations.append("Overall SEO needs significant improvement")
        elif overall_score < 0.8:
            recommendations.append("Good SEO foundation, focus on specific improvements")
        
        return recommendations[:5]  # Limit to top 5 recommendations
    
    def _load_seo_guidelines(self) -> Dict[str, Any]:
        """Load SEO best practices and guidelines."""
        return {
            "title_length": {"min": 30, "max": 60, "optimal": 55},
            "meta_description_length": {"min": 120, "max": 160, "optimal": 155},
            "content_length": {"min": 300, "recommended": 1000},
            "keyword_density": {"min": 0.5, "max": 3.0, "optimal": 1.5},
            "heading_structure": ["h1", "h2", "h3"],
            "image_alt_text": True,
            "internal_links": {"min": 2, "recommended": 5},
            "external_links": {"min": 1, "recommended": 3},
        }