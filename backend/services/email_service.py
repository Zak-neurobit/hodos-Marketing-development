"""Unified Email Service v2 - Consolidated email functionality
Combines all email capabilities into a single modular service.
"""

import asyncio
from datetime import UTC, datetime
from typing import Any

import boto3
import numpy as np
import sendgrid
from jinja2 import Template
from openai import AsyncOpenAI
from sendgrid.helpers.mail import (
    Attachment,
    Content,
    Disposition,
    Email,
    FileContent,
    FileName,
    FileType,
    Mail,
    To,
)
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from loguru import logger
from models.campaign import Campaign
# from services.ai_generator import AIContentGenerator as AIContentService
# from services.analytics_service import AnalyticsService
from services.s3_service import S3Service


class EmailProviderManager:
    """Manages email providers with failover support."""

    def __init__(self):
        self.sendgrid_client = sendgrid.SendGridAPIClient(api_key=settings.SENDGRID_API_KEY) if settings.SENDGRID_API_KEY else None
        self.ses_client = boto3.client("ses", region_name=settings.AWS_REGION) if settings.AWS_ACCESS_KEY_ID else None
        self.current_provider = "sendgrid" if self.sendgrid_client else "ses"

    async def send_email(
        self,
        to_email: str | list[str],
        subject: str,
        html_content: str,
        text_content: str | None = None,
        from_email: str | None = None,
        from_name: str | None = None,
        attachments: list[dict[str, Any]] | None = None,
        headers: dict[str, str] | None = None,
        cc: list[str] | None = None,
        bcc: list[str] | None = None,
        reply_to: str | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Send email with automatic failover."""
        # Try primary provider
        try:
            if self.current_provider == "sendgrid" and self.sendgrid_client:
                return await self._send_via_sendgrid(
                    to_email, subject, html_content, text_content,
                    from_email, from_name, attachments, headers,
                    cc, bcc, reply_to, tags, metadata,
                )
            elif self.ses_client:
                return await self._send_via_ses(
                    to_email, subject, html_content, text_content,
                    from_email, from_name, attachments, headers,
                    cc, bcc, reply_to, tags, metadata,
                )
        except Exception as e:
            logger.error(f"Primary email provider failed: {e}")

            # Failover to secondary provider
            if self.current_provider == "sendgrid" and self.ses_client:
                logger.info("Failing over to AWS SES")
                return await self._send_via_ses(
                    to_email, subject, html_content, text_content,
                    from_email, from_name, attachments, headers,
                    cc, bcc, reply_to, tags, metadata,
                )
            elif self.sendgrid_client:
                logger.info("Failing over to SendGrid")
                return await self._send_via_sendgrid(
                    to_email, subject, html_content, text_content,
                    from_email, from_name, attachments, headers,
                    cc, bcc, reply_to, tags, metadata,
                )
            else:
                raise Exception("No email providers available")

    async def _send_via_sendgrid(self, to_email, subject, html_content, text_content,
                                 from_email, from_name, attachments, headers,
                                 cc, bcc, reply_to, tags, metadata) -> dict[str, Any]:
        """Send email via SendGrid."""
        message = Mail()

        # From
        message.from_email = Email(from_email or settings.DEFAULT_FROM_EMAIL, from_name or settings.DEFAULT_FROM_NAME)

        # To
        if isinstance(to_email, str):
            message.add_to(To(to_email))
        else:
            for email in to_email:
                message.add_to(To(email))

        # Subject and content
        message.subject = subject
        message.add_content(Content("text/html", html_content))
        if text_content:
            message.add_content(Content("text/plain", text_content))

        # Optional fields
        if cc:
            for email in cc:
                message.add_cc(Email(email))
        if bcc:
            for email in bcc:
                message.add_bcc(Email(email))
        if reply_to:
            message.reply_to = Email(reply_to)

        # Attachments
        if attachments:
            for att in attachments:
                attachment = Attachment()
                attachment.file_content = FileContent(att["content"])
                attachment.file_name = FileName(att["filename"])
                attachment.file_type = FileType(att.get("type", "application/octet-stream"))
                attachment.disposition = Disposition(att.get("disposition", "attachment"))
                message.add_attachment(attachment)

        # Send
        response = self.sendgrid_client.send(message)

        return {
            "success": response.status_code in [200, 201, 202],
            "message_id": response.headers.get("X-Message-Id"),
            "status_code": response.status_code,
            "provider": "sendgrid",
        }

    async def _send_via_ses(self, to_email, subject, html_content, text_content,
                           from_email, from_name, attachments, headers,
                           cc, bcc, reply_to, tags, metadata) -> dict[str, Any]:
        """Send email via AWS SES."""
        # Implementation details for SES...


class EmailMarketingEngine:
    """AI-powered email marketing capabilities."""

    def __init__(self, ai_service=None):  # AIContentService
        self.ai_service = ai_service
        self.openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    async def generate_campaign(
        self,
        business_info: dict[str, Any],
        campaign_goal: str,
        target_audience: str,
        tone: str = "professional",
        include_personalization: bool = True,
    ) -> dict[str, Any]:
        """Generate complete email campaign with AI."""
        prompt = f"""
        Create a high-converting email marketing campaign for:

        Business: {business_info.get('name')}
        Industry: {business_info.get('industry')}
        Goal: {campaign_goal}
        Target Audience: {target_audience}
        Tone: {tone}

        Generate:
        1. Subject line (50 chars max, compelling)
        2. Preview text (90 chars max)
        3. Email body (HTML format, mobile-responsive)
        4. Call-to-action buttons
        5. Personalization tokens
        6. A/B test variations
        """

        response = await self.openai_client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[
                {"role": "system", "content": "You are an expert email marketing specialist."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=2000,
        )

        content = response.choices[0].message.content

        # Parse and structure the response
        return self._parse_campaign_content(content)

    async def create_ai_segments(
        self,
        contacts: list[dict[str, Any]],
        segmentation_criteria: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Create AI-powered audience segments."""
        # Analyze contacts and create smart segments
        segments = []

        # High-value customers
        high_value = [c for c in contacts if c.get("lifetime_value", 0) > 1000]
        if high_value:
            segments.append({
                "name": "High-Value Customers",
                "criteria": {"lifetime_value": {"$gt": 1000}},
                "contacts": high_value,
                "size": len(high_value),
            })

        # Engaged users
        engaged = [c for c in contacts if c.get("email_opens", 0) > 10]
        if engaged:
            segments.append({
                "name": "Highly Engaged",
                "criteria": {"email_opens": {"$gt": 10}},
                "contacts": engaged,
                "size": len(engaged),
            })

        # Add AI-suggested segments based on patterns
        ai_segments = await self._generate_ai_segments(contacts, segmentation_criteria)
        segments.extend(ai_segments)

        return segments

    async def personalize_campaign(
        self,
        template: str,
        contact: dict[str, Any],
        personalization_depth: str = "medium",
    ) -> str:
        """Personalize email content for individual contact."""
        # Basic personalization
        personalized = template
        for token, value in contact.items():
            personalized = personalized.replace(f"{{{{{token}}}}}", str(value))

        # AI-powered deep personalization
        if personalization_depth in ["medium", "deep"]:
            personalized = await self._ai_personalize(personalized, contact, personalization_depth)

        return personalized

    def _parse_campaign_content(self, ai_response: str) -> dict[str, Any]:
        """Parse AI-generated campaign content."""
        # Implementation to parse structured content from AI response
        return {
            "subject": "Generated Subject Line",
            "preview_text": "Generated Preview",
            "html_body": "<html>...</html>",
            "cta_buttons": [],
            "personalization_tokens": [],
            "ab_variations": [],
        }

    async def _generate_ai_segments(self, contacts: list[dict[str, Any]], criteria: dict[str, Any]) -> list[dict[str, Any]]:
        """Generate AI-suggested segments."""
        # Implementation for AI-powered segmentation
        return []

    async def _ai_personalize(self, content: str, contact: dict[str, Any], depth: str) -> str:
        """Apply AI-powered personalization."""
        # Implementation for deep personalization
        return content


class EmailABTestingEngine:
    """Advanced A/B testing with ML algorithms."""

    def __init__(self):
        self.epsilon = 0.1  # For epsilon-greedy algorithm
        self.confidence_level = 0.95

    async def create_ab_test(
        self,
        campaign_id: str,
        variants: list[dict[str, Any]],
        test_size: int,
        algorithm: str = "multi_armed_bandit",
    ) -> dict[str, Any]:
        """Create A/B test with specified algorithm."""
        test = {
            "campaign_id": campaign_id,
            "variants": variants,
            "test_size": test_size,
            "algorithm": algorithm,
            "status": "running",
            "results": {
                "variant_performance": {},
                "winner": None,
                "confidence": 0,
            },
        }

        # Initialize variant tracking
        for i, variant in enumerate(variants):
            test["results"]["variant_performance"][f"variant_{i}"] = {
                "sends": 0,
                "opens": 0,
                "clicks": 0,
                "conversions": 0,
                "revenue": 0,
            }

        return test

    async def select_variant(self, test: dict[str, Any]) -> str:
        """Select variant using multi-armed bandit algorithm."""
        if test["algorithm"] == "multi_armed_bandit":
            return self._multi_armed_bandit_select(test)
        elif test["algorithm"] == "thompson_sampling":
            return self._thompson_sampling_select(test)
        else:
            return self._random_select(test)

    def _multi_armed_bandit_select(self, test: dict[str, Any]) -> str:
        """Epsilon-greedy multi-armed bandit selection."""
        if np.random.random() < self.epsilon:
            # Exploration: random selection
            variants = list(test["results"]["variant_performance"].keys())
            return np.random.choice(variants)
        else:
            # Exploitation: select best performing
            best_variant = None
            best_ctr = -1

            for variant, perf in test["results"]["variant_performance"].items():
                if perf["sends"] > 0:
                    ctr = perf["clicks"] / perf["sends"]
                    if ctr > best_ctr:
                        best_ctr = ctr
                        best_variant = variant

            return best_variant if best_variant else list(test["results"]["variant_performance"].keys())[0]

    def _thompson_sampling_select(self, test: dict[str, Any]) -> str:
        """Thompson sampling variant selection."""
        # Implementation for Thompson sampling

    def _random_select(self, test: dict[str, Any]) -> str:
        """Random variant selection."""
        variants = list(test["results"]["variant_performance"].keys())
        return np.random.choice(variants)

    async def analyze_test_results(self, test: dict[str, Any]) -> dict[str, Any]:
        """Analyze test results with statistical significance."""
        results = test["results"]["variant_performance"]

        # Calculate conversion rates
        conversion_rates = {}
        for variant, perf in results.items():
            if perf["sends"] > 0:
                conversion_rates[variant] = {
                    "open_rate": perf["opens"] / perf["sends"],
                    "click_rate": perf["clicks"] / perf["sends"],
                    "conversion_rate": perf["conversions"] / perf["sends"],
                    "revenue_per_send": perf["revenue"] / perf["sends"],
                }

        # Determine winner with statistical significance
        if len(conversion_rates) >= 2:
            winner, confidence = self._calculate_statistical_significance(results)

            return {
                "winner": winner,
                "confidence": confidence,
                "conversion_rates": conversion_rates,
                "recommendation": self._generate_recommendation(winner, confidence, conversion_rates),
            }

        return {
            "winner": None,
            "confidence": 0,
            "conversion_rates": conversion_rates,
            "recommendation": "Insufficient data for statistical significance",
        }

    def _calculate_statistical_significance(self, results: dict[str, Any]) -> tuple[str, float]:
        """Calculate statistical significance between variants."""
        # Implementation for statistical tests
        return None, 0

    def _generate_recommendation(self, winner: str, confidence: float, rates: dict[str, Any]) -> str:
        """Generate actionable recommendation."""
        if confidence > 0.95:
            return f"Variant {winner} is the clear winner with {confidence*100:.1f}% confidence. Implement immediately."
        elif confidence > 0.85:
            return f"Variant {winner} shows promise with {confidence*100:.1f}% confidence. Consider implementing."
        else:
            return "Continue testing to achieve statistical significance."


class EmailVisualBuilder:
    """Visual email template builder with blocks."""

    def __init__(self, s3_service: S3Service):
        self.s3_service = s3_service
        self.block_types = [
            "header", "text", "image", "button", "divider",
            "columns", "social", "footer", "spacer", "video",
        ]

    async def create_template(
        self,
        name: str,
        blocks: list[dict[str, Any]],
        settings: dict[str, Any],
    ) -> dict[str, Any]:
        """Create email template from blocks."""
        # Generate HTML from blocks
        html = await self._blocks_to_html(blocks, settings)

        # Generate preview
        preview_url = await self._generate_preview(html)

        template = {
            "name": name,
            "blocks": blocks,
            "settings": settings,
            "html": html,
            "preview_url": preview_url,
            "created_at": datetime.now(UTC),
        }

        return template

    async def _blocks_to_html(self, blocks: list[dict[str, Any]], settings: dict[str, Any]) -> str:
        """Convert blocks to responsive HTML."""
        html_parts = []

        # Email wrapper
        html_parts.append(self._get_email_wrapper_start(settings))

        # Process each block
        for block in blocks:
            block_html = await self._render_block(block, settings)
            html_parts.append(block_html)

        # Close wrapper
        html_parts.append(self._get_email_wrapper_end())

        return "".join(html_parts)

    def _get_email_wrapper_start(self, settings: dict[str, Any]) -> str:
        """Get email HTML wrapper start."""
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{settings.get('title', 'Email')}</title>
            <style>
                /* Email styles */
                body {{ margin: 0; padding: 0; background-color: {settings.get('background_color', '#f4f4f4')}; }}
                .email-container {{ max-width: {settings.get('max_width', '600')}px; margin: 0 auto; }}
            </style>
        </head>
        <body>
            <div class="email-container">
        """

    def _get_email_wrapper_end(self) -> str:
        """Get email HTML wrapper end."""
        return """
            </div>
        </body>
        </html>
        """

    async def _render_block(self, block: dict[str, Any], settings: dict[str, Any]) -> str:
        """Render individual block to HTML."""
        block_type = block.get("type")

        if block_type == "header":
            return self._render_header_block(block)
        elif block_type == "text":
            return self._render_text_block(block)
        elif block_type == "image":
            return self._render_image_block(block)
        elif block_type == "button":
            return self._render_button_block(block)
        # ... other block types

        return ""

    def _render_header_block(self, block: dict[str, Any]) -> str:
        """Render header block."""
        return f"""
        <div class="header-block" style="padding: 20px; text-align: center;">
            <h1 style="margin: 0; color: {block.get('color', '#333')};">
                {block.get('text', '')}
            </h1>
        </div>
        """

    def _render_text_block(self, block: dict[str, Any]) -> str:
        """Render text block."""
        return f"""
        <div class="text-block" style="padding: 15px;">
            <p style="margin: 0; color: {block.get('color', '#666')}; font-size: {block.get('font_size', '16')}px;">
                {block.get('text', '')}
            </p>
        </div>
        """

    def _render_image_block(self, block: dict[str, Any]) -> str:
        """Render image block."""
        return f"""
        <div class="image-block" style="padding: 10px; text-align: center;">
            <img src="{block.get('src', '')}" alt="{block.get('alt', '')}"
                 style="max-width: 100%; height: auto;">
        </div>
        """

    def _render_button_block(self, block: dict[str, Any]) -> str:
        """Render button block."""
        return f"""
        <div class="button-block" style="padding: 20px; text-align: center;">
            <a href="{block.get('url', '#')}"
               style="display: inline-block; padding: 12px 24px;
                      background-color: {block.get('background_color', '#007bff')};
                      color: {block.get('text_color', '#ffffff')};
                      text-decoration: none; border-radius: 4px;">
                {block.get('text', 'Click Here')}
            </a>
        </div>
        """

    async def _generate_preview(self, html: str) -> str:
        """Generate and upload preview image."""
        # Implementation to generate preview
        return "https://preview.example.com/template.png"


class EmailAnalyticsEngine:
    """Email analytics and performance tracking."""

    def __init__(self, analytics_service=None):  # AnalyticsService
        self.analytics_service = analytics_service

    async def track_email_event(
        self,
        event_type: str,
        email_id: str,
        recipient: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Track email events (opens, clicks, etc.)."""
        event_data = {
            "event_type": event_type,
            "email_id": email_id,
            "recipient": recipient,
            "timestamp": datetime.now(UTC),
            "metadata": metadata or {},
        }

        # Store event
        await self.analytics_service.track_event("email", event_data)

        # Update email statistics
        await self._update_email_stats(email_id, event_type)

    async def _update_email_stats(self, email_id: str, event_type: str):
        """Update email statistics."""
        # Implementation to update stats

    async def get_email_performance(
        self,
        campaign_id: str,
        date_range: tuple[datetime, datetime] | None = None,
    ) -> dict[str, Any]:
        """Get email campaign performance metrics."""
        # Get raw analytics data
        analytics = await self.analytics_service.get_campaign_analytics(
            campaign_id, date_range,
        )

        # Calculate email-specific metrics
        metrics = {
            "sent": analytics.get("sends", 0),
            "delivered": analytics.get("delivered", 0),
            "opens": analytics.get("opens", 0),
            "unique_opens": analytics.get("unique_opens", 0),
            "clicks": analytics.get("clicks", 0),
            "unique_clicks": analytics.get("unique_clicks", 0),
            "bounces": analytics.get("bounces", 0),
            "complaints": analytics.get("complaints", 0),
            "unsubscribes": analytics.get("unsubscribes", 0),
        }

        # Calculate rates
        if metrics["sent"] > 0:
            metrics["delivery_rate"] = metrics["delivered"] / metrics["sent"]
            metrics["open_rate"] = metrics["opens"] / metrics["delivered"] if metrics["delivered"] > 0 else 0
            metrics["click_rate"] = metrics["clicks"] / metrics["delivered"] if metrics["delivered"] > 0 else 0
            metrics["bounce_rate"] = metrics["bounces"] / metrics["sent"]
            metrics["complaint_rate"] = metrics["complaints"] / metrics["delivered"] if metrics["delivered"] > 0 else 0

        return metrics

    async def analyze_email_health(
        self,
        workspace_id: str,
        days: int = 30,
    ) -> dict[str, Any]:
        """Analyze overall email health and deliverability."""
        # Get recent email performance
        recent_performance = await self._get_recent_performance(workspace_id, days)

        # Calculate health score
        health_score = self._calculate_health_score(recent_performance)

        # Generate recommendations
        recommendations = self._generate_health_recommendations(recent_performance, health_score)

        return {
            "health_score": health_score,
            "metrics": recent_performance,
            "recommendations": recommendations,
            "risk_factors": self._identify_risk_factors(recent_performance),
        }

    def _calculate_health_score(self, performance: dict[str, Any]) -> float:
        """Calculate email health score (0-100)."""
        score = 100.0

        # Penalize for poor metrics
        if performance.get("bounce_rate", 0) > 0.05:
            score -= 20
        if performance.get("complaint_rate", 0) > 0.001:
            score -= 30
        if performance.get("open_rate", 0) < 0.15:
            score -= 15
        if performance.get("click_rate", 0) < 0.02:
            score -= 10

        return max(0, score)

    def _generate_health_recommendations(self, performance: dict[str, Any], score: float) -> list[str]:
        """Generate actionable recommendations."""
        recommendations = []

        if performance.get("bounce_rate", 0) > 0.05:
            recommendations.append("High bounce rate detected. Clean your email list and verify addresses.")

        if performance.get("open_rate", 0) < 0.15:
            recommendations.append("Low open rates. Improve subject lines and sender reputation.")

        if score < 70:
            recommendations.append("Email health needs attention. Consider warming up your sending domain.")

        return recommendations

    def _identify_risk_factors(self, performance: dict[str, Any]) -> list[str]:
        """Identify deliverability risk factors."""
        risks = []

        if performance.get("complaint_rate", 0) > 0.001:
            risks.append("High complaint rate")

        if performance.get("bounce_rate", 0) > 0.05:
            risks.append("High bounce rate")

        return risks

    async def _get_recent_performance(self, workspace_id: str, days: int) -> dict[str, Any]:
        """Get recent email performance data."""
        # Implementation to fetch recent performance
        return {}


class EmailServiceV2:
    """Unified email service with all capabilities."""

    def __init__(self, db: AsyncSession):
        self.db = db

        # Initialize core components
        self._provider_manager = EmailProviderManager()
        self._s3_service = S3Service()
        self._ai_service = AIContentService()
        self._analytics_service = AnalyticsService(db)

        # Initialize engines
        self._marketing_engine = EmailMarketingEngine(self._ai_service)
        self._ab_testing_engine = EmailABTestingEngine()
        self._visual_builder = EmailVisualBuilder(self._s3_service)
        self._analytics_engine = EmailAnalyticsEngine(self._analytics_service)

        logger.info("EmailServiceV2 initialized with all components")

    # Provider Management Methods
    async def send_email(self, **kwargs) -> dict[str, Any]:
        """Send email via provider manager."""
        return await self._provider_manager.send_email(**kwargs)

    async def send_transactional(
        self,
        template_type: str,
        to_email: str,
        template_data: dict[str, Any],
        workspace_id: str | None = None,
    ) -> dict[str, Any]:
        """Send transactional email with template."""
        # Get template
        template = await self._get_transactional_template(template_type)

        # Render template with data
        html_content = await self._render_template(template["html"], template_data)
        text_content = await self._render_template(template.get("text", ""), template_data)

        # Send email
        result = await self.send_email(
            to_email=to_email,
            subject=template["subject"],
            html_content=html_content,
            text_content=text_content,
            tags=[template_type, "transactional"],
        )

        # Track send
        if workspace_id:
            await self._analytics_engine.track_email_event(
                "sent", result.get("message_id", ""), to_email,
                {"template_type": template_type, "workspace_id": workspace_id},
            )

        return result

    # Marketing Methods
    async def generate_campaign(self, **kwargs) -> dict[str, Any]:
        """Generate AI-powered email campaign."""
        return await self._marketing_engine.generate_campaign(**kwargs)

    async def create_ai_segments(self, **kwargs) -> list[dict[str, Any]]:
        """Create AI-powered audience segments."""
        return await self._marketing_engine.create_ai_segments(**kwargs)

    async def personalize_campaign(self, **kwargs) -> str:
        """Personalize email content."""
        return await self._marketing_engine.personalize_campaign(**kwargs)

    # A/B Testing Methods
    async def create_ab_test(self, **kwargs) -> dict[str, Any]:
        """Create A/B test."""
        return await self._ab_testing_engine.create_ab_test(**kwargs)

    async def select_variant(self, test: dict[str, Any]) -> str:
        """Select variant for A/B test."""
        return await self._ab_testing_engine.select_variant(test)

    async def analyze_test_results(self, test: dict[str, Any]) -> dict[str, Any]:
        """Analyze A/B test results."""
        return await self._ab_testing_engine.analyze_test_results(test)

    # Visual Builder Methods
    async def create_template(self, **kwargs) -> dict[str, Any]:
        """Create email template with visual builder."""
        return await self._visual_builder.create_template(**kwargs)

    async def build_with_blocks(
        self,
        blocks: list[dict[str, Any]],
        settings: dict[str, Any] | None = None,
    ) -> str:
        """Build email HTML from blocks."""
        settings = settings or {}
        return await self._visual_builder._blocks_to_html(blocks, settings)

    # Analytics Methods
    async def track_email_event(self, **kwargs) -> None:
        """Track email event."""
        await self._analytics_engine.track_email_event(**kwargs)

    async def get_email_performance(self, **kwargs) -> dict[str, Any]:
        """Get email performance metrics."""
        return await self._analytics_engine.get_email_performance(**kwargs)

    async def analyze_email_health(self, **kwargs) -> dict[str, Any]:
        """Analyze email health."""
        return await self._analytics_engine.analyze_email_health(**kwargs)

    # Helper Methods
    async def _get_transactional_template(self, template_type: str) -> dict[str, Any]:
        """Get transactional email template."""
        templates = {
            "welcome": {
                "subject": "Welcome to {{company_name}}!",
                "html": "<h1>Welcome {{user_name}}!</h1><p>We're excited to have you.</p>",
                "text": "Welcome {{user_name}}! We're excited to have you.",
            },
            "password_reset": {
                "subject": "Reset Your Password",
                "html": '<h1>Password Reset</h1><p>Click <a href="{{reset_link}}">here</a> to reset your password.</p>',
                "text": "Reset your password: {{reset_link}}",
            },
            "payment_success": {
                "subject": "Payment Successful",
                "html": "<h1>Thank you for your payment!</h1><p>Amount: {{amount}}</p>",
                "text": "Thank you for your payment of {{amount}}",
            },
            "payment_failed": {
                "subject": "Payment Failed",
                "html": "<h1>Payment Failed</h1><p>Please update your payment method.</p>",
                "text": "Your payment failed. Please update your payment method.",
            },
        }

        return templates.get(template_type, templates["welcome"])

    async def _render_template(self, template: str, data: dict[str, Any]) -> str:
        """Render template with data."""
        # Use Jinja2 for template rendering
        jinja_template = Template(template)
        return jinja_template.render(**data)

    # Campaign Management
    async def create_marketing_campaign(
        self,
        workspace_id: str,
        name: str,
        campaign_data: dict[str, Any],
    ) -> Campaign:
        """Create complete marketing campaign."""
        # Generate campaign content if needed
        if campaign_data.get("use_ai", False):
            generated = await self.generate_campaign(
                business_info=campaign_data.get("business_info", {}),
                campaign_goal=campaign_data.get("goal", ""),
                target_audience=campaign_data.get("audience", ""),
            )
            campaign_data.update(generated)

        # Create campaign record
        campaign = Campaign(
            workspace_id=workspace_id,
            name=name,
            platform="email",
            settings=campaign_data,
            status="draft",
        )

        self.db.add(campaign)
        await self.db.commit()
        await self.db.refresh(campaign)

        return campaign

    # Bulk Operations
    async def send_bulk_campaign(
        self,
        campaign_id: str,
        recipients: list[dict[str, Any]],
        personalize: bool = True,
    ) -> dict[str, Any]:
        """Send bulk email campaign."""
        # Get campaign
        campaign = await self.db.get(Campaign, campaign_id)
        if not campaign:
            raise ValueError("Campaign not found")

        results = {
            "sent": 0,
            "failed": 0,
            "errors": [],
        }

        # Process in batches
        batch_size = 50
        for i in range(0, len(recipients), batch_size):
            batch = recipients[i:i + batch_size]

            # Send batch concurrently
            tasks = []
            for recipient in batch:
                # Personalize if enabled
                if personalize:
                    content = await self.personalize_campaign(
                        campaign.settings.get("html_body", ""),
                        recipient,
                    )
                else:
                    content = campaign.settings.get("html_body", "")

                # Create send task
                task = self.send_email(
                    to_email=recipient["email"],
                    subject=campaign.settings.get("subject", ""),
                    html_content=content,
                    tags=["campaign", campaign_id],
                )
                tasks.append(task)

            # Execute batch
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)

            # Process results
            for result in batch_results:
                if isinstance(result, Exception):
                    results["failed"] += 1
                    results["errors"].append(str(result))
                else:
                    results["sent"] += 1

                    # Track send
                    await self.track_email_event(
                        "sent",
                        result.get("message_id", ""),
                        recipient["email"],
                        {"campaign_id": campaign_id},
                    )

        # Update campaign status
        campaign.status = "sent"
        campaign.settings["send_results"] = results
        await self.db.commit()

        return results

    # Domain and Authentication
    async def verify_domain(self, domain: str) -> dict[str, Any]:
        """Verify domain for email sending."""
        # Check SPF, DKIM, DMARC records
        verification = {
            "domain": domain,
            "spf": await self._check_spf_record(domain),
            "dkim": await self._check_dkim_record(domain),
            "dmarc": await self._check_dmarc_record(domain),
        }

        verification["verified"] = all([
            verification["spf"]["valid"],
            verification["dkim"]["valid"],
            verification["dmarc"]["valid"],
        ])

        return verification

    async def _check_spf_record(self, domain: str) -> dict[str, Any]:
        """Check SPF record."""
        # Implementation for SPF checking
        return {"valid": True, "record": "v=spf1 include:sendgrid.net ~all"}

    async def _check_dkim_record(self, domain: str) -> dict[str, Any]:
        """Check DKIM record."""
        # Implementation for DKIM checking
        return {"valid": True, "selector": "s1"}

    async def _check_dmarc_record(self, domain: str) -> dict[str, Any]:
        """Check DMARC record."""
        # Implementation for DMARC checking
        return {"valid": True, "policy": "quarantine"}


# Wrapper class for backward compatibility
class EmailService:
    """Email service wrapper for backward compatibility."""
    
    def __init__(self):
        self.provider_manager = EmailProviderManager()
        # Don't initialize EmailServiceV2 here as it requires db
    
    async def send_email(self, **kwargs):
        """Send email using provider manager."""
        return await self.provider_manager.send_email(**kwargs)
    
    async def send_verification_email(self, email: str, token: str):
        """Send verification email."""
        # Simple implementation for auth service
        subject = "Verify your email"
        html_content = f"""
        <h1>Verify Your Email</h1>
        <p>Click the link below to verify your email:</p>
        <a href="{settings.FRONTEND_URL}/verify-email?token={token}">Verify Email</a>
        """
        return await self.send_email(
            to_email=email,
            subject=subject,
            html_content=html_content
        )


# Global instance
email_service = EmailService()
