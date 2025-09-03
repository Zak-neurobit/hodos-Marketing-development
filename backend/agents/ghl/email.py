"""GHL Email Marketing Module

Handles all email campaign creation, bulk sending, drip sequences, and template management.
Provides comprehensive email automation with delivery tracking and personalization.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx
from langchain_core.tools import tool
from loguru import logger
from sqlalchemy import and_, desc, select

from core.config import settings
from core.monitoring import capture_exception, increment_counter
from models.ghl_integration import (
    GHLCampaign, GHLMessage, CampaignStatus, MessageStatus
)

from .base import BaseGHLAgent


class GHLEmailAgent(BaseGHLAgent):
    """Email marketing agent for GHL integration"""

    @tool
    async def create_email_campaign(
        self,
        workspace_id: str,
        campaign_name: str,
        subject: str,
        body: str,
        target_tags: List[str],
        schedule_time: Optional[str] = None,
        personalization: bool = True,
        testing_mode: bool = False,
        template_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create an email marketing campaign with GHL integration.
        
        Args:
            workspace_id: Target workspace ID
            campaign_name: Name for the email campaign
            subject: Email subject line
            body: Email body content (HTML supported)
            target_tags: List of contact tags to target
            schedule_time: Optional schedule time (ISO format)
            personalization: Enable message personalization
            testing_mode: Run in test mode without sending
            template_id: Optional GHL template ID to use
        
        Returns:
            Dict with campaign creation results and tracking info
        """
        try:
            logger.info(f"Creating email campaign: {campaign_name} for workspace {workspace_id}")
            
            # Create campaign in database
            campaign = GHLCampaign(
                workspace_id=workspace_id,
                name=campaign_name,
                message=body,
                tags=target_tags,
                ghl_location_id=self.location_id,
                status=CampaignStatus.DRAFT,
                schedule_time=datetime.fromisoformat(schedule_time) if schedule_time else None,
                settings={
                    "personalization_enabled": personalization,
                    "testing_mode": testing_mode,
                    "message_type": "email",
                    "subject": subject,
                    "template_id": template_id
                }
            )
            
            self.session.add(campaign)
            await self.session.flush()
            
            # Get contacts with target tags
            contacts = await self._get_contacts_by_tags(workspace_id, target_tags)
            campaign.total_recipients = len(contacts)
            
            # Create GHL workflow for the campaign
            workflow_data = {
                "name": f"Email Campaign: {campaign_name}",
                "locationId": self.location_id,
                "status": "draft",
                "triggers": [{
                    "type": "tag_added",
                    "filters": {"tags": target_tags}
                }],
                "actions": [{
                    "type": "send_email",
                    "name": campaign_name,
                    "settings": {
                        "subject": subject,
                        "body": body,
                        "delay": 0,
                        "templateId": template_id
                    }
                }]
            }
            
            # Create workflow via GHL API
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/workflows",
                    headers=self.headers,
                    json=workflow_data,
                    timeout=30
                )
                
                if response.status_code == 429:
                    await asyncio.sleep(60)
                    # Retry once
                    response = await client.post(
                        f"{self.base_url}/workflows",
                        headers=self.headers,
                        json=workflow_data,
                        timeout=30
                    )
                
                if not response.is_success:
                    logger.error(f"Failed to create GHL email workflow: {response.text}")
                    raise Exception(f"GHL workflow creation failed: {response.text}")
                
                workflow_result = response.json()
                campaign.ghl_workflow_id = workflow_result.get("id")
            
            # Update campaign status
            if schedule_time:
                campaign.status = CampaignStatus.SCHEDULED
            else:
                campaign.status = CampaignStatus.DRAFT
            
            await self.session.commit()
            
            self.automation_metrics["workflows_created"] += 1
            increment_counter("email_campaigns_created")
            
            return {
                "success": True,
                "campaign_id": str(campaign.id),
                "ghl_workflow_id": campaign.ghl_workflow_id,
                "recipients": len(contacts),
                "status": campaign.status.value,
                "message": "Email campaign created successfully",
                "scheduled_time": schedule_time,
                "testing_mode": testing_mode,
                "subject": subject
            }
            
        except Exception as e:
            logger.error(f"Failed to create email campaign: {e}")
            capture_exception(e)
            await self.session.rollback()
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create email campaign"
            }

    @tool
    async def send_bulk_email(
        self,
        workspace_id: str,
        contact_ids: List[str],
        subject: str,
        body: str,
        personalization: bool = True,
        send_immediately: bool = True,
        rate_limit_delay: int = 2,
        template_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send email messages to multiple contacts with rate limiting and tracking.
        
        Args:
            workspace_id: Target workspace ID
            contact_ids: List of GHL contact IDs
            subject: Email subject line
            body: Email body content (HTML supported)
            personalization: Enable message personalization
            send_immediately: Send now or queue for later
            rate_limit_delay: Delay between sends in seconds
            template_id: Optional GHL template ID to use
        
        Returns:
            Dict with send results and delivery tracking
        """
        try:
            logger.info(f"Sending bulk email to {len(contact_ids)} contacts")
            
            if not contact_ids:
                raise ValueError("No contacts provided")
            
            # Create tracking record
            campaign = GHLCampaign(
                workspace_id=workspace_id,
                name=f"Bulk Email - {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                message=body,
                total_recipients=len(contact_ids),
                status=CampaignStatus.SENDING if send_immediately else CampaignStatus.SCHEDULED,
                settings={
                    "bulk_send": True,
                    "personalization_enabled": personalization,
                    "rate_limit_delay": rate_limit_delay,
                    "subject": subject,
                    "template_id": template_id,
                    "message_type": "email"
                }
            )
            
            self.session.add(campaign)
            await self.session.flush()
            
            results = {
                "campaign_id": str(campaign.id),
                "total_contacts": len(contact_ids),
                "sent": 0,
                "failed": 0,
                "delivery_status": {},
                "errors": []
            }
            
            if send_immediately:
                # Send messages with rate limiting
                for i, contact_id in enumerate(contact_ids):
                    try:
                        # Rate limiting
                        if i > 0:
                            await asyncio.sleep(rate_limit_delay)
                        
                        # Get contact details for personalization
                        contact_data = await self._get_contact_details(contact_id)
                        if not contact_data:
                            results["errors"].append(f"Contact {contact_id} not found")
                            results["failed"] += 1
                            continue
                        
                        if not contact_data.get("email"):
                            results["errors"].append(f"Contact {contact_id} has no email address")
                            results["failed"] += 1
                            continue
                        
                        # Personalize message if enabled
                        final_subject = subject
                        final_body = body
                        if personalization and contact_data.get("firstName"):
                            final_subject = subject.replace("{{firstName}}", contact_data["firstName"])
                            final_subject = final_subject.replace("{{first_name}}", contact_data["firstName"])
                            final_body = body.replace("{{firstName}}", contact_data["firstName"])
                            final_body = final_body.replace("{{first_name}}", contact_data["firstName"])
                        
                        # Send email via GHL service
                        email_result = await self.ghl_service.send_single_email(
                            workspace_id=workspace_id,
                            email_address=contact_data.get("email"),
                            subject=final_subject,
                            body=final_body,
                            contact_id=contact_id,
                            template_id=template_id
                        )
                        
                        results["sent"] += 1
                        results["delivery_status"][contact_id] = {
                            "status": "sent",
                            "message_id": email_result.ghl_message_id if hasattr(email_result, 'ghl_message_id') else None,
                            "timestamp": datetime.now().isoformat()
                        }
                        
                    except Exception as contact_error:
                        logger.error(f"Failed to send email to contact {contact_id}: {contact_error}")
                        results["failed"] += 1
                        results["errors"].append(f"Contact {contact_id}: {str(contact_error)}")
                
                # Update campaign stats
                campaign.total_sent = results["sent"]
                campaign.total_failed = results["failed"]
                campaign.status = CampaignStatus.COMPLETED
                campaign.completed_at = datetime.now()
            
            await self.session.commit()
            
            increment_counter("bulk_email_sent", results["sent"])
            
            results.update({
                "success": True,
                "message": f"Bulk email completed: {results['sent']} sent, {results['failed']} failed"
            })
            
            return results
            
        except Exception as e:
            logger.error(f"Bulk email send failed: {e}")
            capture_exception(e)
            await self.session.rollback()
            return {
                "success": False,
                "error": str(e),
                "message": "Bulk email send failed"
            }

    @tool
    async def schedule_email_drip_sequence(
        self,
        workspace_id: str,
        sequence_name: str,
        emails: List[Dict[str, Any]],
        target_tags: List[str],
        trigger_event: str = "tag_added",
        timezone: str = "UTC"
    ) -> Dict[str, Any]:
        """
        Schedule automated email drip sequence with timing and triggers.
        
        Args:
            workspace_id: Target workspace ID
            sequence_name: Name for the drip sequence
            emails: List of emails with timing (delay_days, delay_hours, subject, body)
            target_tags: Contact tags that trigger the sequence
            trigger_event: Event that starts the sequence
            timezone: Timezone for scheduling
        
        Returns:
            Dict with sequence creation results and workflow ID
        """
        try:
            logger.info(f"Creating email drip sequence: {sequence_name}")
            
            # Validate emails
            if not emails or len(emails) == 0:
                raise ValueError("At least one email is required for drip sequence")
            
            for i, email in enumerate(emails):
                if not email.get("subject"):
                    raise ValueError(f"Email {i+1} is missing subject")
                if not email.get("body"):
                    raise ValueError(f"Email {i+1} is missing body content")
            
            # Create campaign record
            campaign = GHLCampaign(
                workspace_id=workspace_id,
                name=sequence_name,
                message=f"Drip sequence with {len(emails)} emails",
                tags=target_tags,
                ghl_location_id=self.location_id,
                status=CampaignStatus.SCHEDULED,
                timezone=timezone,
                settings={
                    "sequence_type": "drip",
                    "message_count": len(emails),
                    "trigger_event": trigger_event,
                    "emails": emails,
                    "message_type": "email"
                }
            )
            
            self.session.add(campaign)
            await self.session.flush()
            
            # Build GHL workflow actions with delays
            workflow_actions = []
            
            for i, email in enumerate(emails):
                delay_minutes = 0
                
                # Calculate total delay in minutes
                if email.get("delay_days"):
                    delay_minutes += email["delay_days"] * 24 * 60
                if email.get("delay_hours"):
                    delay_minutes += email["delay_hours"] * 60
                if email.get("delay_minutes"):
                    delay_minutes += email["delay_minutes"]
                
                # Add delay action (except for first email)
                if i > 0 or delay_minutes > 0:
                    workflow_actions.append({
                        "type": "delay",
                        "delayType": "minutes",
                        "delayValue": delay_minutes
                    })
                
                # Add email action
                workflow_actions.append({
                    "type": "send_email",
                    "name": f"{sequence_name} - Email {i+1}",
                    "settings": {
                        "subject": email["subject"],
                        "body": email["body"],
                        "templateId": email.get("template_id")
                    }
                })
            
            # Create GHL workflow
            workflow_data = {
                "name": sequence_name,
                "locationId": self.location_id,
                "status": "published",
                "triggers": [{
                    "type": trigger_event,
                    "filters": {
                        "tags": target_tags
                    }
                }],
                "actions": workflow_actions
            }
            
            # Create workflow via GHL API
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/workflows",
                    headers=self.headers,
                    json=workflow_data,
                    timeout=30
                )
                
                if response.status_code == 429:
                    await asyncio.sleep(60)
                    # Retry once
                    response = await client.post(
                        f"{self.base_url}/workflows",
                        headers=self.headers,
                        json=workflow_data,
                        timeout=30
                    )
                
                if not response.is_success:
                    logger.error(f"Failed to create GHL email drip workflow: {response.text}")
                    raise Exception(f"GHL workflow creation failed: {response.text}")
                
                workflow_result = response.json()
                campaign.ghl_workflow_id = workflow_result.get("id")
            
            # Get potential recipients
            contacts = await self._get_contacts_by_tags(workspace_id, target_tags)
            campaign.total_recipients = len(contacts)
            
            await self.session.commit()
            
            increment_counter("email_drip_sequences_created")
            
            return {
                "success": True,
                "campaign_id": str(campaign.id),
                "ghl_workflow_id": campaign.ghl_workflow_id,
                "sequence_name": sequence_name,
                "email_count": len(emails),
                "potential_recipients": len(contacts),
                "trigger_event": trigger_event,
                "status": "active",
                "message": "Email drip sequence created and activated"
            }
            
        except Exception as e:
            logger.error(f"Failed to create email drip sequence: {e}")
            capture_exception(e)
            await self.session.rollback()
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create email drip sequence"
            }

    @tool
    async def track_email_engagement(
        self,
        workspace_id: str,
        campaign_id: Optional[str] = None,
        time_window_days: int = 30,
        update_from_ghl: bool = True
    ) -> Dict[str, Any]:
        """
        Track email engagement metrics including opens, clicks, and conversions.
        
        Args:
            workspace_id: Target workspace ID
            campaign_id: Specific campaign to track
            time_window_days: Days to look back for tracking
            update_from_ghl: Fetch latest status from GHL API
        
        Returns:
            Dict with engagement metrics and analytics
        """
        try:
            logger.info(f"Tracking email engagement for workspace {workspace_id}")
            
            # Build query for messages to track
            query = select(GHLMessage).where(
                GHLMessage.workspace_id == workspace_id,
                GHLMessage.message_type == "email",
                GHLMessage.created_at >= datetime.now() - timedelta(days=time_window_days)
            )
            
            if campaign_id:
                query = query.where(GHLMessage.campaign_id == campaign_id)
            
            # Get messages from database
            result = await self.session.execute(query)
            messages = result.scalars().all()
            
            if not messages:
                return {
                    "success": True,
                    "message": "No email messages found to track",
                    "total_tracked": 0
                }
            
            engagement_results = {
                "total_tracked": len(messages),
                "engagement_stats": {
                    "sent": 0,
                    "delivered": 0,
                    "opened": 0,
                    "clicked": 0,
                    "bounced": 0,
                    "unsubscribed": 0
                },
                "engagement_rates": {},
                "message_details": {},
                "updated_count": 0
            }
            
            # Update engagement data from GHL API if requested
            if update_from_ghl:
                for message in messages:
                    if not message.ghl_message_id:
                        continue
                    
                    try:
                        # Get message engagement from GHL
                        async with httpx.AsyncClient() as client:
                            response = await client.get(
                                f"{self.base_url}/conversations/messages/{message.ghl_message_id}/engagement",
                                headers=self.headers,
                                timeout=30
                            )
                            
                            if response.is_success:
                                engagement_data = response.json()
                                
                                # Update engagement metrics
                                if engagement_data.get("opened"):
                                    await self._add_contact_tag(message.ghl_contact_id, "email_opened")
                                
                                if engagement_data.get("clicked"):
                                    await self._add_contact_tag(message.ghl_contact_id, "email_clicked")
                                
                                if engagement_data.get("bounced"):
                                    message.status = MessageStatus.FAILED
                                
                                engagement_results["updated_count"] += 1
                                
                                # Small delay to avoid rate limits
                                await asyncio.sleep(0.5)
                            
                    except Exception as msg_error:
                        logger.warning(f"Failed to update message {message.ghl_message_id}: {msg_error}")
                        continue
            
            # Compile engagement statistics
            for message in messages:
                # Get contact to check engagement tags
                contact_data = await self._get_contact_details(message.ghl_contact_id)
                if not contact_data:
                    continue
                
                tags = contact_data.get("tags", [])
                
                engagement_results["engagement_stats"]["sent"] += 1
                
                if message.status == MessageStatus.DELIVERED:
                    engagement_results["engagement_stats"]["delivered"] += 1
                elif message.status == MessageStatus.FAILED:
                    engagement_results["engagement_stats"]["bounced"] += 1
                
                if "email_opened" in tags:
                    engagement_results["engagement_stats"]["opened"] += 1
                
                if "email_clicked" in tags:
                    engagement_results["engagement_stats"]["clicked"] += 1
                
                if "email_unsubscribed" in tags:
                    engagement_results["engagement_stats"]["unsubscribed"] += 1
                
                engagement_results["message_details"][str(message.id)] = {
                    "ghl_message_id": message.ghl_message_id,
                    "contact_id": message.ghl_contact_id,
                    "status": message.status.value,
                    "sent_at": message.sent_at.isoformat() if message.sent_at else None,
                    "opened": "email_opened" in tags,
                    "clicked": "email_clicked" in tags,
                    "unsubscribed": "email_unsubscribed" in tags
                }
            
            await self.session.commit()
            
            # Calculate engagement rates
            total_sent = engagement_results["engagement_stats"]["sent"]
            if total_sent > 0:
                engagement_results["engagement_rates"] = {
                    "delivery_rate": round((engagement_results["engagement_stats"]["delivered"] / total_sent) * 100, 2),
                    "open_rate": round((engagement_results["engagement_stats"]["opened"] / total_sent) * 100, 2),
                    "click_rate": round((engagement_results["engagement_stats"]["clicked"] / total_sent) * 100, 2),
                    "bounce_rate": round((engagement_results["engagement_stats"]["bounced"] / total_sent) * 100, 2),
                    "unsubscribe_rate": round((engagement_results["engagement_stats"]["unsubscribed"] / total_sent) * 100, 2)
                }
            
            engagement_results.update({
                "success": True,
                "message": f"Tracked {len(messages)} email messages, updated {engagement_results['updated_count']} engagement records"
            })
            
            return engagement_results
            
        except Exception as e:
            logger.error(f"Email engagement tracking failed: {e}")
            capture_exception(e)
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to track email engagement"
            }

    @tool
    async def manage_email_templates(
        self,
        workspace_id: str,
        action: str,
        template_name: Optional[str] = None,
        template_content: Optional[Dict[str, Any]] = None,
        template_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Manage email templates in GHL - create, update, delete, or list templates.
        
        Args:
            workspace_id: Target workspace ID
            action: Action to perform (create, update, delete, list, get)
            template_name: Name for the template
            template_content: Template content with subject and body
            template_id: Template ID for update/delete/get operations
        
        Returns:
            Dict with template management results
        """
        try:
            logger.info(f"Managing email template: {action} for workspace {workspace_id}")
            
            if action == "list":
                # List all templates
                async with httpx.AsyncClient() as client:
                    response = await client.get(
                        f"{self.base_url}/locations/{self.location_id}/templates",
                        headers=self.headers,
                        params={"type": "email"},
                        timeout=30
                    )
                    
                    if response.is_success:
                        templates = response.json().get("templates", [])
                        return {
                            "success": True,
                            "templates": templates,
                            "count": len(templates),
                            "message": f"Found {len(templates)} email templates"
                        }
                    else:
                        return {
                            "success": False,
                            "error": f"Failed to list templates: {response.text}",
                            "templates": []
                        }
                        
            elif action == "create":
                if not template_name or not template_content:
                    raise ValueError("Template name and content are required for creation")
                
                template_data = {
                    "name": template_name,
                    "type": "email",
                    "subject": template_content.get("subject", ""),
                    "body": template_content.get("body", ""),
                    "locationId": self.location_id
                }
                
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        f"{self.base_url}/templates",
                        headers=self.headers,
                        json=template_data,
                        timeout=30
                    )
                    
                    if response.is_success:
                        template_result = response.json()
                        increment_counter("email_templates_created")
                        return {
                            "success": True,
                            "template_id": template_result.get("id"),
                            "template": template_result,
                            "message": f"Email template '{template_name}' created successfully"
                        }
                    else:
                        return {
                            "success": False,
                            "error": f"Failed to create template: {response.text}"
                        }
                        
            elif action == "update":
                if not template_id or not template_content:
                    raise ValueError("Template ID and content are required for update")
                
                update_data = {
                    "subject": template_content.get("subject"),
                    "body": template_content.get("body")
                }
                
                async with httpx.AsyncClient() as client:
                    response = await client.put(
                        f"{self.base_url}/templates/{template_id}",
                        headers=self.headers,
                        json=update_data,
                        timeout=30
                    )
                    
                    if response.is_success:
                        template_result = response.json()
                        return {
                            "success": True,
                            "template": template_result,
                            "message": f"Template {template_id} updated successfully"
                        }
                    else:
                        return {
                            "success": False,
                            "error": f"Failed to update template: {response.text}"
                        }
                        
            elif action == "delete":
                if not template_id:
                    raise ValueError("Template ID is required for deletion")
                
                async with httpx.AsyncClient() as client:
                    response = await client.delete(
                        f"{self.base_url}/templates/{template_id}",
                        headers=self.headers,
                        timeout=30
                    )
                    
                    if response.is_success:
                        return {
                            "success": True,
                            "message": f"Template {template_id} deleted successfully"
                        }
                    else:
                        return {
                            "success": False,
                            "error": f"Failed to delete template: {response.text}"
                        }
                        
            else:
                return {
                    "success": False,
                    "error": f"Unsupported action: {action}. Use: create, update, delete, list"
                }
                
        except Exception as e:
            logger.error(f"Email template management failed: {e}")
            capture_exception(e)
            return {
                "success": False,
                "error": str(e),
                "message": f"Failed to {action} email template"
            }

    # Email Helper methods
    async def _send_email_confirmation(self, email: str, content: str, booking: Dict) -> Dict[str, Any]:
        """Send email confirmation for booking"""
        try:
            subject = f"Booking Confirmation - {booking.get('title', 'Your Appointment')}"
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/conversations/messages",
                    headers=self.headers,
                    json={
                        "type": "Email",
                        "contactId": booking.get("contact_id"),
                        "subject": subject,
                        "body": content,
                        "locationId": self.location_id
                    },
                    timeout=30
                )
                
                return {
                    "success": response.is_success,
                    "message_id": response.json().get("id") if response.is_success else None,
                    "error": response.text if not response.is_success else None
                }
        except Exception as e:
            logger.error(f"Failed to send email confirmation: {e}")
            return {"success": False, "error": str(e)}

    async def _send_email_reminder(self, email: str, content: str, appointment: Dict) -> Dict[str, Any]:
        """Send email reminder for appointment"""
        try:
            subject = f"Reminder: {appointment.get('title', 'Your Appointment')}"
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/conversations/messages",
                    headers=self.headers,
                    json={
                        "type": "Email",
                        "contactId": appointment.get("contact_id"),
                        "subject": subject,
                        "body": content,
                        "locationId": self.location_id
                    },
                    timeout=30
                )
                
                return {
                    "success": response.is_success,
                    "message_id": response.json().get("id") if response.is_success else None,
                    "error": response.text if not response.is_success else None
                }
        except Exception as e:
            logger.error(f"Failed to send email reminder: {e}")
            return {"success": False, "error": str(e)}