"""
Webhook Event Emitter
Integrates with various services to emit webhook events
"""

from typing import Dict, Any, Optional
from datetime import datetime
from loguru import logger

from services.webhook_service import webhook_service, WebhookEvent
from services.crewai_service import CrewAIService


class WebhookEventEmitter:
    """Emits webhook events from various services"""
    
    def __init__(self):
        self.crew_service = CrewAIService()
        
    async def emit_campaign_event(
        self,
        workspace_id: str,
        campaign_id: str,
        event: WebhookEvent,
        campaign_data: Dict[str, Any],
        additional_data: Optional[Dict[str, Any]] = None
    ):
        """Emit campaign-related webhook events"""
        
        payload = {
            "campaign": {
                "id": campaign_id,
                "name": campaign_data.get("name"),
                "platform": campaign_data.get("platform"),
                "status": campaign_data.get("status"),
                "budget": campaign_data.get("budget"),
                "start_date": campaign_data.get("start_date"),
                "end_date": campaign_data.get("end_date")
            }
        }
        
        if additional_data:
            payload.update(additional_data)
            
        # Add CrewAI insights if available
        if event in [WebhookEvent.CAMPAIGN_CREATED, WebhookEvent.CAMPAIGN_UPDATED]:
            insights = await self.crew_service.analyze_campaign_strategy({
                "campaign_data": campaign_data,
                "workspace_id": workspace_id
            })
            payload["ai_insights"] = insights
            
        await webhook_service.trigger_event(
            workspace_id=workspace_id,
            event=event,
            payload=payload,
            campaign_id=campaign_id
        )
        
    async def emit_ad_event(
        self,
        workspace_id: str,
        campaign_id: str,
        ad_id: str,
        event: WebhookEvent,
        ad_data: Dict[str, Any]
    ):
        """Emit ad-related webhook events"""
        
        payload = {
            "ad": {
                "id": ad_id,
                "campaign_id": campaign_id,
                "type": ad_data.get("type"),
                "status": ad_data.get("status"),
                "creative": ad_data.get("creative"),
                "targeting": ad_data.get("targeting")
            }
        }
        
        # Add approval/rejection details
        if event == WebhookEvent.AD_APPROVED:
            payload["approval"] = {
                "approved_at": datetime.utcnow().isoformat(),
                "approved_by": ad_data.get("approved_by", "system")
            }
        elif event == WebhookEvent.AD_REJECTED:
            payload["rejection"] = {
                "rejected_at": datetime.utcnow().isoformat(),
                "reason": ad_data.get("rejection_reason"),
                "policy_violations": ad_data.get("policy_violations", [])
            }
            
        await webhook_service.trigger_event(
            workspace_id=workspace_id,
            event=event,
            payload=payload,
            campaign_id=campaign_id
        )
        
    async def emit_analytics_event(
        self,
        workspace_id: str,
        event: WebhookEvent,
        analytics_data: Dict[str, Any],
        campaign_id: Optional[str] = None
    ):
        """Emit analytics-related webhook events"""
        
        payload = {
            "metrics": analytics_data.get("metrics", {}),
            "period": analytics_data.get("period"),
            "comparison": analytics_data.get("comparison", {})
        }
        
        # Add specific event data
        if event == WebhookEvent.ANALYTICS_THRESHOLD_REACHED:
            payload["threshold"] = {
                "metric": analytics_data.get("metric"),
                "threshold_value": analytics_data.get("threshold_value"),
                "current_value": analytics_data.get("current_value"),
                "direction": analytics_data.get("direction")  # above/below
            }
        elif event == WebhookEvent.ANALYTICS_ANOMALY_DETECTED:
            payload["anomaly"] = {
                "metric": analytics_data.get("metric"),
                "expected_range": analytics_data.get("expected_range"),
                "actual_value": analytics_data.get("actual_value"),
                "severity": analytics_data.get("severity"),
                "ai_analysis": analytics_data.get("ai_analysis")
            }
        elif event == WebhookEvent.BUDGET_EXHAUSTED:
            payload["budget"] = {
                "total_budget": analytics_data.get("total_budget"),
                "spent": analytics_data.get("spent"),
                "exhausted_at": datetime.utcnow().isoformat(),
                "campaigns_affected": analytics_data.get("campaigns_affected", [])
            }
        elif event == WebhookEvent.CONVERSION_MILESTONE:
            payload["milestone"] = {
                "conversions": analytics_data.get("conversions"),
                "milestone": analytics_data.get("milestone"),
                "achieved_at": datetime.utcnow().isoformat(),
                "revenue": analytics_data.get("revenue")
            }
            
        await webhook_service.trigger_event(
            workspace_id=workspace_id,
            event=event,
            payload=payload,
            campaign_id=campaign_id
        )
        
    async def emit_lead_event(
        self,
        workspace_id: str,
        lead_id: str,
        event: WebhookEvent,
        lead_data: Dict[str, Any],
        campaign_id: Optional[str] = None
    ):
        """Emit lead-related webhook events"""
        
        payload = {
            "lead": {
                "id": lead_id,
                "source": lead_data.get("source"),
                "campaign_id": campaign_id,
                "contact": {
                    "name": lead_data.get("name"),
                    "email": lead_data.get("email"),
                    "phone": lead_data.get("phone")
                },
                "metadata": lead_data.get("metadata", {})
            }
        }
        
        # Add event-specific data
        if event == WebhookEvent.LEAD_QUALIFIED:
            payload["qualification"] = {
                "score": lead_data.get("score"),
                "criteria_met": lead_data.get("criteria_met", []),
                "qualified_at": datetime.utcnow().isoformat(),
                "ai_assessment": lead_data.get("ai_assessment")
            }
        elif event == WebhookEvent.LEAD_CONVERTED:
            payload["conversion"] = {
                "converted_at": datetime.utcnow().isoformat(),
                "value": lead_data.get("value"),
                "product": lead_data.get("product"),
                "attribution": lead_data.get("attribution", {})
            }
            
        await webhook_service.trigger_event(
            workspace_id=workspace_id,
            event=event,
            payload=payload,
            campaign_id=campaign_id
        )
        
    async def emit_integration_event(
        self,
        workspace_id: str,
        integration_type: str,
        event: WebhookEvent,
        integration_data: Dict[str, Any]
    ):
        """Emit integration-related webhook events"""
        
        payload = {
            "integration": {
                "type": integration_type,
                "status": integration_data.get("status"),
                "connected_at": integration_data.get("connected_at"),
                "configuration": integration_data.get("configuration", {})
            }
        }
        
        # Add error details if disconnected or error
        if event in [WebhookEvent.INTEGRATION_DISCONNECTED, WebhookEvent.INTEGRATION_ERROR]:
            payload["error"] = {
                "message": integration_data.get("error_message"),
                "code": integration_data.get("error_code"),
                "occurred_at": datetime.utcnow().isoformat(),
                "retry_available": integration_data.get("retry_available", True)
            }
            
        await webhook_service.trigger_event(
            workspace_id=workspace_id,
            event=event,
            payload=payload
        )
        
    async def emit_email_event(
        self,
        workspace_id: str,
        email_id: str,
        event: WebhookEvent,
        email_data: Dict[str, Any],
        campaign_id: Optional[str] = None
    ):
        """Emit email-related webhook events"""
        
        payload = {
            "email": {
                "id": email_id,
                "campaign_id": campaign_id,
                "recipient": email_data.get("recipient"),
                "subject": email_data.get("subject"),
                "template": email_data.get("template")
            }
        }
        
        # Add event-specific data
        if event == WebhookEvent.EMAIL_SENT:
            payload["sent"] = {
                "sent_at": datetime.utcnow().isoformat(),
                "provider": email_data.get("provider"),
                "message_id": email_data.get("message_id")
            }
        elif event == WebhookEvent.EMAIL_OPENED:
            payload["opened"] = {
                "opened_at": datetime.utcnow().isoformat(),
                "ip_address": email_data.get("ip_address"),
                "user_agent": email_data.get("user_agent"),
                "location": email_data.get("location")
            }
        elif event == WebhookEvent.EMAIL_CLICKED:
            payload["clicked"] = {
                "clicked_at": datetime.utcnow().isoformat(),
                "link": email_data.get("link"),
                "click_count": email_data.get("click_count", 1)
            }
        elif event == WebhookEvent.EMAIL_BOUNCED:
            payload["bounced"] = {
                "bounced_at": datetime.utcnow().isoformat(),
                "bounce_type": email_data.get("bounce_type"),
                "reason": email_data.get("reason")
            }
        elif event == WebhookEvent.EMAIL_UNSUBSCRIBED:
            payload["unsubscribed"] = {
                "unsubscribed_at": datetime.utcnow().isoformat(),
                "reason": email_data.get("reason"),
                "feedback": email_data.get("feedback")
            }
            
        await webhook_service.trigger_event(
            workspace_id=workspace_id,
            event=event,
            payload=payload,
            campaign_id=campaign_id
        )
        
    async def emit_audio_ad_event(
        self,
        workspace_id: str,
        ad_id: str,
        event: WebhookEvent,
        audio_data: Dict[str, Any],
        campaign_id: Optional[str] = None
    ):
        """Emit audio ad-related webhook events"""
        
        payload = {
            "audio_ad": {
                "id": ad_id,
                "campaign_id": campaign_id,
                "platform": audio_data.get("platform"),
                "duration": audio_data.get("duration"),
                "targeting": audio_data.get("targeting", {})
            }
        }
        
        # Add event-specific data
        if event == WebhookEvent.AUDIO_AD_PLAYED:
            payload["played"] = {
                "played_at": datetime.utcnow().isoformat(),
                "listener_demographics": audio_data.get("demographics", {}),
                "device_type": audio_data.get("device_type"),
                "session_id": audio_data.get("session_id")
            }
        elif event == WebhookEvent.AUDIO_AD_COMPLETED:
            payload["completed"] = {
                "completed_at": datetime.utcnow().isoformat(),
                "listen_duration": audio_data.get("listen_duration"),
                "completion_rate": audio_data.get("completion_rate")
            }
        elif event == WebhookEvent.AUDIO_AD_SKIPPED:
            payload["skipped"] = {
                "skipped_at": datetime.utcnow().isoformat(),
                "skip_time": audio_data.get("skip_time"),
                "skip_rate": audio_data.get("skip_rate")
            }
            
        await webhook_service.trigger_event(
            workspace_id=workspace_id,
            event=event,
            payload=payload,
            campaign_id=campaign_id
        )
        
    async def emit_batch_events(
        self,
        workspace_id: str,
        events: List[Dict[str, Any]]
    ):
        """Emit multiple webhook events in batch"""
        
        for event_data in events:
            event_type = event_data.get("type")
            
            # Route to appropriate emitter based on event type
            if event_type.startswith("campaign."):
                await self.emit_campaign_event(
                    workspace_id=workspace_id,
                    campaign_id=event_data.get("campaign_id"),
                    event=WebhookEvent(event_type),
                    campaign_data=event_data.get("data", {}),
                    additional_data=event_data.get("additional_data")
                )
            elif event_type.startswith("ad."):
                await self.emit_ad_event(
                    workspace_id=workspace_id,
                    campaign_id=event_data.get("campaign_id"),
                    ad_id=event_data.get("ad_id"),
                    event=WebhookEvent(event_type),
                    ad_data=event_data.get("data", {})
                )
            elif event_type.startswith("analytics."):
                await self.emit_analytics_event(
                    workspace_id=workspace_id,
                    event=WebhookEvent(event_type),
                    analytics_data=event_data.get("data", {}),
                    campaign_id=event_data.get("campaign_id")
                )
            elif event_type.startswith("lead."):
                await self.emit_lead_event(
                    workspace_id=workspace_id,
                    lead_id=event_data.get("lead_id"),
                    event=WebhookEvent(event_type),
                    lead_data=event_data.get("data", {}),
                    campaign_id=event_data.get("campaign_id")
                )
            elif event_type.startswith("integration."):
                await self.emit_integration_event(
                    workspace_id=workspace_id,
                    integration_type=event_data.get("integration_type"),
                    event=WebhookEvent(event_type),
                    integration_data=event_data.get("data", {})
                )
            elif event_type.startswith("email."):
                await self.emit_email_event(
                    workspace_id=workspace_id,
                    email_id=event_data.get("email_id"),
                    event=WebhookEvent(event_type),
                    email_data=event_data.get("data", {}),
                    campaign_id=event_data.get("campaign_id")
                )
            elif event_type.startswith("audio."):
                await self.emit_audio_ad_event(
                    workspace_id=workspace_id,
                    ad_id=event_data.get("ad_id"),
                    event=WebhookEvent(event_type),
                    audio_data=event_data.get("data", {}),
                    campaign_id=event_data.get("campaign_id")
                )
                
            logger.info(f"Emitted webhook event: {event_type}")


# Global webhook event emitter instance
webhook_emitter = WebhookEventEmitter()