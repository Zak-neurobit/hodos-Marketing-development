"""GoHighLevel (GHL) SMS Service for HODOS Marketing Platform

This module provides SMS marketing capabilities using GoHighLevel's API:
- SMS campaign management through GHL
- Contact synchronization with GHL CRM
- Workflow triggers and automation
- Two-way messaging via GHL conversations
- Campaign analytics and reporting
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import asyncio
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from loguru import logger
import hashlib
import hmac

from ..models.ghl_integration import (
    GHLCampaign, GHLContact, GHLMessage, GHLWorkflow,
    GHLConversation, GHLWebhook, CampaignStatus, MessageStatus
)
from ..core.config import settings
from ..core.monitoring import capture_exception, increment_counter
from ..core.cache import cache_manager


class GHLService:
    """Main GoHighLevel SMS service for marketing campaigns"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.base_url = "https://services.leadconnectorhq.com"
        self.headers = {
            "Authorization": f"Bearer {settings.GHL_API_KEY}",
            "Content-Type": "application/json",
            "Version": "2021-07-28"
        }
        self.location_id = settings.GHL_LOCATION_ID
        
    async def create_campaign(
        self,
        workspace_id: str,
        name: str,
        message: str,
        workflow_id: Optional[str] = None,
        tags: Optional[List[str]] = None,
        schedule_time: Optional[datetime] = None,
        segment_filters: Optional[Dict[str, Any]] = None
    ) -> GHLCampaign:
        """Create a new SMS campaign in GHL"""
        try:
            # Create campaign in GHL
            async with httpx.AsyncClient() as client:
                # First, create a workflow if not provided
                if not workflow_id:
                    workflow_data = {
                        "name": f"SMS Campaign: {name}",
                        "status": "active",
                        "version": 2,
                        "locationId": self.location_id
                    }
                    
                    workflow_response = await client.post(
                        f"{self.base_url}/workflows/",
                        headers=self.headers,
                        json=workflow_data
                    )
                    
                    if workflow_response.status_code == 201:
                        workflow_id = workflow_response.json()["workflow"]["id"]
                    else:
                        raise Exception(f"Failed to create workflow: {workflow_response.text}")
                
            # Create campaign record
            campaign = GHLCampaign(
                workspace_id=workspace_id,
                name=name,
                message=message,
                ghl_workflow_id=workflow_id,
                tags=tags or [],
                schedule_time=schedule_time,
                segment_filters=segment_filters or {},
                ghl_location_id=self.location_id
            )
            
            self.db.add(campaign)
            await self.db.commit()
            await self.db.refresh(campaign)
            
            increment_counter("ghl_campaigns_created")
            logger.info(f"Created GHL campaign: {campaign.id}")
            
            return campaign
            
        except Exception as e:
            logger.error(f"Failed to create GHL campaign: {e}")
            capture_exception(e)
            raise
            
    async def send_campaign(
        self,
        campaign_id: str,
        contact_filters: Optional[Dict[str, Any]] = None,
        test_mode: bool = False
    ) -> Dict[str, Any]:
        """Send SMS campaign through GHL"""
        try:
            # Get campaign
            campaign = await self.db.get(GHLCampaign, campaign_id)
            if not campaign:
                raise ValueError("Campaign not found")
                
            # Update campaign status
            campaign.status = CampaignStatus.SENDING
            campaign.started_at = datetime.utcnow()
            
            # Get contacts from GHL
            contacts = await self._get_ghl_contacts(contact_filters or campaign.segment_filters)
            
            results = {
                "total": len(contacts),
                "sent": 0,
                "failed": 0,
                "messages": []
            }
            
            # Send messages through GHL workflow
            async with httpx.AsyncClient() as client:
                for contact in contacts:
                    try:
                        if test_mode and results["sent"] >= 5:
                            break
                            
                        # Trigger workflow for contact
                        trigger_data = {
                            "contactId": contact["id"],
                            "workflowId": campaign.ghl_workflow_id,
                            "eventData": {
                                "message": campaign.message,
                                "campaign_id": str(campaign.id),
                                "campaign_name": campaign.name
                            }
                        }
                        
                        response = await client.post(
                            f"{self.base_url}/workflows/{campaign.ghl_workflow_id}/subscribers",
                            headers=self.headers,
                            json=trigger_data
                        )
                        
                        if response.status_code == 200:
                            # Create message record
                            message = GHLMessage(
                                workspace_id=campaign.workspace_id,
                                campaign_id=campaign.id,
                                ghl_contact_id=contact["id"],
                                phone_number=contact.get("phone"),
                                message=campaign.message,
                                status=MessageStatus.SENT,
                                sent_at=datetime.utcnow()
                            )
                            self.db.add(message)
                            
                            results["sent"] += 1
                            results["messages"].append({
                                "contact_id": contact["id"],
                                "status": "sent"
                            })
                        else:
                            results["failed"] += 1
                            logger.error(f"Failed to trigger workflow: {response.text}")
                            
                    except Exception as e:
                        logger.error(f"Failed to send to contact {contact.get('id')}: {e}")
                        results["failed"] += 1
                        
                    # Rate limiting
                    await asyncio.sleep(0.1)
                    
            # Update campaign stats
            campaign.total_sent = results["sent"]
            campaign.total_failed = results["failed"]
            campaign.status = CampaignStatus.COMPLETED
            campaign.completed_at = datetime.utcnow()
            
            await self.db.commit()
            
            increment_counter("ghl_messages_sent", results["sent"])
            logger.info(f"Sent GHL campaign {campaign_id}: {results}")
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to send GHL campaign: {e}")
            capture_exception(e)
            
            if campaign:
                campaign.status = CampaignStatus.FAILED
                await self.db.commit()
                
            raise
            
    async def sync_contacts(
        self,
        workspace_id: str,
        tags: Optional[List[str]] = None,
        custom_fields: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Sync contacts from GHL CRM"""
        try:
            async with httpx.AsyncClient() as client:
                # Get contacts from GHL
                params = {
                    "locationId": self.location_id,
                    "limit": 100
                }
                
                if tags:
                    params["tags"] = ",".join(tags)
                    
                response = await client.get(
                    f"{self.base_url}/contacts/",
                    headers=self.headers,
                    params=params
                )
                
                if response.status_code != 200:
                    raise Exception(f"Failed to fetch contacts: {response.text}")
                    
                ghl_contacts = response.json()["contacts"]
                
                # Sync to local database
                synced = 0
                for ghl_contact in ghl_contacts:
                    # Check if contact exists
                    existing = await self.db.execute(
                        select(GHLContact).where(
                            and_(
                                GHLContact.workspace_id == workspace_id,
                                GHLContact.ghl_id == ghl_contact["id"]
                            )
                        )
                    )
                    
                    contact = existing.scalar_one_or_none()
                    
                    if not contact:
                        contact = GHLContact(
                            workspace_id=workspace_id,
                            ghl_id=ghl_contact["id"],
                            ghl_location_id=self.location_id
                        )
                        self.db.add(contact)
                        
                    # Update contact data
                    contact.email = ghl_contact.get("email")
                    contact.phone = ghl_contact.get("phone")
                    contact.first_name = ghl_contact.get("firstName")
                    contact.last_name = ghl_contact.get("lastName")
                    contact.tags = ghl_contact.get("tags", [])
                    contact.custom_fields = ghl_contact.get("customFields", {})
                    contact.ghl_data = ghl_contact
                    contact.last_synced = datetime.utcnow()
                    
                    synced += 1
                    
                await self.db.commit()
                
                return {
                    "total_contacts": len(ghl_contacts),
                    "synced": synced,
                    "sync_time": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Failed to sync GHL contacts: {e}")
            capture_exception(e)
            raise
            
    async def send_single_sms(
        self,
        workspace_id: str,
        phone_number: str,
        message: str,
        contact_id: Optional[str] = None
    ) -> GHLMessage:
        """Send a single SMS through GHL"""
        try:
            async with httpx.AsyncClient() as client:
                # If no contact_id, create/find contact first
                if not contact_id:
                    contact_data = {
                        "phone": phone_number,
                        "locationId": self.location_id
                    }
                    
                    contact_response = await client.post(
                        f"{self.base_url}/contacts/",
                        headers=self.headers,
                        json=contact_data
                    )
                    
                    if contact_response.status_code == 201:
                        contact_id = contact_response.json()["contact"]["id"]
                    else:
                        # Try to find existing contact
                        search_response = await client.get(
                            f"{self.base_url}/contacts/search",
                            headers=self.headers,
                            params={"phone": phone_number, "locationId": self.location_id}
                        )
                        
                        if search_response.status_code == 200 and search_response.json()["contacts"]:
                            contact_id = search_response.json()["contacts"][0]["id"]
                        else:
                            raise Exception("Failed to create or find contact")
                
                # Send SMS via GHL conversations API
                message_data = {
                    "type": "SMS",
                    "contactId": contact_id,
                    "message": message
                }
                
                response = await client.post(
                    f"{self.base_url}/conversations/messages",
                    headers=self.headers,
                    json=message_data
                )
                
                if response.status_code != 201:
                    raise Exception(f"Failed to send SMS: {response.text}")
                    
                ghl_message_data = response.json()["message"]
                
                # Create message record
                sms_message = GHLMessage(
                    workspace_id=workspace_id,
                    ghl_contact_id=contact_id,
                    ghl_message_id=ghl_message_data["id"],
                    phone_number=phone_number,
                    message=message,
                    status=MessageStatus.SENT,
                    sent_at=datetime.utcnow()
                )
                
                self.db.add(sms_message)
                await self.db.commit()
                await self.db.refresh(sms_message)
                
                increment_counter("ghl_messages_sent_single")
                return sms_message
                
        except Exception as e:
            logger.error(f"Failed to send SMS via GHL: {e}")
            capture_exception(e)
            raise
            
    async def get_conversations(
        self,
        workspace_id: str,
        contact_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get conversations from GHL"""
        try:
            async with httpx.AsyncClient() as client:
                params = {
                    "locationId": self.location_id,
                    "limit": limit
                }
                
                if contact_id:
                    params["contactId"] = contact_id
                    
                if status:
                    params["status"] = status
                    
                response = await client.get(
                    f"{self.base_url}/conversations/",
                    headers=self.headers,
                    params=params
                )
                
                if response.status_code != 200:
                    raise Exception(f"Failed to get conversations: {response.text}")
                    
                conversations = response.json()["conversations"]
                
                # Store conversations locally
                for conv in conversations:
                    existing = await self.db.execute(
                        select(GHLConversation).where(
                            GHLConversation.ghl_id == conv["id"]
                        )
                    )
                    
                    conversation = existing.scalar_one_or_none()
                    
                    if not conversation:
                        conversation = GHLConversation(
                            workspace_id=workspace_id,
                            ghl_id=conv["id"],
                            ghl_contact_id=conv["contactId"],
                            type=conv["type"],
                            status=conv.get("status", "open"),
                            last_message=conv.get("lastMessage", {}).get("body"),
                            last_message_date=datetime.fromisoformat(
                                conv.get("lastMessageDate", datetime.utcnow().isoformat())
                            ),
                            unread_count=conv.get("unreadCount", 0)
                        )
                        self.db.add(conversation)
                        
                await self.db.commit()
                
                return conversations
                
        except Exception as e:
            logger.error(f"Failed to get GHL conversations: {e}")
            capture_exception(e)
            raise
            
    async def create_workflow(
        self,
        workspace_id: str,
        name: str,
        trigger_type: str = "manual",
        actions: List[Dict[str, Any]] = None
    ) -> GHLWorkflow:
        """Create a workflow in GHL"""
        try:
            async with httpx.AsyncClient() as client:
                workflow_data = {
                    "name": name,
                    "status": "active",
                    "version": 2,
                    "locationId": self.location_id,
                    "trigger": {
                        "type": trigger_type
                    },
                    "actions": actions or [
                        {
                            "type": "SEND_SMS",
                            "sms": {
                                "template": "{{message}}"
                            }
                        }
                    ]
                }
                
                response = await client.post(
                    f"{self.base_url}/workflows",
                    headers=self.headers,
                    json=workflow_data
                )
                
                if response.status_code != 201:
                    raise Exception(f"Failed to create workflow: {response.text}")
                    
                ghl_workflow = response.json()["workflow"]
                
                # Store workflow
                workflow = GHLWorkflow(
                    workspace_id=workspace_id,
                    ghl_id=ghl_workflow["id"],
                    name=name,
                    trigger_type=trigger_type,
                    status="active",
                    ghl_data=ghl_workflow
                )
                
                self.db.add(workflow)
                await self.db.commit()
                await self.db.refresh(workflow)
                
                return workflow
                
        except Exception as e:
            logger.error(f"Failed to create GHL workflow: {e}")
            capture_exception(e)
            raise
            
    async def get_campaign_analytics(
        self,
        campaign_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get campaign analytics from GHL"""
        try:
            # Get campaign
            campaign = await self.db.get(GHLCampaign, campaign_id)
            if not campaign:
                raise ValueError("Campaign not found")
                
            # Get message stats
            message_stats = await self.db.execute(
                select(
                    GHLMessage.status,
                    func.count(GHLMessage.id).label("count")
                )
                .where(GHLMessage.campaign_id == campaign_id)
                .group_by(GHLMessage.status)
            )
            
            stats_by_status = {
                status.value: 0 for status in MessageStatus
            }
            for row in message_stats:
                stats_by_status[row.status.value] = row.count
                
            # Get conversation stats from GHL
            async with httpx.AsyncClient() as client:
                # Get workflow stats
                workflow_response = await client.get(
                    f"{self.base_url}/workflows/{campaign.ghl_workflow_id}/statistics",
                    headers=self.headers,
                    params={
                        "startDate": start_date.isoformat() if start_date else None,
                        "endDate": end_date.isoformat() if end_date else None
                    }
                )
                
                workflow_stats = {}
                if workflow_response.status_code == 200:
                    workflow_stats = workflow_response.json()
                    
            analytics = {
                "campaign": {
                    "id": str(campaign.id),
                    "name": campaign.name,
                    "status": campaign.status.value,
                    "started_at": campaign.started_at.isoformat() if campaign.started_at else None,
                    "completed_at": campaign.completed_at.isoformat() if campaign.completed_at else None
                },
                "metrics": {
                    "total_messages": sum(stats_by_status.values()),
                    "sent": stats_by_status.get("sent", 0),
                    "delivered": stats_by_status.get("delivered", 0),
                    "failed": stats_by_status.get("failed", 0),
                    "replied": stats_by_status.get("replied", 0)
                },
                "workflow_stats": workflow_stats,
                "engagement": {
                    "reply_rate": self._calculate_reply_rate(stats_by_status),
                    "avg_response_time": await self._get_avg_response_time(campaign_id)
                }
            }
            
            return analytics
            
        except Exception as e:
            logger.error(f"Failed to get campaign analytics: {e}")
            capture_exception(e)
            raise
            
    async def process_webhook(
        self,
        webhook_data: Dict[str, Any],
        webhook_type: str,
        signature: Optional[str] = None
    ) -> Dict[str, Any]:
        """Process GHL webhook"""
        try:
            # Verify webhook signature if provided
            if signature and settings.GHL_WEBHOOK_SECRET:
                if not self._verify_webhook_signature(webhook_data, signature):
                    raise ValueError("Invalid webhook signature")
                    
            # Log webhook
            webhook = GHLWebhook(
                type=webhook_type,
                data=webhook_data,
                processed=False
            )
            self.db.add(webhook)
            await self.db.flush()
            
            result = {}
            
            if webhook_type == "ContactCreate":
                result = await self._process_contact_webhook(webhook_data)
            elif webhook_type == "ContactUpdate":
                result = await self._process_contact_webhook(webhook_data)
            elif webhook_type == "ConversationUnreadUpdate":
                result = await self._process_conversation_webhook(webhook_data)
            elif webhook_type == "InboundMessage":
                result = await self._process_inbound_message_webhook(webhook_data)
            elif webhook_type == "OutboundMessage":
                result = await self._process_outbound_message_webhook(webhook_data)
                
            webhook.processed = True
            webhook.processed_at = datetime.utcnow()
            
            await self.db.commit()
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to process webhook: {e}")
            capture_exception(e)
            raise
            
    # Private helper methods
    
    async def _get_ghl_contacts(
        self,
        filters: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Get contacts from GHL based on filters"""
        async with httpx.AsyncClient() as client:
            params = {
                "locationId": self.location_id,
                "limit": 1000  # Max allowed by GHL
            }
            
            # Apply filters
            if "tags" in filters:
                params["tags"] = ",".join(filters["tags"])
                
            if "custom_fields" in filters:
                for field, value in filters["custom_fields"].items():
                    params[f"customField.{field}"] = value
                    
            response = await client.get(
                f"{self.base_url}/contacts",
                headers=self.headers,
                params=params
            )
            
            if response.status_code != 200:
                raise Exception(f"Failed to get contacts: {response.text}")
                
            return response.json()["contacts"]
            
    def _verify_webhook_signature(
        self,
        payload: Dict[str, Any],
        signature: str
    ) -> bool:
        """Verify GHL webhook signature"""
        secret = settings.GHL_WEBHOOK_SECRET.encode()
        payload_str = str(payload).encode()
        
        expected_signature = hmac.new(
            secret,
            payload_str,
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(expected_signature, signature)
        
    def _calculate_reply_rate(
        self,
        stats: Dict[str, int]
    ) -> float:
        """Calculate reply rate from stats"""
        total_sent = stats.get("sent", 0) + stats.get("delivered", 0)
        replied = stats.get("replied", 0)
        
        if total_sent == 0:
            return 0.0
            
        return (replied / total_sent) * 100
        
    async def _get_avg_response_time(
        self,
        campaign_id: str
    ) -> Optional[float]:
        """Get average response time for campaign"""
        # This would calculate based on conversation timestamps
        # For now, return a placeholder
        return None
        
    async def _process_contact_webhook(
        self,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process contact create/update webhook"""
        contact_data = data.get("contact", {})
        
        # Sync contact to local database
        existing = await self.db.execute(
            select(GHLContact).where(
                GHLContact.ghl_id == contact_data["id"]
            )
        )
        
        contact = existing.scalar_one_or_none()
        
        if not contact:
            contact = GHLContact(
                workspace_id=data.get("locationId"),
                ghl_id=contact_data["id"],
                ghl_location_id=data.get("locationId")
            )
            self.db.add(contact)
            
        # Update contact data
        contact.email = contact_data.get("email")
        contact.phone = contact_data.get("phone")
        contact.first_name = contact_data.get("firstName")
        contact.last_name = contact_data.get("lastName")
        contact.tags = contact_data.get("tags", [])
        contact.custom_fields = contact_data.get("customFields", {})
        contact.ghl_data = contact_data
        contact.last_synced = datetime.utcnow()
        
        await self.db.commit()
        
        return {"status": "processed", "contact_id": contact.ghl_id}
        
    async def _process_conversation_webhook(
        self,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process conversation update webhook"""
        conversation_data = data.get("conversation", {})
        
        # Update or create conversation record
        existing = await self.db.execute(
            select(GHLConversation).where(
                GHLConversation.ghl_id == conversation_data["id"]
            )
        )
        
        conversation = existing.scalar_one_or_none()
        
        if not conversation:
            conversation = GHLConversation(
                workspace_id=data.get("locationId"),
                ghl_id=conversation_data["id"],
                ghl_contact_id=conversation_data["contactId"]
            )
            self.db.add(conversation)
            
        # Update conversation data
        conversation.status = conversation_data.get("status", "open")
        conversation.unread_count = conversation_data.get("unreadCount", 0)
        conversation.last_message = conversation_data.get("lastMessage", {}).get("body")
        conversation.last_message_date = datetime.fromisoformat(
            conversation_data.get("lastMessageDate", datetime.utcnow().isoformat())
        )
        
        await self.db.commit()
        
        return {"status": "processed", "conversation_id": conversation.ghl_id}
        
    async def _process_inbound_message_webhook(
        self,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process inbound message webhook"""
        message_data = data.get("message", {})
        
        # Create message record
        message = GHLMessage(
            workspace_id=data.get("locationId"),
            ghl_message_id=message_data["id"],
            ghl_contact_id=message_data["contactId"],
            phone_number=message_data.get("from"),
            message=message_data.get("body"),
            direction="inbound",
            status=MessageStatus.RECEIVED,
            received_at=datetime.utcnow()
        )
        
        self.db.add(message)
        
        # Update conversation if exists
        if message_data.get("conversationId"):
            existing = await self.db.execute(
                select(GHLConversation).where(
                    GHLConversation.ghl_id == message_data["conversationId"]
                )
            )
            
            conversation = existing.scalar_one_or_none()
            if conversation:
                conversation.last_message = message_data.get("body")
                conversation.last_message_date = datetime.utcnow()
                conversation.unread_count += 1
                
        await self.db.commit()
        
        # Check for auto-response triggers
        await self._check_auto_response(message_data)
        
        return {"status": "processed", "message_id": message.ghl_message_id}
        
    async def _process_outbound_message_webhook(
        self,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process outbound message webhook"""
        message_data = data.get("message", {})
        
        # Update message status
        existing = await self.db.execute(
            select(GHLMessage).where(
                GHLMessage.ghl_message_id == message_data["id"]
            )
        )
        
        message = existing.scalar_one_or_none()
        
        if message:
            if message_data.get("status") == "delivered":
                message.status = MessageStatus.DELIVERED
                message.delivered_at = datetime.utcnow()
            elif message_data.get("status") == "failed":
                message.status = MessageStatus.FAILED
                message.error = message_data.get("error")
                
        await self.db.commit()
        
        return {"status": "processed", "message_id": message_data["id"]}
        
    async def _check_auto_response(
        self,
        message_data: Dict[str, Any]
    ) -> None:
        """Check if message triggers any auto-response"""
        # Check for opt-out keywords
        message_text = message_data.get("body", "").upper()
        opt_out_keywords = ["STOP", "UNSUBSCRIBE", "CANCEL", "QUIT", "END"]
        
        if any(keyword in message_text for keyword in opt_out_keywords):
            # Trigger opt-out workflow
            logger.info(f"Opt-out detected for contact {message_data.get('contactId')}")
            # You can trigger a specific GHL workflow here