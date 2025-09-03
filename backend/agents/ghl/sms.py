"""GHL SMS Marketing Module

Handles all SMS campaign creation, bulk sending, drip sequences, and reply management.
Provides comprehensive SMS automation with delivery tracking and personalization.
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


class GHLSMSAgent(BaseGHLAgent):
    """SMS automation agent for GHL integration"""

    @tool
    async def create_sms_campaign(
        self,
        workspace_id: str,
        campaign_name: str,
        message: str,
        target_tags: List[str],
        schedule_time: Optional[str] = None,
        personalization: bool = True,
        testing_mode: bool = False
    ) -> Dict[str, Any]:
        """
        Create an SMS marketing campaign with GHL integration.
        
        Args:
            workspace_id: Target workspace ID
            campaign_name: Name for the SMS campaign
            message: SMS message content (max 320 chars)
            target_tags: List of contact tags to target
            schedule_time: Optional schedule time (ISO format)
            personalization: Enable message personalization
            testing_mode: Run in test mode without sending
        
        Returns:
            Dict with campaign creation results and tracking info
        """
        try:
            # Validate message length
            if len(message) > 320:
                raise ValueError("SMS message cannot exceed 320 characters")
            
            logger.info(f"Creating SMS campaign: {campaign_name} for workspace {workspace_id}")
            
            # Create campaign in database
            campaign = GHLCampaign(
                workspace_id=workspace_id,
                name=campaign_name,
                message=message,
                tags=target_tags,
                ghl_location_id=self.location_id,
                status=CampaignStatus.DRAFT,
                schedule_time=datetime.fromisoformat(schedule_time) if schedule_time else None,
                settings={
                    "personalization_enabled": personalization,
                    "testing_mode": testing_mode,
                    "message_type": "sms"
                }
            )
            
            self.session.add(campaign)
            await self.session.flush()
            
            # Get contacts with target tags
            contacts = await self._get_contacts_by_tags(workspace_id, target_tags)
            campaign.total_recipients = len(contacts)
            
            # Create GHL workflow for the campaign
            workflow_data = {
                "name": f"SMS Campaign: {campaign_name}",
                "locationId": self.location_id,
                "status": "draft",
                "triggers": [{
                    "type": "tag_added",
                    "filters": {"tags": target_tags}
                }],
                "actions": [{
                    "type": "send_sms",
                    "message": message,
                    "delay": 0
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
                    logger.error(f"Failed to create GHL workflow: {response.text}")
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
            increment_counter("sms_campaigns_created")
            
            return {
                "success": True,
                "campaign_id": str(campaign.id),
                "ghl_workflow_id": campaign.ghl_workflow_id,
                "recipients": len(contacts),
                "status": campaign.status.value,
                "message": "SMS campaign created successfully",
                "scheduled_time": schedule_time,
                "testing_mode": testing_mode
            }
            
        except Exception as e:
            logger.error(f"Failed to create SMS campaign: {e}")
            capture_exception(e)
            await self.session.rollback()
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create SMS campaign"
            }

    @tool
    async def send_bulk_sms(
        self,
        workspace_id: str,
        contact_ids: List[str],
        message: str,
        personalization: bool = True,
        send_immediately: bool = True,
        rate_limit_delay: int = 1
    ) -> Dict[str, Any]:
        """
        Send SMS messages to multiple contacts with rate limiting and tracking.
        
        Args:
            workspace_id: Target workspace ID
            contact_ids: List of GHL contact IDs
            message: SMS message content
            personalization: Enable message personalization
            send_immediately: Send now or queue for later
            rate_limit_delay: Delay between sends in seconds
        
        Returns:
            Dict with send results and delivery tracking
        """
        try:
            logger.info(f"Sending bulk SMS to {len(contact_ids)} contacts")
            
            # Validate message
            if len(message) > 320:
                raise ValueError("SMS message cannot exceed 320 characters")
            
            if not contact_ids:
                raise ValueError("No contacts provided")
            
            # Create tracking record
            campaign = GHLCampaign(
                workspace_id=workspace_id,
                name=f"Bulk SMS - {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                message=message,
                total_recipients=len(contact_ids),
                status=CampaignStatus.SENDING if send_immediately else CampaignStatus.SCHEDULED,
                settings={
                    "bulk_send": True,
                    "personalization_enabled": personalization,
                    "rate_limit_delay": rate_limit_delay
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
                        
                        # Personalize message if enabled
                        final_message = message
                        if personalization and contact_data.get("firstName"):
                            final_message = message.replace("{{firstName}}", contact_data["firstName"])
                            final_message = final_message.replace("{{first_name}}", contact_data["firstName"])
                        
                        # Send SMS via GHL service
                        sms_result = await self.ghl_service.send_single_sms(
                            workspace_id=workspace_id,
                            phone_number=contact_data.get("phone"),
                            message=final_message,
                            contact_id=contact_id
                        )
                        
                        results["sent"] += 1
                        results["delivery_status"][contact_id] = {
                            "status": "sent",
                            "message_id": sms_result.ghl_message_id,
                            "timestamp": datetime.now().isoformat()
                        }
                        
                    except Exception as contact_error:
                        logger.error(f"Failed to send SMS to contact {contact_id}: {contact_error}")
                        results["failed"] += 1
                        results["errors"].append(f"Contact {contact_id}: {str(contact_error)}")
                
                # Update campaign stats
                campaign.total_sent = results["sent"]
                campaign.total_failed = results["failed"]
                campaign.status = CampaignStatus.COMPLETED
                campaign.completed_at = datetime.now()
            
            await self.session.commit()
            
            increment_counter("bulk_sms_sent", results["sent"])
            
            results.update({
                "success": True,
                "message": f"Bulk SMS completed: {results['sent']} sent, {results['failed']} failed"
            })
            
            return results
            
        except Exception as e:
            logger.error(f"Bulk SMS send failed: {e}")
            capture_exception(e)
            await self.session.rollback()
            return {
                "success": False,
                "error": str(e),
                "message": "Bulk SMS send failed"
            }

    @tool
    async def schedule_sms_drip_sequence(
        self,
        workspace_id: str,
        sequence_name: str,
        messages: List[Dict[str, Any]],
        target_tags: List[str],
        trigger_event: str = "tag_added",
        timezone: str = "UTC"
    ) -> Dict[str, Any]:
        """
        Schedule automated SMS drip sequence with timing and triggers.
        
        Args:
            workspace_id: Target workspace ID
            sequence_name: Name for the drip sequence
            messages: List of messages with timing (delay_days, delay_hours, message)
            target_tags: Contact tags that trigger the sequence
            trigger_event: Event that starts the sequence
            timezone: Timezone for scheduling
        
        Returns:
            Dict with sequence creation results and workflow ID
        """
        try:
            logger.info(f"Creating SMS drip sequence: {sequence_name}")
            
            # Validate messages
            if not messages or len(messages) == 0:
                raise ValueError("At least one message is required for drip sequence")
            
            for i, msg in enumerate(messages):
                if not msg.get("message"):
                    raise ValueError(f"Message {i+1} is missing content")
                if len(msg["message"]) > 320:
                    raise ValueError(f"Message {i+1} exceeds 320 character limit")
            
            # Create campaign record
            campaign = GHLCampaign(
                workspace_id=workspace_id,
                name=sequence_name,
                message=f"Drip sequence with {len(messages)} messages",
                tags=target_tags,
                ghl_location_id=self.location_id,
                status=CampaignStatus.SCHEDULED,
                timezone=timezone,
                settings={
                    "sequence_type": "drip",
                    "message_count": len(messages),
                    "trigger_event": trigger_event,
                    "messages": messages
                }
            )
            
            self.session.add(campaign)
            await self.session.flush()
            
            # Build GHL workflow actions with delays
            workflow_actions = []
            
            for i, msg in enumerate(messages):
                delay_minutes = 0
                
                # Calculate total delay in minutes
                if msg.get("delay_days"):
                    delay_minutes += msg["delay_days"] * 24 * 60
                if msg.get("delay_hours"):
                    delay_minutes += msg["delay_hours"] * 60
                if msg.get("delay_minutes"):
                    delay_minutes += msg["delay_minutes"]
                
                # Add delay action (except for first message)
                if i > 0 or delay_minutes > 0:
                    workflow_actions.append({
                        "type": "delay",
                        "delayType": "minutes",
                        "delayValue": delay_minutes
                    })
                
                # Add SMS action
                workflow_actions.append({
                    "type": "send_sms",
                    "message": msg["message"],
                    "locationId": self.location_id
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
                    logger.error(f"Failed to create GHL drip workflow: {response.text}")
                    raise Exception(f"GHL workflow creation failed: {response.text}")
                
                workflow_result = response.json()
                campaign.ghl_workflow_id = workflow_result.get("id")
            
            # Get potential recipients
            contacts = await self._get_contacts_by_tags(workspace_id, target_tags)
            campaign.total_recipients = len(contacts)
            
            await self.session.commit()
            
            increment_counter("sms_drip_sequences_created")
            
            return {
                "success": True,
                "campaign_id": str(campaign.id),
                "ghl_workflow_id": campaign.ghl_workflow_id,
                "sequence_name": sequence_name,
                "message_count": len(messages),
                "potential_recipients": len(contacts),
                "trigger_event": trigger_event,
                "status": "active",
                "message": "SMS drip sequence created and activated"
            }
            
        except Exception as e:
            logger.error(f"Failed to create SMS drip sequence: {e}")
            capture_exception(e)
            await self.session.rollback()
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create SMS drip sequence"
            }

    @tool
    async def track_sms_delivery_status(
        self,
        workspace_id: str,
        campaign_id: Optional[str] = None,
        message_ids: Optional[List[str]] = None,
        update_from_ghl: bool = True
    ) -> Dict[str, Any]:
        """
        Track SMS delivery status and read receipts with GHL API sync.
        
        Args:
            workspace_id: Target workspace ID
            campaign_id: Specific campaign to track
            message_ids: Specific message IDs to track
            update_from_ghl: Fetch latest status from GHL API
        
        Returns:
            Dict with delivery status, read receipts, and analytics
        """
        try:
            logger.info(f"Tracking SMS delivery status for workspace {workspace_id}")
            
            # Build query for messages to track
            query = select(GHLMessage).where(
                GHLMessage.workspace_id == workspace_id,
                GHLMessage.message_type == "sms"
            )
            
            if campaign_id:
                query = query.where(GHLMessage.campaign_id == campaign_id)
            
            if message_ids:
                query = query.where(GHLMessage.ghl_message_id.in_(message_ids))
            
            # Get messages from database
            result = await self.session.execute(query)
            messages = result.scalars().all()
            
            if not messages:
                return {
                    "success": True,
                    "message": "No SMS messages found to track",
                    "total_tracked": 0
                }
            
            tracking_results = {
                "total_tracked": len(messages),
                "delivery_stats": {
                    "sent": 0,
                    "delivered": 0,
                    "failed": 0,
                    "pending": 0,
                    "replied": 0
                },
                "message_details": {},
                "updated_count": 0
            }
            
            # Update status from GHL API if requested
            if update_from_ghl:
                for message in messages:
                    if not message.ghl_message_id:
                        continue
                    
                    try:
                        # Get message status from GHL
                        async with httpx.AsyncClient() as client:
                            response = await client.get(
                                f"{self.base_url}/conversations/messages/{message.ghl_message_id}",
                                headers=self.headers,
                                timeout=30
                            )
                            
                            if response.is_success:
                                message_data = response.json()
                                old_status = message.status
                                
                                # Update status based on GHL response
                                ghl_status = message_data.get("status", "").lower()
                                if ghl_status == "delivered":
                                    message.status = MessageStatus.DELIVERED
                                    message.delivered_at = datetime.now()
                                elif ghl_status == "failed":
                                    message.status = MessageStatus.FAILED
                                elif ghl_status in ["read", "replied"]:
                                    message.status = MessageStatus.REPLIED
                                    message.replied_at = datetime.now()
                                
                                if message.status != old_status:
                                    tracking_results["updated_count"] += 1
                                
                                # Small delay to avoid rate limits
                                await asyncio.sleep(0.5)
                            
                    except Exception as msg_error:
                        logger.warning(f"Failed to update message {message.ghl_message_id}: {msg_error}")
                        continue
            
            # Compile delivery statistics
            for message in messages:
                status_key = message.status.value
                if status_key in tracking_results["delivery_stats"]:
                    tracking_results["delivery_stats"][status_key] += 1
                
                tracking_results["message_details"][str(message.id)] = {
                    "ghl_message_id": message.ghl_message_id,
                    "contact_id": message.ghl_contact_id,
                    "status": message.status.value,
                    "sent_at": message.sent_at.isoformat() if message.sent_at else None,
                    "delivered_at": message.delivered_at.isoformat() if message.delivered_at else None,
                    "replied_at": message.replied_at.isoformat() if message.replied_at else None
                }
            
            await self.session.commit()
            
            # Calculate delivery rates
            total_sent = tracking_results["delivery_stats"]["sent"] + tracking_results["delivery_stats"]["delivered"]
            delivery_rate = (tracking_results["delivery_stats"]["delivered"] / total_sent * 100) if total_sent > 0 else 0
            reply_rate = (tracking_results["delivery_stats"]["replied"] / total_sent * 100) if total_sent > 0 else 0
            
            tracking_results.update({
                "success": True,
                "delivery_rate": round(delivery_rate, 2),
                "reply_rate": round(reply_rate, 2),
                "message": f"Tracked {len(messages)} SMS messages, updated {tracking_results['updated_count']} statuses"
            })
            
            return tracking_results
            
        except Exception as e:
            logger.error(f"SMS delivery tracking failed: {e}")
            capture_exception(e)
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to track SMS delivery status"
            }

    @tool
    async def handle_sms_replies(
        self,
        workspace_id: str,
        process_automation: bool = True,
        auto_tag_replies: bool = True,
        sentiment_analysis: bool = True
    ) -> Dict[str, Any]:
        """
        Process incoming SMS replies with automation and sentiment analysis.
        
        Args:
            workspace_id: Target workspace ID
            process_automation: Trigger automated responses
            auto_tag_replies: Automatically tag contacts who reply
            sentiment_analysis: Analyze reply sentiment
        
        Returns:
            Dict with reply processing results and actions taken
        """
        try:
            logger.info(f"Processing SMS replies for workspace {workspace_id}")
            
            # Get recent incoming messages (replies)
            query = select(GHLMessage).where(
                and_(
                    GHLMessage.workspace_id == workspace_id,
                    GHLMessage.message_type == "sms",
                    GHLMessage.direction == "inbound",
                    GHLMessage.created_at >= datetime.now() - timedelta(hours=24)  # Last 24 hours
                )
            ).order_by(desc(GHLMessage.created_at))
            
            result = await self.session.execute(query)
            reply_messages = result.scalars().all()
            
            processing_results = {
                "total_replies": len(reply_messages),
                "processed": 0,
                "auto_responses_sent": 0,
                "tags_applied": 0,
                "sentiment_analysis": {},
                "actions_taken": [],
                "errors": []
            }
            
            if not reply_messages:
                return {
                    "success": True,
                    "message": "No new SMS replies to process",
                    **processing_results
                }
            
            # Process each reply
            for reply in reply_messages:
                try:
                    # Skip if already processed
                    if reply.status == MessageStatus.REPLIED:
                        continue
                    
                    contact_id = reply.ghl_contact_id
                    message_content = reply.content
                    
                    # Update message status
                    reply.status = MessageStatus.REPLIED
                    reply.replied_at = datetime.now()
                    
                    # Auto-tag contacts who reply
                    if auto_tag_replies and contact_id:
                        await self._add_contact_tag(contact_id, "sms_replied")
                        processing_results["tags_applied"] += 1
                        processing_results["actions_taken"].append(f"Tagged contact {contact_id} as 'sms_replied'")
                    
                    # Sentiment analysis
                    if sentiment_analysis and message_content:
                        sentiment = await self._analyze_message_sentiment(message_content)
                        
                        # Track sentiment stats
                        sentiment_key = sentiment.get("label", "neutral")
                        if sentiment_key not in processing_results["sentiment_analysis"]:
                            processing_results["sentiment_analysis"][sentiment_key] = 0
                        processing_results["sentiment_analysis"][sentiment_key] += 1
                        
                        # Tag negative sentiment for follow-up
                        if sentiment.get("label") == "negative" and contact_id:
                            await self._add_contact_tag(contact_id, "needs_follow_up")
                            processing_results["actions_taken"].append(f"Tagged contact {contact_id} for negative sentiment follow-up")
                    
                    # Process automation triggers
                    if process_automation and message_content:
                        auto_response = await self._process_reply_automation(
                            contact_id=contact_id,
                            message=message_content,
                            workspace_id=workspace_id
                        )
                        
                        if auto_response.get("response_sent"):
                            processing_results["auto_responses_sent"] += 1
                            processing_results["actions_taken"].append(f"Sent auto-response to contact {contact_id}")
                    
                    processing_results["processed"] += 1
                    
                except Exception as reply_error:
                    logger.error(f"Failed to process reply {reply.id}: {reply_error}")
                    processing_results["errors"].append(f"Reply {reply.id}: {str(reply_error)}")
                    continue
            
            await self.session.commit()
            
            increment_counter("sms_replies_processed", processing_results["processed"])
            
            processing_results.update({
                "success": True,
                "message": f"Processed {processing_results['processed']} SMS replies with {len(processing_results['actions_taken'])} automated actions"
            })
            
            return processing_results
            
        except Exception as e:
            logger.error(f"SMS reply processing failed: {e}")
            capture_exception(e)
            await self.session.rollback()
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to process SMS replies"
            }

    # SMS Helper methods
    async def _get_contacts_by_tags(self, workspace_id: str, tags: List[str]) -> List[Dict[str, Any]]:
        """Get contacts that have specific tags"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/contacts",
                    headers=self.headers,
                    params={
                        "locationId": self.location_id,
                        "tags": ",".join(tags)
                    },
                    timeout=30
                )
                
                if response.is_success:
                    return response.json().get("contacts", [])
                return []
        except Exception as e:
            logger.error(f"Failed to get contacts by tags: {e}")
            return []

    async def _analyze_message_sentiment(self, message: str) -> Dict[str, Any]:
        """Analyze sentiment of SMS message"""
        try:
            # Simple sentiment analysis - in production, use proper NLP service
            positive_words = ["thanks", "great", "awesome", "good", "yes", "perfect", "love"]
            negative_words = ["no", "stop", "bad", "terrible", "hate", "unsubscribe", "remove"]
            
            message_lower = message.lower()
            positive_score = sum(1 for word in positive_words if word in message_lower)
            negative_score = sum(1 for word in negative_words if word in message_lower)
            
            if negative_score > positive_score:
                return {"label": "negative", "confidence": 0.8}
            elif positive_score > negative_score:
                return {"label": "positive", "confidence": 0.8}
            else:
                return {"label": "neutral", "confidence": 0.6}
                
        except Exception as e:
            logger.error(f"Sentiment analysis failed: {e}")
            return {"label": "neutral", "confidence": 0.5}

    async def _process_reply_automation(self, contact_id: str, message: str, workspace_id: str) -> Dict[str, Any]:
        """Process automated responses to SMS replies"""
        try:
            message_lower = message.lower().strip()
            
            # Handle unsubscribe requests
            if any(word in message_lower for word in ["stop", "unsubscribe", "remove", "opt out"]):
                await self._add_contact_tag(contact_id, "sms_unsubscribed")
                return {
                    "response_sent": True,
                    "action": "unsubscribed",
                    "message": "Contact unsubscribed from SMS"
                }
            
            # Handle yes/interested responses
            if any(word in message_lower for word in ["yes", "interested", "more info", "tell me more"]):
                await self._add_contact_tag(contact_id, "sms_interested")
                
                # Send follow-up message
                follow_up = "Thanks for your interest! A team member will contact you soon."
                try:
                    await self.ghl_service.send_single_sms(
                        workspace_id=workspace_id,
                        phone_number="",  # Will be resolved by contact_id
                        message=follow_up,
                        contact_id=contact_id
                    )
                    
                    return {
                        "response_sent": True,
                        "action": "follow_up_sent",
                        "message": "Interest confirmed, follow-up sent"
                    }
                except Exception:
                    return {"response_sent": False, "action": "follow_up_failed"}
            
            return {"response_sent": False, "action": "none"}
            
        except Exception as e:
            logger.error(f"Reply automation failed: {e}")
            return {"response_sent": False, "error": str(e)}