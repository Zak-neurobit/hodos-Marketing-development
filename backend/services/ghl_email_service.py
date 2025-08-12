"""
GoHighLevel Email Campaign Service
Multi-channel email campaign management with AI-powered optimization
"""

import asyncio
import httpx
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import re
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from openai import AsyncOpenAI

from ..models.ghl_integration import GHLCampaign, GHLContact
from ..core.config import settings
from ..services.ai_content_service import AIContentService


class GHLEmailService:
    """GoHighLevel Email Campaign Service with AI optimization"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.ai_service = AIContentService()
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.base_url = "https://services.leadconnectorhq.com"
        self.headers = {
            "Authorization": f"Bearer {settings.GHL_API_KEY}",
            "Content-Type": "application/json",
            "Version": "2021-07-28"
        }
    
    async def create_email_campaign(
        self,
        workspace_id: str,
        name: str,
        subject: str,
        content: str,
        from_email: str,
        reply_to: Optional[str] = None,
        tags: Optional[List[str]] = None,
        segment_filters: Optional[Dict[str, Any]] = None,
        schedule_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create email campaign in GHL"""
        
        # Create campaign data
        campaign_data = {
            "name": name,
            "type": "email",
            "subject": subject,
            "content": content,
            "fromEmail": from_email,
            "replyTo": reply_to or from_email,
            "tags": tags or [],
            "scheduleTime": schedule_time.isoformat() if schedule_time else None
        }
        
        try:
            async with httpx.AsyncClient() as client:
                # Create email campaign workflow
                response = await client.post(
                    f"{self.base_url}/campaigns",
                    headers=self.headers,
                    json=campaign_data
                )
                
                if response.status_code == 201:
                    ghl_campaign = response.json()
                    
                    # Store in local database
                    db_campaign = GHLCampaign(
                        workspace_id=workspace_id,
                        name=name,
                        message=content,
                        ghl_workflow_id=ghl_campaign.get("id"),
                        tags=tags or [],
                        segment_filters=segment_filters or {},
                        settings={
                            "type": "email",
                            "subject": subject,
                            "from_email": from_email,
                            "reply_to": reply_to
                        },
                        schedule_time=schedule_time
                    )
                    
                    self.db.add(db_campaign)
                    await self.db.commit()
                    await self.db.refresh(db_campaign)
                    
                    return {
                        "campaign": db_campaign,
                        "ghl_response": ghl_campaign
                    }
                else:
                    logger.error(f"GHL email campaign creation failed: {response.text}")
                    raise Exception(f"Failed to create email campaign: {response.text}")
                    
        except Exception as e:
            logger.error(f"Error creating email campaign: {e}")
            raise
    
    async def send_email_campaign(
        self,
        campaign_id: str,
        contact_filters: Optional[Dict[str, Any]] = None,
        test_mode: bool = False
    ) -> Dict[str, Any]:
        """Send email campaign to contacts"""
        
        # Get campaign
        campaign = await self.db.get(GHLCampaign, campaign_id)
        if not campaign:
            raise ValueError("Campaign not found")
        
        # Get contacts based on filters
        contacts = await self._get_campaign_contacts(
            workspace_id=campaign.workspace_id,
            filters=contact_filters or {},
            tags=campaign.tags
        )
        
        if test_mode:
            # Send to first 5 contacts only
            contacts = contacts[:5]
        
        try:
            async with httpx.AsyncClient() as client:
                # Trigger email campaign workflow
                response = await client.post(
                    f"{self.base_url}/workflows/{campaign.ghl_workflow_id}/trigger",
                    headers=self.headers,
                    json={
                        "contacts": [c.ghl_id for c in contacts],
                        "testMode": test_mode
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    
                    # Update campaign stats
                    campaign.total_recipients = len(contacts)
                    campaign.status = "sending"
                    campaign.started_at = datetime.utcnow()
                    
                    await self.db.commit()
                    
                    return {
                        "status": "sent",
                        "recipients": len(contacts),
                        "ghl_response": result
                    }
                else:
                    logger.error(f"GHL email send failed: {response.text}")
                    raise Exception(f"Failed to send email campaign: {response.text}")
                    
        except Exception as e:
            logger.error(f"Error sending email campaign: {e}")
            raise
    
    async def generate_email_content(
        self,
        business_info: Dict[str, Any],
        campaign_goal: str,
        target_audience: str,
        tone: str = "professional",
        include_images: bool = False
    ) -> Dict[str, Any]:
        """Generate AI-optimized email content"""
        
        prompt = f"""
        Create a high-converting email campaign for:
        
        Business: {business_info.get('name', 'Business')}
        Industry: {business_info.get('industry', 'General')}
        Goal: {campaign_goal}
        Audience: {target_audience}
        Tone: {tone}
        
        Generate:
        1. Subject line (compelling, under 50 chars)
        2. Preview text (engaging hook, under 90 chars)
        3. Email content (HTML format, mobile-optimized)
        4. Call-to-action suggestions
        5. A/B test variations for subject line
        
        Make it conversion-focused and personalized.
        """
        
        try:
            response = await self.client.chat.completions.create(
                model="gpt-4-turbo-preview",
                messages=[
                    {"role": "system", "content": "You are an expert email marketing specialist who creates high-converting campaigns."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=2000
            )
            
            content = response.choices[0].message.content
            
            # Parse AI response into structured format
            email_content = self._parse_email_content(content)
            
            # Generate images if requested
            if include_images:
                email_content["images"] = await self._generate_email_images(
                    business_info=business_info,
                    campaign_goal=campaign_goal
                )
            
            return email_content
            
        except Exception as e:
            logger.error(f"Error generating email content: {e}")
            raise
    
    async def optimize_send_time(
        self,
        contact_ids: List[str],
        timezone_preference: str = "recipient"
    ) -> Dict[str, datetime]:
        """Optimize email send time for each contact"""
        
        send_times = {}
        
        try:
            # Get contact data and engagement history
            contacts_query = select(GHLContact).where(
                GHLContact.ghl_id.in_(contact_ids)
            )
            result = await self.db.execute(contacts_query)
            contacts = result.scalars().all()
            
            for contact in contacts:
                # Use AI to predict optimal send time
                optimal_time = await self._predict_optimal_send_time(contact)
                send_times[contact.ghl_id] = optimal_time
            
            return send_times
            
        except Exception as e:
            logger.error(f"Error optimizing send times: {e}")
            return {}
    
    async def track_email_performance(
        self,
        campaign_id: str
    ) -> Dict[str, Any]:
        """Track email campaign performance metrics"""
        
        try:
            campaign = await self.db.get(GHLCampaign, campaign_id)
            if not campaign:
                raise ValueError("Campaign not found")
            
            async with httpx.AsyncClient() as client:
                # Get campaign analytics from GHL
                response = await client.get(
                    f"{self.base_url}/campaigns/{campaign.ghl_workflow_id}/analytics",
                    headers=self.headers
                )
                
                if response.status_code == 200:
                    analytics = response.json()
                    
                    return {
                        "campaign_id": campaign_id,
                        "total_sent": analytics.get("sent", 0),
                        "total_delivered": analytics.get("delivered", 0),
                        "total_opened": analytics.get("opened", 0),
                        "total_clicked": analytics.get("clicked", 0),
                        "total_replied": analytics.get("replied", 0),
                        "bounce_rate": analytics.get("bounceRate", 0),
                        "open_rate": analytics.get("openRate", 0),
                        "click_rate": analytics.get("clickRate", 0),
                        "conversion_rate": analytics.get("conversionRate", 0),
                        "revenue_generated": analytics.get("revenue", 0)
                    }
                else:
                    logger.error(f"Failed to get email analytics: {response.text}")
                    return {}
                    
        except Exception as e:
            logger.error(f"Error tracking email performance: {e}")
            return {}
    
    # Private helper methods
    
    async def _get_campaign_contacts(
        self,
        workspace_id: str,
        filters: Dict[str, Any],
        tags: List[str]
    ) -> List[GHLContact]:
        """Get contacts for campaign based on filters"""
        
        query = select(GHLContact).where(
            GHLContact.workspace_id == workspace_id,
            GHLContact.is_active == True,
            GHLContact.do_not_contact == False
        )
        
        # Apply tag filters
        if tags:
            query = query.where(GHLContact.tags.contains(tags))
        
        # Apply custom filters
        if filters.get("email_domain"):
            query = query.where(
                GHLContact.email.like(f"%{filters['email_domain']}%")
            )
        
        if filters.get("created_after"):
            query = query.where(
                GHLContact.created_at >= filters["created_after"]
            )
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    def _parse_email_content(self, ai_content: str) -> Dict[str, Any]:
        """Parse AI-generated email content into structured format"""
        
        # Basic parsing - in production, use more sophisticated parsing
        content = {
            "subject": "Your Personalized Campaign",
            "preview_text": "Exclusive opportunity inside...",
            "html_content": ai_content,
            "text_content": re.sub(r'<[^>]+>', '', ai_content),
            "cta_suggestions": ["Learn More", "Get Started", "Claim Offer"],
            "subject_variations": [
                "Your Personalized Campaign",
                "Exclusive Opportunity Inside",
                "Don't Miss This Special Offer"
            ]
        }
        
        return content
    
    async def _generate_email_images(
        self,
        business_info: Dict[str, Any],
        campaign_goal: str
    ) -> List[str]:
        """Generate images for email campaign using DALL-E"""
        
        # This would integrate with DALL-E image generation
        # Placeholder for now
        return []
    
    async def _predict_optimal_send_time(
        self,
        contact: GHLContact
    ) -> datetime:
        """Predict optimal send time for individual contact"""
        
        # Use contact's timezone and engagement history
        # For now, return a default optimal time
        base_time = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
        
        # Add 1 day to schedule for next business day
        return base_time + timedelta(days=1)