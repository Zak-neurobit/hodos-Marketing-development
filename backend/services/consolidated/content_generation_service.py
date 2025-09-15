"""Content Generation Service - Replaces all 8 content-related agents.

This single service handles ALL content types (blog posts, emails, social media,
video scripts, ad copy, etc.) through unified generation with type-specific templates.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum

from core.ai_service import AIService


class ContentType(str, Enum):
    """Supported content types."""
    BLOG_POST = "blog_post"
    EMAIL = "email"
    SOCIAL_MEDIA = "social_media"
    AD_COPY = "ad_copy"
    VIDEO_SCRIPT = "video_script"
    LANDING_PAGE = "landing_page"
    PRESS_RELEASE = "press_release"
    CASE_STUDY = "case_study"
    WHITEPAPER = "whitepaper"
    NEWSLETTER = "newsletter"
    WEBINAR_SCRIPT = "webinar_script"
    PODCAST_SCRIPT = "podcast_script"


class SocialPlatform(str, Enum):
    """Social media platforms for content."""
    FACEBOOK = "facebook"
    TWITTER = "twitter"
    LINKEDIN = "linkedin"
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"


class ContentGenerationService:
    """
    Universal content generator for all types.
    Replaces: ContentGeneratorAgent, BlogWriterAgent, CopywriterAgent,
    EmailCopyAgent, VideoScriptAgent, SocialMediaContentAgent, etc.
    """

    def __init__(self):
        self.ai_service = AIService()

        # Content structure templates
        self.content_templates = {
            ContentType.BLOG_POST: {
                'structure': [
                    'headline', 'introduction', 'main_points',
                    'supporting_evidence', 'conclusion', 'call_to_action'
                ],
                'requirements': {
                    'min_words': 800,
                    'max_words': 2000,
                    'paragraphs': 8-12,
                    'headers': 3-5,
                    'seo_keyword_density': 0.01-0.03,
                    'readability_score': 60-70  # Flesch Reading Ease
                },
                'elements': {
                    'meta_description': 155,
                    'meta_title': 60,
                    'featured_image_alt': 125,
                    'internal_links': 2-3,
                    'external_links': 1-2
                }
            },

            ContentType.EMAIL: {
                'structure': [
                    'subject_line', 'preview_text', 'greeting',
                    'body', 'call_to_action', 'signature'
                ],
                'requirements': {
                    'subject_length': 30-50,
                    'preview_length': 35-90,
                    'body_words': 50-150,
                    'cta_buttons': 1-2,
                    'personalization_tokens': ['first_name', 'company', 'practice_area']
                },
                'types': {
                    'welcome': 'New subscriber welcome series',
                    'nurture': 'Lead nurturing sequence',
                    'promotional': 'Service promotion',
                    'newsletter': 'Regular updates',
                    're-engagement': 'Win back inactive leads'
                }
            },

            ContentType.SOCIAL_MEDIA: {
                'platforms': {
                    SocialPlatform.FACEBOOK: {
                        'text_limit': 500,
                        'optimal_length': 40-80,
                        'hashtags': 1-2,
                        'emojis': True,
                        'link_preview': True
                    },
                    SocialPlatform.TWITTER: {
                        'text_limit': 280,
                        'optimal_length': 70-100,
                        'hashtags': 1-2,
                        'mentions': True,
                        'threads': True
                    },
                    SocialPlatform.LINKEDIN: {
                        'text_limit': 1300,
                        'optimal_length': 50-100,
                        'hashtags': 3-5,
                        'professional_tone': True
                    },
                    SocialPlatform.INSTAGRAM: {
                        'caption_limit': 2200,
                        'optimal_length': 138-150,
                        'hashtags': 10-30,
                        'emojis': True,
                        'story_text': 125
                    }
                }
            },

            ContentType.AD_COPY: {
                'google_ads': {
                    'headlines': {
                        'count': 3-15,
                        'length': 30,
                        'dynamic_insertion': True
                    },
                    'descriptions': {
                        'count': 2-4,
                        'length': 90
                    },
                    'extensions': ['sitelink', 'callout', 'structured_snippet']
                },
                'facebook_ads': {
                    'primary_text': 125,
                    'headline': 40,
                    'description': 30,
                    'call_to_action': ['Learn More', 'Sign Up', 'Contact Us', 'Get Quote']
                },
                'linkedin_ads': {
                    'headline': 70,
                    'description': 100,
                    'company_name': 25
                }
            },

            ContentType.VIDEO_SCRIPT: {
                'structure': [
                    'hook', 'problem_statement', 'solution_presentation',
                    'proof_credibility', 'call_to_action', 'outro'
                ],
                'timing': {
                    '30_second': {'words': 75, 'scenes': 3-4},
                    '60_second': {'words': 150, 'scenes': 5-6},
                    '2_minute': {'words': 300, 'scenes': 8-10},
                    '5_minute': {'words': 750, 'scenes': 15-20}
                },
                'elements': {
                    'b_roll_suggestions': True,
                    'graphics_callouts': True,
                    'music_mood': True,
                    'voice_over_direction': True
                }
            },

            ContentType.LANDING_PAGE: {
                'structure': [
                    'hero_section', 'value_proposition', 'benefits',
                    'social_proof', 'features', 'cta_section', 'faq'
                ],
                'copy_elements': {
                    'headline': 10-15,
                    'subheadline': 20-30,
                    'benefit_bullets': 3-5,
                    'testimonials': 2-3,
                    'cta_button': 2-4
                }
            }
        }

        # Tone and style presets
        self.brand_voices = {
            'professional': {
                'tone': 'formal, authoritative, trustworthy',
                'vocabulary': 'industry-specific, precise',
                'sentence_structure': 'varied, clear'
            },
            'conversational': {
                'tone': 'friendly, approachable, warm',
                'vocabulary': 'everyday language, simple',
                'sentence_structure': 'short, direct'
            },
            'authoritative': {
                'tone': 'confident, expert, decisive',
                'vocabulary': 'technical when appropriate',
                'sentence_structure': 'declarative, strong'
            },
            'empathetic': {
                'tone': 'understanding, supportive, caring',
                'vocabulary': 'emotional, relatable',
                'sentence_structure': 'gentle, inclusive'
            }
        }

    async def generate_content(
        self,
        client_id: str,
        content_type: ContentType,
        context: Dict[str, Any],
        platform: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate any type of content with unified interface.

        Args:
            client_id: The client/law firm ID
            content_type: Type of content to generate
            context: Context and requirements for content
            platform: Optional platform specification

        Returns:
            Generated content with metadata
        """
        # 1. Get client's brand voice and preferences
        brand_config = await self._get_brand_config(client_id)

        # 2. Get content template and requirements
        template = self.content_templates[content_type]

        # 3. Build generation prompt
        prompt = self._build_prompt(
            content_type,
            template,
            context,
            brand_config,
            platform
        )

        # 4. Generate content with AI
        generated = await self.ai_service.generate(prompt)

        # 5. Post-process based on type
        processed = self._post_process(
            content_type,
            generated,
            template,
            platform
        )

        # 6. Optimize for SEO/platform requirements
        optimized = self._optimize_content(
            content_type,
            processed,
            context.get('keywords', [])
        )

        # 7. Store generated content
        await self._store_content(
            client_id,
            content_type,
            optimized
        )

        return {
            'content': optimized,
            'content_type': content_type,
            'platform': platform,
            'metadata': {
                'word_count': self._count_words(optimized),
                'reading_time': self._calculate_reading_time(optimized),
                'seo_score': self._calculate_seo_score(optimized, context.get('keywords', [])),
                'generated_at': datetime.utcnow().isoformat()
            }
        }

    async def generate_batch(
        self,
        client_id: str,
        content_requests: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Generate multiple pieces of content in batch.

        Args:
            client_id: The client/law firm ID
            content_requests: List of content generation requests

        Returns:
            List of generated content
        """
        results = []
        for request in content_requests:
            content = await self.generate_content(
                client_id,
                request['content_type'],
                request['context'],
                request.get('platform')
            )
            results.append(content)

        return results

    def _build_prompt(
        self,
        content_type: ContentType,
        template: Dict[str, Any],
        context: Dict[str, Any],
        brand_config: Dict[str, Any],
        platform: Optional[str] = None
    ) -> str:
        """Build AI prompt based on content type and requirements."""
        base_prompt = f"""
        Generate {content_type.value} content with the following specifications:

        Brand Voice: {brand_config['voice']}
        Target Audience: {context.get('target_audience', brand_config['default_audience'])}
        Key Topic: {context.get('topic', '')}
        Key Messages: {context.get('key_messages', [])}
        """

        # Add type-specific requirements
        if content_type == ContentType.BLOG_POST:
            reqs = template['requirements']
            base_prompt += f"""

            Blog Post Requirements:
            - Length: {reqs['min_words']}-{reqs['max_words']} words
            - Include these keywords naturally: {context.get('keywords', [])}
            - Structure: {', '.join(template['structure'])}
            - SEO Focus: Meta title ({template['elements']['meta_title']} chars)
                        Meta description ({template['elements']['meta_description']} chars)
            - Tone: {brand_config['voice']}
            """

        elif content_type == ContentType.EMAIL:
            base_prompt += f"""

            Email Requirements:
            - Type: {context.get('email_type', 'nurture')}
            - Subject Line: {template['requirements']['subject_length']} characters
            - Preview Text: {template['requirements']['preview_length']} characters
            - Body: {template['requirements']['body_words']} words
            - Include clear CTA: {context.get('cta', 'Learn More')}
            - Personalization: Use {template['requirements']['personalization_tokens']}
            """

        elif content_type == ContentType.SOCIAL_MEDIA and platform:
            platform_reqs = template['platforms'][platform]
            base_prompt += f"""

            {platform} Post Requirements:
            - Length: {platform_reqs['optimal_length']} characters optimal
            - Maximum: {platform_reqs['text_limit']} characters
            - Hashtags: {platform_reqs.get('hashtags', 0)}
            - Tone: {brand_config['social_voice']}
            - Include: {context.get('link', '')}
            """

        elif content_type == ContentType.AD_COPY and platform:
            if platform == 'google':
                ad_reqs = template['google_ads']
                base_prompt += f"""

                Google Ads Requirements:
                - Headlines: {context.get('headlines_count', 5)} headlines, max {ad_reqs['headlines']['length']} chars each
                - Descriptions: {context.get('descriptions_count', 2)} descriptions, max {ad_reqs['descriptions']['length']} chars each
                - Keywords to include: {context.get('keywords', [])}
                - Call to action focus
                """

        elif content_type == ContentType.VIDEO_SCRIPT:
            duration = context.get('duration', '60_second')
            timing = template['timing'][duration]
            base_prompt += f"""

            Video Script Requirements:
            - Duration: {duration.replace('_', ' ')}
            - Word count: approximately {timing['words']} words
            - Structure: {', '.join(template['structure'])}
            - Number of scenes: {timing['scenes']}
            - Include B-roll suggestions
            - Voice-over direction notes
            """

        return base_prompt

    def _post_process(
        self,
        content_type: ContentType,
        generated: str,
        template: Dict[str, Any],
        platform: Optional[str] = None
    ) -> Dict[str, Any]:
        """Post-process generated content based on type."""
        processed = {'raw': generated}

        if content_type == ContentType.BLOG_POST:
            # Parse into sections
            sections = self._parse_blog_sections(generated)
            processed.update({
                'title': sections.get('headline'),
                'meta_description': self._generate_meta_description(sections),
                'content_html': self._convert_to_html(sections),
                'excerpt': sections.get('introduction', '')[:160]
            })

        elif content_type == ContentType.EMAIL:
            # Parse email components
            components = self._parse_email(generated)
            processed.update({
                'subject': components.get('subject_line'),
                'preview_text': components.get('preview_text'),
                'body_html': self._convert_email_to_html(components),
                'body_text': components.get('body')
            })

        elif content_type == ContentType.SOCIAL_MEDIA:
            # Format for specific platform
            if platform:
                processed['formatted'] = self._format_for_social(generated, platform)
                processed['hashtags'] = self._extract_hashtags(generated)

        elif content_type == ContentType.AD_COPY:
            # Parse ad components
            if platform == 'google':
                processed.update(self._parse_google_ads(generated))
            elif platform == 'facebook':
                processed.update(self._parse_facebook_ads(generated))

        return processed

    def _optimize_content(
        self,
        content_type: ContentType,
        content: Dict[str, Any],
        keywords: List[str]
    ) -> Dict[str, Any]:
        """Optimize content for SEO and platform requirements."""
        optimized = content.copy()

        if content_type == ContentType.BLOG_POST and keywords:
            # Ensure keyword density
            optimized['content_html'] = self._optimize_keyword_density(
                content['content_html'],
                keywords,
                target_density=0.02
            )

        return optimized

    # Helper methods
    def _count_words(self, content: Dict[str, Any]) -> int:
        """Count words in content."""
        text = content.get('raw', '') or content.get('content_html', '')
        return len(text.split())

    def _calculate_reading_time(self, content: Dict[str, Any]) -> int:
        """Calculate reading time in minutes."""
        words = self._count_words(content)
        return max(1, words // 200)  # Assuming 200 words per minute

    def _calculate_seo_score(self, content: Dict[str, Any], keywords: List[str]) -> float:
        """Calculate basic SEO score."""
        # Simplified SEO scoring
        score = 0.0
        text = str(content.get('raw', ''))

        for keyword in keywords:
            if keyword.lower() in text.lower():
                score += 10

        # Check for meta description
        if content.get('meta_description'):
            score += 20

        # Check for proper length
        word_count = self._count_words(content)
        if 800 <= word_count <= 2000:
            score += 20

        return min(100, score)

    async def _get_brand_config(self, client_id: str) -> Dict[str, Any]:
        """Get client's brand configuration."""
        # Implementation depends on your database
        pass

    async def _store_content(
        self,
        client_id: str,
        content_type: ContentType,
        content: Dict[str, Any]
    ):
        """Store generated content in database."""
        # Implementation depends on your database
        pass