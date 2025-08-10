"""
Integration Service
Handles third-party service integrations
"""

import httpx
import hmac
import hashlib
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from models import Workspace
from models.integrations import (
    Integration, IntegrationType, IntegrationStatus,
    IntegrationWorkflow, WorkflowExecution,
    ZapierApp, SlackWorkspace, CRMConnection
)
from core.config import settings
from services.notification_service import NotificationService


class IntegrationService:
    """Service for managing third-party integrations"""
    
    def __init__(self):
        self.notification_service = NotificationService()
        self.http_client = httpx.AsyncClient(timeout=30.0)
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.http_client.aclose()
    
    # Zapier Integration
    
    async def setup_zapier_integration(
        self,
        workspace_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Setup Zapier integration for workspace"""
        
        # Generate unique app credentials
        app_key = self._generate_app_key(workspace_id)
        app_secret = self._generate_app_secret()
        
        # Define available triggers and actions
        triggers = [
            {
                "key": "new_campaign",
                "name": "New Campaign Created",
                "description": "Triggers when a new campaign is created",
                "fields": ["campaign_name", "platform", "budget", "status"]
            },
            {
                "key": "campaign_performance",
                "name": "Campaign Performance Threshold",
                "description": "Triggers when campaign metrics reach threshold",
                "fields": ["metric", "threshold", "comparison"]
            },
            {
                "key": "ai_content_generated",
                "name": "AI Content Generated",
                "description": "Triggers when new AI content is created",
                "fields": ["content_type", "campaign_id", "platform"]
            },
            {
                "key": "budget_alert",
                "name": "Budget Alert",
                "description": "Triggers on budget warnings or limits",
                "fields": ["alert_type", "threshold_percent"]
            }
        ]
        
        actions = [
            {
                "key": "create_campaign",
                "name": "Create Campaign",
                "description": "Create a new marketing campaign",
                "fields": ["name", "platform", "budget", "targeting"]
            },
            {
                "key": "pause_campaign",
                "name": "Pause Campaign",
                "description": "Pause an active campaign",
                "fields": ["campaign_id"]
            },
            {
                "key": "generate_content",
                "name": "Generate AI Content",
                "description": "Generate content using AI",
                "fields": ["product_name", "description", "platform", "tone"]
            },
            {
                "key": "update_budget",
                "name": "Update Campaign Budget",
                "description": "Update campaign budget",
                "fields": ["campaign_id", "new_budget"]
            }
        ]
        
        # Create Zapier app record
        zapier_app = ZapierApp(
            workspace_id=workspace_id,
            app_key=app_key,
            app_secret=app_secret,
            available_triggers=triggers,
            available_actions=actions,
            webhook_subscriptions=[]
        )
        
        db.add(zapier_app)
        
        # Create integration record
        integration = Integration(
            workspace_id=workspace_id,
            type=IntegrationType.ZAPIER,
            name="Zapier",
            description="Connect HODOS to 5000+ apps",
            auth_type="api_key",
            credentials={"app_key": app_key},
            status=IntegrationStatus.ACTIVE
        )
        
        db.add(integration)
        await db.commit()
        
        return {
            "app_key": app_key,
            "webhook_url": f"{settings.API_URL}/webhooks/zapier/{app_key}",
            "auth_url": f"{settings.API_URL}/integrations/zapier/auth",
            "triggers": triggers,
            "actions": actions
        }
    
    async def handle_zapier_webhook(
        self,
        app_key: str,
        event_type: str,
        data: Dict[str, Any],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Handle incoming Zapier webhook"""
        
        # Verify app key
        result = await db.execute(
            select(ZapierApp).where(ZapierApp.app_key == app_key)
        )
        zapier_app = result.scalar_one_or_none()
        
        if not zapier_app or not zapier_app.is_active:
            raise ValueError("Invalid or inactive Zapier app")
        
        # Process based on event type
        if event_type == "subscribe":
            return await self._subscribe_zapier_hook(zapier_app, data, db)
        elif event_type == "unsubscribe":
            return await self._unsubscribe_zapier_hook(zapier_app, data, db)
        elif event_type == "perform":
            return await self._perform_zapier_action(zapier_app, data, db)
        else:
            raise ValueError(f"Unknown event type: {event_type}")
    
    # Slack Integration
    
    async def setup_slack_integration(
        self,
        workspace_id: str,
        oauth_code: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Setup Slack integration using OAuth"""
        
        # Exchange code for access token
        token_response = await self._exchange_slack_oauth_code(oauth_code)
        
        # Create Slack workspace record
        slack_workspace = SlackWorkspace(
            workspace_id=workspace_id,
            slack_workspace_id=token_response["team"]["id"],
            slack_workspace_name=token_response["team"]["name"],
            slack_team_id=token_response["team"]["id"],
            access_token=token_response["access_token"],
            bot_user_id=token_response["bot_user_id"],
            bot_access_token=token_response["access_token"],
            incoming_webhook_url=token_response.get("incoming_webhook", {}).get("url")
        )
        
        db.add(slack_workspace)
        
        # Create integration record
        integration = Integration(
            workspace_id=workspace_id,
            type=IntegrationType.SLACK,
            name=f"Slack - {token_response['team']['name']}",
            description="Real-time notifications and alerts",
            auth_type="oauth2",
            access_token=token_response["access_token"],
            status=IntegrationStatus.ACTIVE
        )
        
        db.add(integration)
        await db.commit()
        
        # Send welcome message
        await self.send_slack_notification(
            slack_workspace_id=str(slack_workspace.id),
            channel="#general",
            text="🚀 HODOS Marketing connected successfully!",
            db=db
        )
        
        return {
            "workspace_name": token_response["team"]["name"],
            "bot_user_id": token_response["bot_user_id"],
            "channels": await self._get_slack_channels(slack_workspace)
        }
    
    async def send_slack_notification(
        self,
        slack_workspace_id: str,
        channel: str,
        text: str,
        attachments: Optional[List[Dict]] = None,
        db: AsyncSession = None
    ) -> bool:
        """Send notification to Slack channel"""
        
        # Get Slack workspace
        result = await db.execute(
            select(SlackWorkspace).where(SlackWorkspace.id == slack_workspace_id)
        )
        slack_workspace = result.scalar_one_or_none()
        
        if not slack_workspace:
            raise ValueError("Slack workspace not found")
        
        # Prepare message
        message = {
            "channel": channel,
            "text": text,
            "attachments": attachments or []
        }
        
        # Send via Slack API
        headers = {
            "Authorization": f"Bearer {slack_workspace.bot_access_token}",
            "Content-Type": "application/json"
        }
        
        response = await self.http_client.post(
            "https://slack.com/api/chat.postMessage",
            headers=headers,
            json=message
        )
        
        result = response.json()
        return result.get("ok", False)
    
    async def handle_slack_event(
        self,
        event_data: Dict[str, Any],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Handle Slack event callbacks"""
        
        event_type = event_data.get("type")
        
        # URL verification
        if event_type == "url_verification":
            return {"challenge": event_data["challenge"]}
        
        # Process events
        event = event_data.get("event", {})
        if event.get("type") == "app_mention":
            return await self._handle_slack_mention(event, db)
        elif event.get("type") == "slash_command":
            return await self._handle_slack_command(event, db)
        
        return {"status": "ok"}
    
    # CRM Integration
    
    async def setup_crm_integration(
        self,
        workspace_id: str,
        crm_type: str,
        credentials: Dict[str, Any],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Setup CRM integration"""
        
        # Validate CRM type
        if crm_type not in ["salesforce", "hubspot", "pipedrive"]:
            raise ValueError(f"Unsupported CRM type: {crm_type}")
        
        # Test connection
        connection_valid = await self._test_crm_connection(crm_type, credentials)
        if not connection_valid:
            raise ValueError("Failed to connect to CRM")
        
        # Create CRM connection
        crm_connection = CRMConnection(
            workspace_id=workspace_id,
            crm_type=crm_type,
            instance_url=credentials.get("instance_url"),
            api_version=credentials.get("api_version", "v1"),
            auth_type=credentials.get("auth_type", "oauth2"),
            access_token=credentials.get("access_token"),
            refresh_token=credentials.get("refresh_token"),
            api_key=credentials.get("api_key"),
            field_mappings=self._get_default_field_mappings(crm_type)
        )
        
        db.add(crm_connection)
        
        # Create integration record
        integration = Integration(
            workspace_id=workspace_id,
            type=IntegrationType[crm_type.upper()],
            name=f"{crm_type.title()} CRM",
            description=f"Sync with {crm_type.title()}",
            auth_type=credentials.get("auth_type", "oauth2"),
            credentials={"crm_id": str(crm_connection.id)},
            status=IntegrationStatus.ACTIVE
        )
        
        db.add(integration)
        await db.commit()
        
        # Initial sync
        await self.sync_crm_data(str(crm_connection.id), db)
        
        return {
            "crm_type": crm_type,
            "connection_id": str(crm_connection.id),
            "sync_enabled": True,
            "field_mappings": crm_connection.field_mappings
        }
    
    async def sync_crm_data(
        self,
        crm_connection_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Sync data with CRM"""
        
        # Get CRM connection
        result = await db.execute(
            select(CRMConnection).where(CRMConnection.id == crm_connection_id)
        )
        crm = result.scalar_one_or_none()
        
        if not crm or not crm.sync_enabled:
            raise ValueError("CRM sync not enabled")
        
        sync_results = {
            "contacts": 0,
            "accounts": 0,
            "opportunities": 0,
            "campaigns": 0,
            "errors": []
        }
        
        try:
            # Sync contacts
            if crm.sync_contacts:
                sync_results["contacts"] = await self._sync_crm_contacts(crm, db)
            
            # Sync accounts
            if crm.sync_accounts:
                sync_results["accounts"] = await self._sync_crm_accounts(crm, db)
            
            # Sync campaigns
            if crm.sync_campaigns:
                sync_results["campaigns"] = await self._sync_crm_campaigns(crm, db)
            
            # Update sync status
            crm.last_sync_at = datetime.utcnow()
            crm.last_sync_status = "success"
            crm.total_synced_records += sum([
                sync_results["contacts"],
                sync_results["accounts"],
                sync_results["campaigns"]
            ])
            
        except Exception as e:
            logger.error(f"CRM sync error: {str(e)}")
            sync_results["errors"].append(str(e))
            crm.last_sync_status = "error"
        
        await db.commit()
        return sync_results
    
    # Webhook Management
    
    async def create_webhook(
        self,
        workspace_id: str,
        name: str,
        url: str,
        events: List[str],
        secret: Optional[str] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Create custom webhook integration"""
        
        # Generate webhook secret if not provided
        if not secret:
            secret = self._generate_webhook_secret()
        
        # Create integration
        integration = Integration(
            workspace_id=workspace_id,
            type=IntegrationType.WEBHOOK,
            name=name,
            description=f"Webhook to {url}",
            auth_type="webhook",
            webhook_url=url,
            webhook_secret=secret,
            config={
                "events": events,
                "retry_policy": {
                    "max_retries": 3,
                    "backoff_type": "exponential"
                }
            },
            status=IntegrationStatus.ACTIVE
        )
        
        db.add(integration)
        await db.commit()
        
        return {
            "integration_id": str(integration.id),
            "webhook_url": url,
            "webhook_secret": secret,
            "events": events
        }
    
    async def trigger_webhook(
        self,
        workspace_id: str,
        event_type: str,
        data: Dict[str, Any],
        db: AsyncSession
    ) -> None:
        """Trigger webhooks for an event"""
        
        # Get active webhooks for this event
        result = await db.execute(
            select(Integration).where(
                and_(
                    Integration.workspace_id == workspace_id,
                    Integration.type == IntegrationType.WEBHOOK,
                    Integration.status == IntegrationStatus.ACTIVE
                )
            )
        )
        webhooks = result.scalars().all()
        
        for webhook in webhooks:
            events = webhook.config.get("events", [])
            if event_type in events or "*" in events:
                await self._send_webhook(webhook, event_type, data)
    
    # Helper methods
    
    async def _exchange_slack_oauth_code(self, code: str) -> Dict[str, Any]:
        """Exchange Slack OAuth code for access token"""
        
        response = await self.http_client.post(
            "https://slack.com/api/oauth.v2.access",
            data={
                "client_id": settings.SLACK_CLIENT_ID,
                "client_secret": settings.SLACK_CLIENT_SECRET,
                "code": code
            }
        )
        
        result = response.json()
        if not result.get("ok"):
            raise ValueError(f"Slack OAuth error: {result.get('error')}")
        
        return result
    
    async def _test_crm_connection(
        self,
        crm_type: str,
        credentials: Dict[str, Any]
    ) -> bool:
        """Test CRM connection"""
        
        try:
            if crm_type == "salesforce":
                return await self._test_salesforce_connection(credentials)
            elif crm_type == "hubspot":
                return await self._test_hubspot_connection(credentials)
            elif crm_type == "pipedrive":
                return await self._test_pipedrive_connection(credentials)
        except Exception as e:
            logger.error(f"CRM connection test failed: {str(e)}")
            return False
        
        return False
    
    async def _send_webhook(
        self,
        webhook: Integration,
        event_type: str,
        data: Dict[str, Any]
    ) -> None:
        """Send webhook notification"""
        
        payload = {
            "event": event_type,
            "data": data,
            "timestamp": datetime.utcnow().isoformat(),
            "workspace_id": str(webhook.workspace_id)
        }
        
        # Generate signature
        signature = self._generate_webhook_signature(
            payload,
            webhook.webhook_secret
        )
        
        headers = {
            "Content-Type": "application/json",
            "X-HODOS-Signature": signature,
            "X-HODOS-Event": event_type
        }
        
        try:
            response = await self.http_client.post(
                webhook.webhook_url,
                json=payload,
                headers=headers,
                timeout=10.0
            )
            response.raise_for_status()
        except Exception as e:
            logger.error(f"Webhook failed: {str(e)}")
            # Implement retry logic here
    
    def _generate_app_key(self, workspace_id: str) -> str:
        """Generate unique app key"""
        return f"zap_{workspace_id[:8]}_{datetime.utcnow().timestamp()}"
    
    def _generate_app_secret(self) -> str:
        """Generate secure app secret"""
        import secrets
        return secrets.token_urlsafe(32)
    
    def _generate_webhook_secret(self) -> str:
        """Generate webhook secret"""
        import secrets
        return secrets.token_hex(32)
    
    def _generate_webhook_signature(
        self,
        payload: Dict[str, Any],
        secret: str
    ) -> str:
        """Generate HMAC signature for webhook"""
        
        message = json.dumps(payload, sort_keys=True).encode()
        signature = hmac.new(
            secret.encode(),
            message,
            hashlib.sha256
        ).hexdigest()
        
        return f"sha256={signature}"
    
    def _get_default_field_mappings(self, crm_type: str) -> Dict[str, Any]:
        """Get default field mappings for CRM"""
        
        if crm_type == "salesforce":
            return {
                "contact": {
                    "email": "Email",
                    "full_name": "Name",
                    "company": "Account.Name"
                },
                "campaign": {
                    "name": "Name",
                    "status": "Status",
                    "budget": "BudgetedCost"
                }
            }
        elif crm_type == "hubspot":
            return {
                "contact": {
                    "email": "email",
                    "full_name": "firstname + lastname",
                    "company": "company"
                },
                "campaign": {
                    "name": "name",
                    "status": "status",
                    "budget": "budget"
                }
            }
        else:
            return {}