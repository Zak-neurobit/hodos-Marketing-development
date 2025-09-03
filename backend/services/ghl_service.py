"""GoHighLevel (GHL) Production Service for HODOS Marketing Platform.

This module provides comprehensive GoHighLevel API integration:
- OAuth2 and API key authentication
- Contact management (create, update, delete, bulk operations)
- SMS operations (send, bulk send, campaigns, tracking)
- Email operations (campaigns, templates, newsletters)
- Tag management (create tags, apply to contacts, bulk tagging)
- Pipeline management (create, update stages, move contacts)
- Workflow automation (create workflows, triggers, actions)
- Appointment management (booking, rescheduling, reminders)
- Webhook handling (register, validate signatures, process events)
- Rate limiting with exponential backoff
- Comprehensive error handling and retry logic
"""

import asyncio
import hashlib
import hmac
import json
import random
import time
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional, Union

import httpx
from loguru import logger
from openai import AsyncOpenAI
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.monitoring import capture_exception, increment_counter
from models.ghl_integration import (
    CampaignStatus,
    GHLCampaign,
    GHLContact,
    GHLConversation,
    GHLMessage,
    GHLWebhook,
    GHLWorkflow,
    MessageStatus,
)
from services.ai_generator import AIContentGenerator as AIContentService


class GHLRateLimiter:
    """Rate limiter for GHL API calls with exponential backoff."""

    def __init__(self, max_requests_per_second: int = 10):
        self.max_requests_per_second = max_requests_per_second
        self.request_times = []
        self.retry_after = 0
        self.last_retry_reset = time.time()

    async def wait_if_needed(self):
        """Wait if rate limit exceeded."""
        current_time = time.time()
        
        # Reset retry_after if enough time has passed
        if current_time - self.last_retry_reset > self.retry_after:
            self.retry_after = 0

        # If we have a retry_after value, wait
        if self.retry_after > 0:
            await asyncio.sleep(self.retry_after)
            self.retry_after = 0
            return

        # Clean old request times (older than 1 second)
        self.request_times = [t for t in self.request_times if current_time - t < 1.0]
        
        # If we're at the limit, wait
        if len(self.request_times) >= self.max_requests_per_second:
            wait_time = 1.0 - (current_time - self.request_times[0])
            if wait_time > 0:
                await asyncio.sleep(wait_time)
                current_time = time.time()
        
        # Record this request
        self.request_times.append(current_time)

    def set_retry_after(self, seconds: int):
        """Set retry after from rate limit response."""
        self.retry_after = seconds
        self.last_retry_reset = time.time()


class GHLService:
    """Production GoHighLevel service for comprehensive marketing automation."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.base_url = "https://api.gohighlevel.com/v1"
        self.v2_base_url = "https://services.leadconnectorhq.com"
        
        # Authentication headers
        self.headers = {
            "Authorization": f"Bearer {settings.GHL_API_KEY}",
            "Content-Type": "application/json",
            "Version": "2021-07-28",
        }
        
        self.location_id = settings.GHL_LOCATION_ID
        self.ai_service = AIContentService()
        self.openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        
        # Rate limiting
        self.rate_limiter = GHLRateLimiter(max_requests_per_second=10)
        
        # OAuth2 settings
        self.oauth_client_id = getattr(settings, 'GHL_OAUTH_CLIENT_ID', None)
        self.oauth_client_secret = getattr(settings, 'GHL_OAUTH_CLIENT_SECRET', None)
        self.oauth_redirect_uri = getattr(settings, 'GHL_OAUTH_REDIRECT_URI', None)

    # =============================================================================
    # AUTHENTICATION METHODS
    # =============================================================================

    def get_oauth_authorization_url(self, state: str = None) -> str:
        """Get OAuth2 authorization URL for user consent."""
        if not self.oauth_client_id or not self.oauth_redirect_uri:
            raise ValueError("OAuth2 credentials not configured")
        
        params = {
            'client_id': self.oauth_client_id,
            'redirect_uri': self.oauth_redirect_uri,
            'response_type': 'code',
            'scope': 'contacts.readonly contacts.write conversations.readonly conversations.write calendars.readonly calendars.write workflows.readonly workflows.write'
        }
        
        if state:
            params['state'] = state
        
        query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
        return f"https://marketplace.gohighlevel.com/oauth/chooselocation?{query_string}"

    async def exchange_oauth_code(self, code: str, state: str = None) -> Dict[str, Any]:
        """Exchange OAuth2 authorization code for access token."""
        try:
            await self.rate_limiter.wait_if_needed()
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://services.leadconnectorhq.com/oauth/token",
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    data={
                        'client_id': self.oauth_client_id,
                        'client_secret': self.oauth_client_secret,
                        'grant_type': 'authorization_code',
                        'code': code,
                        'redirect_uri': self.oauth_redirect_uri
                    }
                )
                
                if response.status_code != 200:
                    logger.error(f"OAuth token exchange failed: {response.text}")
                    raise Exception(f"OAuth token exchange failed: {response.status_code}")
                
                token_data = response.json()
                logger.info(f"OAuth token exchange successful")
                
                return token_data
                
        except Exception as e:
            logger.error(f"Failed to exchange OAuth code: {e}")
            capture_exception(e)
            raise

    async def refresh_oauth_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh OAuth2 access token."""
        try:
            await self.rate_limiter.wait_if_needed()
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://services.leadconnectorhq.com/oauth/token",
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    data={
                        'client_id': self.oauth_client_id,
                        'client_secret': self.oauth_client_secret,
                        'grant_type': 'refresh_token',
                        'refresh_token': refresh_token
                    }
                )
                
                if response.status_code != 200:
                    logger.error(f"OAuth token refresh failed: {response.text}")
                    raise Exception(f"OAuth token refresh failed: {response.status_code}")
                
                token_data = response.json()
                logger.info(f"OAuth token refresh successful")
                
                return token_data
                
        except Exception as e:
            logger.error(f"Failed to refresh OAuth token: {e}")
            capture_exception(e)
            raise

    # =============================================================================
    # HTTP CLIENT WITH RETRY LOGIC
    # =============================================================================

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Dict[str, Any] = None,
        params: Dict[str, Any] = None,
        headers: Dict[str, str] = None,
        max_retries: int = 3,
        use_v2_api: bool = False
    ) -> httpx.Response:
        """Make HTTP request with retry logic and rate limiting."""
        base_url = self.v2_base_url if use_v2_api else self.base_url
        url = f"{base_url}/{endpoint.lstrip('/')}"
        
        request_headers = self.headers.copy()
        if headers:
            request_headers.update(headers)
        
        for attempt in range(max_retries + 1):
            try:
                await self.rate_limiter.wait_if_needed()
                
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.request(
                        method=method,
                        url=url,
                        json=data,
                        params=params,
                        headers=request_headers
                    )
                    
                    # Handle rate limiting
                    if response.status_code == 429:
                        retry_after = int(response.headers.get('Retry-After', 60))
                        logger.warning(f"Rate limited, retrying after {retry_after} seconds")
                        self.rate_limiter.set_retry_after(retry_after)
                        
                        if attempt < max_retries:
                            continue
                    
                    # Handle server errors with exponential backoff
                    if response.status_code >= 500 and attempt < max_retries:
                        wait_time = (2 ** attempt) + random.uniform(0, 1)
                        logger.warning(f"Server error {response.status_code}, retrying in {wait_time:.1f}s")
                        await asyncio.sleep(wait_time)
                        continue
                    
                    return response
                    
            except httpx.TimeoutException as e:
                if attempt < max_retries:
                    wait_time = (2 ** attempt) + random.uniform(0, 1)
                    logger.warning(f"Request timeout, retrying in {wait_time:.1f}s")
                    await asyncio.sleep(wait_time)
                    continue
                raise
            except httpx.RequestError as e:
                if attempt < max_retries:
                    wait_time = (2 ** attempt) + random.uniform(0, 1)
                    logger.warning(f"Request error: {e}, retrying in {wait_time:.1f}s")
                    await asyncio.sleep(wait_time)
                    continue
                raise
        
        # This should never be reached, but just in case
        raise Exception(f"Max retries exceeded for {method} {url}")

    # =============================================================================
    # CONTACT MANAGEMENT
    # =============================================================================

    async def create_contact(
        self,
        workspace_id: str,
        email: str = None,
        phone: str = None,
        first_name: str = None,
        last_name: str = None,
        tags: List[str] = None,
        custom_fields: Dict[str, Any] = None,
        source: str = "HODOS Marketing"
    ) -> Dict[str, Any]:
        """Create a new contact in GHL."""
        try:
            payload = {
                "locationId": self.location_id,
                "source": source
            }
            
            if email:
                payload["email"] = email
            if phone:
                payload["phone"] = phone
            if first_name:
                payload["firstName"] = first_name
            if last_name:
                payload["lastName"] = last_name
            if tags:
                payload["tags"] = tags
            if custom_fields:
                payload["customFields"] = custom_fields
            
            response = await self._make_request(
                method="POST",
                endpoint="contacts",
                data=payload,
                use_v2_api=True
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Failed to create contact: {response.status_code} - {response.text}")
                raise Exception(f"Failed to create contact: {response.status_code}")
            
            contact_data = response.json().get("contact", response.json())
            
            # Store locally
            await self._store_contact_locally(workspace_id, contact_data)
            
            increment_counter("ghl_contacts_created")
            logger.info(f"Created GHL contact: {contact_data.get('id')}")
            
            return contact_data
            
        except Exception as e:
            logger.error(f"Failed to create GHL contact: {e}")
            capture_exception(e)
            raise

    async def update_contact(
        self,
        contact_id: str,
        email: str = None,
        phone: str = None,
        first_name: str = None,
        last_name: str = None,
        tags: List[str] = None,
        custom_fields: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Update existing contact in GHL."""
        try:
            payload = {}
            
            if email is not None:
                payload["email"] = email
            if phone is not None:
                payload["phone"] = phone
            if first_name is not None:
                payload["firstName"] = first_name
            if last_name is not None:
                payload["lastName"] = last_name
            if tags is not None:
                payload["tags"] = tags
            if custom_fields is not None:
                payload["customFields"] = custom_fields
            
            response = await self._make_request(
                method="PUT",
                endpoint=f"contacts/{contact_id}",
                data=payload,
                use_v2_api=True
            )
            
            if response.status_code != 200:
                logger.error(f"Failed to update contact: {response.status_code} - {response.text}")
                raise Exception(f"Failed to update contact: {response.status_code}")
            
            contact_data = response.json().get("contact", response.json())
            
            increment_counter("ghl_contacts_updated")
            logger.info(f"Updated GHL contact: {contact_id}")
            
            return contact_data
            
        except Exception as e:
            logger.error(f"Failed to update GHL contact: {e}")
            capture_exception(e)
            raise

    async def delete_contact(self, contact_id: str) -> bool:
        """Delete contact from GHL."""
        try:
            response = await self._make_request(
                method="DELETE",
                endpoint=f"contacts/{contact_id}",
                use_v2_api=True
            )
            
            if response.status_code not in [200, 204]:
                logger.error(f"Failed to delete contact: {response.status_code} - {response.text}")
                return False
            
            # Remove from local database
            existing = await self.db.execute(
                select(GHLContact).where(GHLContact.ghl_id == contact_id)
            )
            contact = existing.scalar_one_or_none()
            if contact:
                await self.db.delete(contact)
                await self.db.commit()
            
            increment_counter("ghl_contacts_deleted")
            logger.info(f"Deleted GHL contact: {contact_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete GHL contact: {e}")
            capture_exception(e)
            return False

    async def get_contact(self, contact_id: str) -> Optional[Dict[str, Any]]:
        """Get contact from GHL by ID."""
        try:
            response = await self._make_request(
                method="GET",
                endpoint=f"contacts/{contact_id}",
                use_v2_api=True
            )
            
            if response.status_code != 200:
                if response.status_code == 404:
                    return None
                logger.error(f"Failed to get contact: {response.status_code} - {response.text}")
                raise Exception(f"Failed to get contact: {response.status_code}")
            
            return response.json().get("contact", response.json())
            
        except Exception as e:
            logger.error(f"Failed to get GHL contact: {e}")
            capture_exception(e)
            raise

    async def search_contacts(
        self,
        query: str = None,
        email: str = None,
        phone: str = None,
        tags: List[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """Search contacts in GHL."""
        try:
            params = {
                "locationId": self.location_id,
                "limit": min(limit, 1000),  # GHL max limit
                "offset": offset
            }
            
            if query:
                params["query"] = query
            if email:
                params["email"] = email
            if phone:
                params["phone"] = phone
            if tags:
                params["tags"] = ",".join(tags)
            
            response = await self._make_request(
                method="GET",
                endpoint="contacts",
                params=params,
                use_v2_api=True
            )
            
            if response.status_code != 200:
                logger.error(f"Failed to search contacts: {response.status_code} - {response.text}")
                raise Exception(f"Failed to search contacts: {response.status_code}")
            
            result = response.json()
            return {
                "contacts": result.get("contacts", []),
                "total": result.get("total", len(result.get("contacts", []))),
                "offset": offset,
                "limit": limit
            }
            
        except Exception as e:
            logger.error(f"Failed to search GHL contacts: {e}")
            capture_exception(e)
            raise

    async def bulk_update_contacts(
        self,
        updates: List[Dict[str, Any]],
        batch_size: int = 50
    ) -> Dict[str, Any]:
        """Bulk update contacts with batching."""
        results = {
            "total": len(updates),
            "updated": 0,
            "failed": 0,
            "errors": []
        }
        
        # Process in batches to respect rate limits
        for i in range(0, len(updates), batch_size):
            batch = updates[i:i + batch_size]
            
            for update in batch:
                try:
                    contact_id = update.pop("contact_id")
                    await self.update_contact(contact_id, **update)
                    results["updated"] += 1
                except Exception as e:
                    results["failed"] += 1
                    results["errors"].append({
                        "contact_id": update.get("contact_id"),
                        "error": str(e)
                    })
            
            # Small delay between batches
            if i + batch_size < len(updates):
                await asyncio.sleep(0.5)
        
        logger.info(f"Bulk contact update completed: {results['updated']} updated, {results['failed']} failed")
        return results

    async def create_campaign(
        self,
        workspace_id: str,
        name: str,
        message: str,
        workflow_id: str = None,
        tags: List[str] = None,
        schedule_time: datetime = None,
        segment_filters: Dict[str, Any] = None,
        campaign_type: str = "sms"
    ) -> GHLCampaign:
        """Create a new campaign in GHL (SMS or Email)."""
        try:
            # Create workflow if not provided
            if not workflow_id:
                workflow_data = {
                    "name": f"{campaign_type.upper()} Campaign: {name}",
                    "status": "active",
                    "version": 2,
                    "locationId": self.location_id,
                    "trigger": {
                        "type": "manual"
                    },
                    "actions": [{
                        "type": "SEND_SMS" if campaign_type == "sms" else "SEND_EMAIL",
                        "sms": {"template": message} if campaign_type == "sms" else None,
                        "email": {"template": message} if campaign_type == "email" else None
                    }]
                }

                workflow_response = await self._make_request(
                    method="POST",
                    endpoint="workflows",
                    data=workflow_data,
                    use_v2_api=True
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
                ghl_location_id=self.location_id,
                settings={"type": campaign_type}
            )

            self.db.add(campaign)
            await self.db.commit()
            await self.db.refresh(campaign)

            increment_counter("ghl_campaigns_created")
            logger.info(f"Created GHL {campaign_type} campaign: {campaign.id}")

            return campaign

        except Exception as e:
            logger.error(f"Failed to create GHL campaign: {e}")
            capture_exception(e)
            raise

    # =============================================================================
    # SMS OPERATIONS
    # =============================================================================

    async def send_sms(
        self,
        workspace_id: str,
        phone_number: str,
        message: str,
        contact_id: str = None,
        media_urls: List[str] = None
    ) -> Dict[str, Any]:
        """Send single SMS message through GHL."""
        try:
            # Find or create contact if not provided
            if not contact_id:
                contact_id = await self._find_or_create_contact_by_phone(
                    workspace_id, phone_number
                )
            
            # Prepare message data
            message_data = {
                "type": "SMS",
                "contactId": contact_id,
                "message": message
            }
            
            if media_urls:
                message_data["mediaUrls"] = media_urls
            
            response = await self._make_request(
                method="POST",
                endpoint="conversations/messages",
                data=message_data,
                use_v2_api=True
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Failed to send SMS: {response.status_code} - {response.text}")
                raise Exception(f"Failed to send SMS: {response.status_code}")
            
            message_response = response.json()
            
            # Store message locally
            await self._store_message_locally(
                workspace_id=workspace_id,
                message_data=message_response,
                phone_number=phone_number,
                message_text=message,
                direction="outbound",
                status=MessageStatus.SENT
            )
            
            increment_counter("ghl_sms_sent")
            logger.info(f"Sent SMS to {phone_number}")
            
            return message_response
            
        except Exception as e:
            logger.error(f"Failed to send SMS: {e}")
            capture_exception(e)
            raise

    async def send_bulk_sms(
        self,
        workspace_id: str,
        recipients: List[Dict[str, Any]],
        message: str,
        batch_size: int = 50
    ) -> Dict[str, Any]:
        """Send bulk SMS with batching and rate limiting."""
        results = {
            "total": len(recipients),
            "sent": 0,
            "failed": 0,
            "errors": []
        }
        
        # Process in batches
        for i in range(0, len(recipients), batch_size):
            batch = recipients[i:i + batch_size]
            
            for recipient in batch:
                try:
                    phone_number = recipient.get("phone")
                    contact_id = recipient.get("contact_id")
                    
                    if not phone_number:
                        raise ValueError("Phone number required for SMS")
                    
                    await self.send_sms(
                        workspace_id=workspace_id,
                        phone_number=phone_number,
                        message=message,
                        contact_id=contact_id
                    )
                    
                    results["sent"] += 1
                    
                except Exception as e:
                    results["failed"] += 1
                    results["errors"].append({
                        "recipient": recipient,
                        "error": str(e)
                    })
                    logger.error(f"Failed to send SMS to {recipient}: {e}")
                
                # Small delay between messages
                await asyncio.sleep(0.1)
            
            # Delay between batches
            if i + batch_size < len(recipients):
                await asyncio.sleep(1.0)
        
        logger.info(f"Bulk SMS completed: {results['sent']} sent, {results['failed']} failed")
        return results

    # =============================================================================
    # TAG MANAGEMENT
    # =============================================================================

    async def create_tag(self, tag_name: str, color: str = "#3B82F6") -> Dict[str, Any]:
        """Create a new tag in GHL."""
        try:
            tag_data = {
                "locationId": self.location_id,
                "name": tag_name,
                "color": color
            }
            
            response = await self._make_request(
                method="POST",
                endpoint="tags",
                data=tag_data,
                use_v2_api=True
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Failed to create tag: {response.status_code} - {response.text}")
                raise Exception(f"Failed to create tag: {response.status_code}")
            
            tag_response = response.json()
            increment_counter("ghl_tags_created")
            logger.info(f"Created GHL tag: {tag_name}")
            
            return tag_response
            
        except Exception as e:
            logger.error(f"Failed to create GHL tag: {e}")
            capture_exception(e)
            raise

    async def add_tags_to_contact(self, contact_id: str, tags: List[str]) -> bool:
        """Add tags to a contact."""
        try:
            tag_data = {
                "tags": tags
            }
            
            response = await self._make_request(
                method="POST",
                endpoint=f"contacts/{contact_id}/tags",
                data=tag_data,
                use_v2_api=True
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Failed to add tags: {response.status_code} - {response.text}")
                return False
            
            increment_counter("ghl_tags_added")
            logger.info(f"Added tags {tags} to contact {contact_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to add tags to contact: {e}")
            capture_exception(e)
            return False

    async def remove_tags_from_contact(self, contact_id: str, tags: List[str]) -> bool:
        """Remove tags from a contact."""
        try:
            tag_data = {
                "tags": tags
            }
            
            response = await self._make_request(
                method="DELETE",
                endpoint=f"contacts/{contact_id}/tags",
                data=tag_data,
                use_v2_api=True
            )
            
            if response.status_code not in [200, 204]:
                logger.error(f"Failed to remove tags: {response.status_code} - {response.text}")
                return False
            
            increment_counter("ghl_tags_removed")
            logger.info(f"Removed tags {tags} from contact {contact_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to remove tags from contact: {e}")
            capture_exception(e)
            return False

    async def bulk_tag_contacts(
        self,
        contact_ids: List[str],
        tags_to_add: List[str] = None,
        tags_to_remove: List[str] = None,
        batch_size: int = 50
    ) -> Dict[str, Any]:
        """Bulk tag operations on multiple contacts."""
        results = {
            "total": len(contact_ids),
            "processed": 0,
            "failed": 0,
            "errors": []
        }
        
        # Process in batches
        for i in range(0, len(contact_ids), batch_size):
            batch = contact_ids[i:i + batch_size]
            
            for contact_id in batch:
                try:
                    if tags_to_add:
                        await self.add_tags_to_contact(contact_id, tags_to_add)
                    
                    if tags_to_remove:
                        await self.remove_tags_from_contact(contact_id, tags_to_remove)
                    
                    results["processed"] += 1
                    
                except Exception as e:
                    results["failed"] += 1
                    results["errors"].append({
                        "contact_id": contact_id,
                        "error": str(e)
                    })
                
                # Small delay between operations
                await asyncio.sleep(0.1)
            
            # Delay between batches
            if i + batch_size < len(contact_ids):
                await asyncio.sleep(0.5)
        
        logger.info(f"Bulk tag operation completed: {results['processed']} processed, {results['failed']} failed")
        return results

    async def get_all_tags(self) -> List[Dict[str, Any]]:
        """Get all tags from GHL."""
        try:
            response = await self._make_request(
                method="GET",
                endpoint="tags",
                params={"locationId": self.location_id},
                use_v2_api=True
            )
            
            if response.status_code != 200:
                logger.error(f"Failed to get tags: {response.status_code} - {response.text}")
                raise Exception(f"Failed to get tags: {response.status_code}")
            
            return response.json().get("tags", [])
            
        except Exception as e:
            logger.error(f"Failed to get GHL tags: {e}")
            capture_exception(e)
            raise

    # =============================================================================
    # PIPELINE MANAGEMENT
    # =============================================================================

    async def create_pipeline(
        self,
        name: str,
        stages: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Create a new pipeline in GHL."""
        try:
            pipeline_data = {
                "locationId": self.location_id,
                "name": name,
                "stages": stages
            }
            
            response = await self._make_request(
                method="POST",
                endpoint="pipelines",
                data=pipeline_data,
                use_v2_api=True
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Failed to create pipeline: {response.status_code} - {response.text}")
                raise Exception(f"Failed to create pipeline: {response.status_code}")
            
            pipeline = response.json()
            increment_counter("ghl_pipelines_created")
            logger.info(f"Created GHL pipeline: {name}")
            
            return pipeline
            
        except Exception as e:
            logger.error(f"Failed to create GHL pipeline: {e}")
            capture_exception(e)
            raise

    async def create_opportunity(
        self,
        contact_id: str,
        pipeline_id: str,
        stage_id: str,
        name: str,
        value: float = None,
        custom_fields: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Create opportunity in GHL pipeline."""
        try:
            opportunity_data = {
                "contactId": contact_id,
                "pipelineId": pipeline_id,
                "pipelineStageId": stage_id,
                "name": name,
                "status": "open"
            }
            
            if value is not None:
                opportunity_data["monetaryValue"] = value
            
            if custom_fields:
                opportunity_data["customFields"] = custom_fields
            
            response = await self._make_request(
                method="POST",
                endpoint="opportunities",
                data=opportunity_data,
                use_v2_api=True
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Failed to create opportunity: {response.status_code} - {response.text}")
                raise Exception(f"Failed to create opportunity: {response.status_code}")
            
            opportunity = response.json()
            increment_counter("ghl_opportunities_created")
            logger.info(f"Created GHL opportunity: {name}")
            
            return opportunity
            
        except Exception as e:
            logger.error(f"Failed to create GHL opportunity: {e}")
            capture_exception(e)
            raise

    async def move_opportunity_stage(
        self,
        opportunity_id: str,
        new_stage_id: str,
        notes: str = None
    ) -> Dict[str, Any]:
        """Move opportunity to different pipeline stage."""
        try:
            update_data = {
                "pipelineStageId": new_stage_id
            }
            
            if notes:
                update_data["notes"] = notes
            
            response = await self._make_request(
                method="PUT",
                endpoint=f"opportunities/{opportunity_id}",
                data=update_data,
                use_v2_api=True
            )
            
            if response.status_code != 200:
                logger.error(f"Failed to move opportunity: {response.status_code} - {response.text}")
                raise Exception(f"Failed to move opportunity: {response.status_code}")
            
            opportunity = response.json()
            increment_counter("ghl_opportunities_moved")
            logger.info(f"Moved opportunity {opportunity_id} to stage {new_stage_id}")
            
            return opportunity
            
        except Exception as e:
            logger.error(f"Failed to move GHL opportunity: {e}")
            capture_exception(e)
            raise

    # =============================================================================
    # APPOINTMENT MANAGEMENT
    # =============================================================================

    async def create_appointment(
        self,
        contact_id: str,
        calendar_id: str,
        start_time: datetime,
        end_time: datetime = None,
        title: str = "Appointment",
        notes: str = None
    ) -> Dict[str, Any]:
        """Create appointment in GHL calendar."""
        try:
            if not end_time:
                end_time = start_time + timedelta(minutes=30)
            
            appointment_data = {
                "calendarId": calendar_id,
                "contactId": contact_id,
                "startTime": start_time.isoformat(),
                "endTime": end_time.isoformat(),
                "title": title,
                "appointmentStatus": "confirmed"
            }
            
            if notes:
                appointment_data["notes"] = notes
            
            response = await self._make_request(
                method="POST",
                endpoint="appointments",
                data=appointment_data,
                use_v2_api=True
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Failed to create appointment: {response.status_code} - {response.text}")
                raise Exception(f"Failed to create appointment: {response.status_code}")
            
            appointment = response.json()
            increment_counter("ghl_appointments_created")
            logger.info(f"Created GHL appointment: {appointment.get('id')}")
            
            return appointment
            
        except Exception as e:
            logger.error(f"Failed to create GHL appointment: {e}")
            capture_exception(e)
            raise

    async def reschedule_appointment(
        self,
        appointment_id: str,
        new_start_time: datetime,
        new_end_time: datetime = None
    ) -> Dict[str, Any]:
        """Reschedule existing appointment."""
        try:
            if not new_end_time:
                new_end_time = new_start_time + timedelta(minutes=30)
            
            update_data = {
                "startTime": new_start_time.isoformat(),
                "endTime": new_end_time.isoformat(),
                "appointmentStatus": "confirmed"
            }
            
            response = await self._make_request(
                method="PUT",
                endpoint=f"appointments/{appointment_id}",
                data=update_data,
                use_v2_api=True
            )
            
            if response.status_code != 200:
                logger.error(f"Failed to reschedule appointment: {response.status_code} - {response.text}")
                raise Exception(f"Failed to reschedule appointment: {response.status_code}")
            
            appointment = response.json()
            increment_counter("ghl_appointments_rescheduled")
            logger.info(f"Rescheduled GHL appointment: {appointment_id}")
            
            return appointment
            
        except Exception as e:
            logger.error(f"Failed to reschedule GHL appointment: {e}")
            capture_exception(e)
            raise

    async def cancel_appointment(self, appointment_id: str) -> bool:
        """Cancel appointment."""
        try:
            response = await self._make_request(
                method="DELETE",
                endpoint=f"appointments/{appointment_id}",
                use_v2_api=True
            )
            
            if response.status_code not in [200, 204]:
                logger.error(f"Failed to cancel appointment: {response.status_code} - {response.text}")
                return False
            
            increment_counter("ghl_appointments_cancelled")
            logger.info(f"Cancelled GHL appointment: {appointment_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to cancel GHL appointment: {e}")
            capture_exception(e)
            return False

    async def get_calendar_availability(
        self,
        calendar_id: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """Get calendar availability slots."""
        try:
            params = {
                "calendarId": calendar_id,
                "startDate": start_date.isoformat(),
                "endDate": end_date.isoformat()
            }
            
            response = await self._make_request(
                method="GET",
                endpoint="calendars/slots",
                params=params,
                use_v2_api=True
            )
            
            if response.status_code != 200:
                logger.error(f"Failed to get availability: {response.status_code} - {response.text}")
                raise Exception(f"Failed to get availability: {response.status_code}")
            
            return response.json().get("slots", [])
            
        except Exception as e:
            logger.error(f"Failed to get GHL calendar availability: {e}")
            capture_exception(e)
            raise

    # =============================================================================
    # EMAIL OPERATIONS
    # =============================================================================

    async def send_email(
        self,
        workspace_id: str,
        contact_id: str,
        subject: str,
        html_content: str,
        from_email: str,
        reply_to: str = None
    ) -> Dict[str, Any]:
        """Send single email through GHL."""
        try:
            email_data = {
                "type": "Email",
                "contactId": contact_id,
                "subject": subject,
                "htmlBody": html_content,
                "fromEmail": from_email
            }
            
            if reply_to:
                email_data["replyTo"] = reply_to
            
            response = await self._make_request(
                method="POST",
                endpoint="conversations/messages",
                data=email_data,
                use_v2_api=True
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Failed to send email: {response.status_code} - {response.text}")
                raise Exception(f"Failed to send email: {response.status_code}")
            
            email_response = response.json()
            
            # Store email locally
            await self._store_message_locally(
                workspace_id=workspace_id,
                message_data=email_response,
                message_text=html_content,
                direction="outbound",
                status=MessageStatus.SENT
            )
            
            increment_counter("ghl_emails_sent")
            logger.info(f"Sent email to contact {contact_id}")
            
            return email_response
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            capture_exception(e)
            raise

    async def create_email_template(
        self,
        name: str,
        subject: str,
        html_content: str,
        is_shared: bool = False
    ) -> Dict[str, Any]:
        """Create email template in GHL."""
        try:
            template_data = {
                "locationId": self.location_id,
                "name": name,
                "subject": subject,
                "body": html_content,
                "isShared": is_shared
            }
            
            response = await self._make_request(
                method="POST",
                endpoint="templates",
                data=template_data,
                use_v2_api=True
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Failed to create email template: {response.status_code} - {response.text}")
                raise Exception(f"Failed to create email template: {response.status_code}")
            
            template = response.json()
            increment_counter("ghl_email_templates_created")
            logger.info(f"Created email template: {name}")
            
            return template
            
        except Exception as e:
            logger.error(f"Failed to create email template: {e}")
            capture_exception(e)
            raise

    async def send_newsletter(
        self,
        workspace_id: str,
        template_id: str,
        subject: str,
        contact_ids: List[str],
        from_email: str,
        batch_size: int = 50
    ) -> Dict[str, Any]:
        """Send newsletter to multiple contacts."""
        results = {
            "total": len(contact_ids),
            "sent": 0,
            "failed": 0,
            "errors": []
        }
        
        # Get template content
        template = await self._get_email_template(template_id)
        if not template:
            raise Exception("Email template not found")
        
        # Process in batches
        for i in range(0, len(contact_ids), batch_size):
            batch = contact_ids[i:i + batch_size]
            
            for contact_id in batch:
                try:
                    await self.send_email(
                        workspace_id=workspace_id,
                        contact_id=contact_id,
                        subject=subject,
                        html_content=template["body"],
                        from_email=from_email
                    )
                    
                    results["sent"] += 1
                    
                except Exception as e:
                    results["failed"] += 1
                    results["errors"].append({
                        "contact_id": contact_id,
                        "error": str(e)
                    })
                
                # Small delay between emails
                await asyncio.sleep(0.2)
            
            # Delay between batches
            if i + batch_size < len(contact_ids):
                await asyncio.sleep(1.0)
        
        logger.info(f"Newsletter sent: {results['sent']} sent, {results['failed']} failed")
        return results

    # =============================================================================
    # WORKFLOW AUTOMATION
    # =============================================================================

    async def create_advanced_workflow(
        self,
        workspace_id: str,
        name: str,
        trigger: Dict[str, Any],
        actions: List[Dict[str, Any]],
        conditions: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create advanced workflow with conditions and multiple actions."""
        try:
            workflow_data = {
                "locationId": self.location_id,
                "name": name,
                "status": "active",
                "version": 2,
                "trigger": trigger,
                "actions": actions
            }
            
            if conditions:
                workflow_data["conditions"] = conditions
            
            response = await self._make_request(
                method="POST",
                endpoint="workflows",
                data=workflow_data,
                use_v2_api=True
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Failed to create workflow: {response.status_code} - {response.text}")
                raise Exception(f"Failed to create workflow: {response.status_code}")
            
            workflow_response = response.json()
            
            # Store locally
            await self._store_workflow_locally(workspace_id, workflow_response)
            
            increment_counter("ghl_workflows_created")
            logger.info(f"Created GHL workflow: {name}")
            
            return workflow_response
            
        except Exception as e:
            logger.error(f"Failed to create GHL workflow: {e}")
            capture_exception(e)
            raise

    async def trigger_workflow(
        self,
        workflow_id: str,
        contact_id: str,
        custom_data: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Trigger workflow for specific contact."""
        try:
            trigger_data = {
                "contactId": contact_id,
                "eventData": custom_data or {}
            }
            
            response = await self._make_request(
                method="POST",
                endpoint=f"workflows/{workflow_id}/subscribers",
                data=trigger_data,
                use_v2_api=True
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Failed to trigger workflow: {response.status_code} - {response.text}")
                raise Exception(f"Failed to trigger workflow: {response.status_code}")
            
            result = response.json()
            increment_counter("ghl_workflows_triggered")
            logger.info(f"Triggered workflow {workflow_id} for contact {contact_id}")
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to trigger workflow: {e}")
            capture_exception(e)
            raise

    # =============================================================================
    # WEBHOOK MANAGEMENT
    # =============================================================================

    async def register_webhook(
        self,
        webhook_url: str,
        events: List[str]
    ) -> Dict[str, Any]:
        """Register webhook endpoint with GHL."""
        try:
            webhook_data = {
                "locationId": self.location_id,
                "url": webhook_url,
                "events": events,
                "isActive": True
            }
            
            response = await self._make_request(
                method="POST",
                endpoint="webhooks",
                data=webhook_data,
                use_v2_api=True
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Failed to register webhook: {response.status_code} - {response.text}")
                raise Exception(f"Failed to register webhook: {response.status_code}")
            
            webhook = response.json()
            increment_counter("ghl_webhooks_registered")
            logger.info(f"Registered webhook: {webhook_url}")
            
            return webhook
            
        except Exception as e:
            logger.error(f"Failed to register webhook: {e}")
            capture_exception(e)
            raise

    async def validate_webhook_signature(
        self,
        payload: str,
        signature: str,
        webhook_secret: str = None
    ) -> bool:
        """Validate webhook signature from GHL."""
        try:
            if not webhook_secret:
                webhook_secret = settings.GHL_WEBHOOK_SECRET
            
            if not webhook_secret:
                logger.warning("No webhook secret configured, skipping signature validation")
                return True
            
            expected_signature = hmac.new(
                webhook_secret.encode(),
                payload.encode(),
                hashlib.sha256
            ).hexdigest()
            
            # GHL uses different signature formats, try both
            signature_variants = [
                signature,
                signature.replace('sha256=', ''),
                f"sha256={expected_signature}"
            ]
            
            return any(
                hmac.compare_digest(expected_signature, variant.replace('sha256=', ''))
                for variant in signature_variants
            )
            
        except Exception as e:
            logger.error(f"Failed to validate webhook signature: {e}")
            return False

    async def send_campaign(
        self,
        campaign_id: str,
        contact_filters: Dict[str, Any] = None,
        test_mode: bool = False,
    ) -> dict[str, Any]:
        """Send SMS campaign through GHL."""
        try:
            # Get campaign
            campaign = await self.db.get(GHLCampaign, campaign_id)
            if not campaign:
                raise ValueError("Campaign not found")

            # Update campaign status
            campaign.status = CampaignStatus.SENDING
            campaign.started_at = datetime.now(UTC)

            # Get contacts from GHL
            contacts = await self._get_ghl_contacts(contact_filters or campaign.segment_filters)

            results = {
                "total": len(contacts),
                "sent": 0,
                "failed": 0,
                "messages": [],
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
                                "campaign_name": campaign.name,
                            },
                        }

                        response = await client.post(
                            f"{self.base_url}/workflows/{campaign.ghl_workflow_id}/subscribers",
                            headers=self.headers,
                            json=trigger_data,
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
                                sent_at=datetime.now(UTC),
                            )
                            self.db.add(message)

                            results["sent"] += 1
                            results["messages"].append({
                                "contact_id": contact["id"],
                                "status": "sent",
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
            campaign.completed_at = datetime.now(UTC)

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
        tags: list[str] | None = None,
        custom_fields: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Sync contacts from GHL CRM."""
        try:
            async with httpx.AsyncClient() as client:
                # Get contacts from GHL
                params = {
                    "locationId": self.location_id,
                    "limit": 100,
                }

                if tags:
                    params["tags"] = ",".join(tags)

                response = await client.get(
                    f"{self.base_url}/contacts/",
                    headers=self.headers,
                    params=params,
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
                                GHLContact.ghl_id == ghl_contact["id"],
                            ),
                        ),
                    )

                    contact = existing.scalar_one_or_none()

                    if not contact:
                        contact = GHLContact(
                            workspace_id=workspace_id,
                            ghl_id=ghl_contact["id"],
                            ghl_location_id=self.location_id,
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
                    contact.last_synced = datetime.now(UTC)

                    synced += 1

                await self.db.commit()

                return {
                    "total_contacts": len(ghl_contacts),
                    "synced": synced,
                    "sync_time": datetime.now(UTC).isoformat(),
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
        contact_id: str | None = None,
    ) -> GHLMessage:
        """Send a single SMS through GHL."""
        try:
            async with httpx.AsyncClient() as client:
                # If no contact_id, create/find contact first
                if not contact_id:
                    contact_data = {
                        "phone": phone_number,
                        "locationId": self.location_id,
                    }

                    contact_response = await client.post(
                        f"{self.base_url}/contacts/",
                        headers=self.headers,
                        json=contact_data,
                    )

                    if contact_response.status_code == 201:
                        contact_id = contact_response.json()["contact"]["id"]
                    else:
                        # Try to find existing contact
                        search_response = await client.get(
                            f"{self.base_url}/contacts/search",
                            headers=self.headers,
                            params={"phone": phone_number, "locationId": self.location_id},
                        )

                        if search_response.status_code == 200 and search_response.json()["contacts"]:
                            contact_id = search_response.json()["contacts"][0]["id"]
                        else:
                            raise Exception("Failed to create or find contact")

                # Send SMS via GHL conversations API
                message_data = {
                    "type": "SMS",
                    "contactId": contact_id,
                    "message": message,
                }

                response = await client.post(
                    f"{self.base_url}/conversations/messages",
                    headers=self.headers,
                    json=message_data,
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
                    sent_at=datetime.now(UTC),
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
        contact_id: str | None = None,
        status: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Get conversations from GHL."""
        try:
            async with httpx.AsyncClient() as client:
                params = {
                    "locationId": self.location_id,
                    "limit": limit,
                }

                if contact_id:
                    params["contactId"] = contact_id

                if status:
                    params["status"] = status

                response = await client.get(
                    f"{self.base_url}/conversations/",
                    headers=self.headers,
                    params=params,
                )

                if response.status_code != 200:
                    raise Exception(f"Failed to get conversations: {response.text}")

                conversations = response.json()["conversations"]

                # Store conversations locally
                for conv in conversations:
                    existing = await self.db.execute(
                        select(GHLConversation).where(
                            GHLConversation.ghl_id == conv["id"],
                        ),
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
                                conv.get("lastMessageDate", datetime.now(UTC).isoformat()),
                            ),
                            unread_count=conv.get("unreadCount", 0),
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
        actions: list[dict[str, Any]] = None,
    ) -> GHLWorkflow:
        """Create a workflow in GHL."""
        try:
            async with httpx.AsyncClient() as client:
                workflow_data = {
                    "name": name,
                    "status": "active",
                    "version": 2,
                    "locationId": self.location_id,
                    "trigger": {
                        "type": trigger_type,
                    },
                    "actions": actions or [
                        {
                            "type": "SEND_SMS",
                            "sms": {
                                "template": "{{message}}",
                            },
                        },
                    ],
                }

                response = await client.post(
                    f"{self.base_url}/workflows",
                    headers=self.headers,
                    json=workflow_data,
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
                    ghl_data=ghl_workflow,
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
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> dict[str, Any]:
        """Get campaign analytics from GHL."""
        try:
            # Get campaign
            campaign = await self.db.get(GHLCampaign, campaign_id)
            if not campaign:
                raise ValueError("Campaign not found")

            # Get message stats
            message_stats = await self.db.execute(
                select(
                    GHLMessage.status,
                    func.count(GHLMessage.id).label("count"),
                )
                .where(GHLMessage.campaign_id == campaign_id)
                .group_by(GHLMessage.status),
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
                        "endDate": end_date.isoformat() if end_date else None,
                    },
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
                    "completed_at": campaign.completed_at.isoformat() if campaign.completed_at else None,
                },
                "metrics": {
                    "total_messages": sum(stats_by_status.values()),
                    "sent": stats_by_status.get("sent", 0),
                    "delivered": stats_by_status.get("delivered", 0),
                    "failed": stats_by_status.get("failed", 0),
                    "replied": stats_by_status.get("replied", 0),
                },
                "workflow_stats": workflow_stats,
                "engagement": {
                    "reply_rate": self._calculate_reply_rate(stats_by_status),
                    "avg_response_time": await self._get_avg_response_time(campaign_id),
                },
            }

            return analytics

        except Exception as e:
            logger.error(f"Failed to get campaign analytics: {e}")
            capture_exception(e)
            raise

    async def process_webhook(
        self,
        webhook_data: dict[str, Any],
        webhook_type: str,
        signature: str | None = None,
    ) -> dict[str, Any]:
        """Process GHL webhook."""
        try:
            # Verify webhook signature if provided
            if signature and settings.GHL_WEBHOOK_SECRET:
                if not self._verify_webhook_signature(webhook_data, signature):
                    raise ValueError("Invalid webhook signature")

            # Log webhook
            webhook = GHLWebhook(
                type=webhook_type,
                data=webhook_data,
                processed=False,
            )
            self.db.add(webhook)
            await self.db.flush()

            result = {}

            if webhook_type == "ContactCreate" or webhook_type == "ContactUpdate":
                result = await self._process_contact_webhook(webhook_data)
            elif webhook_type == "ConversationUnreadUpdate":
                result = await self._process_conversation_webhook(webhook_data)
            elif webhook_type == "InboundMessage":
                result = await self._process_inbound_message_webhook(webhook_data)
            elif webhook_type == "OutboundMessage":
                result = await self._process_outbound_message_webhook(webhook_data)

            webhook.processed = True
            webhook.processed_at = datetime.now(UTC)

            await self.db.commit()

            return result

        except Exception as e:
            logger.error(f"Failed to process webhook: {e}")
            capture_exception(e)
            raise

    # Private helper methods

    async def _get_ghl_contacts(
        self,
        filters: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Get contacts from GHL based on filters."""
        async with httpx.AsyncClient() as client:
            params = {
                "locationId": self.location_id,
                "limit": 1000,  # Max allowed by GHL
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
                params=params,
            )

            if response.status_code != 200:
                raise Exception(f"Failed to get contacts: {response.text}")

            return response.json()["contacts"]

    def _verify_webhook_signature(
        self,
        payload: dict[str, Any],
        signature: str,
    ) -> bool:
        """Verify GHL webhook signature."""
        secret = settings.GHL_WEBHOOK_SECRET.encode()
        payload_str = str(payload).encode()

        expected_signature = hmac.new(
            secret,
            payload_str,
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(expected_signature, signature)

    def _calculate_reply_rate(
        self,
        stats: dict[str, int],
    ) -> float:
        """Calculate reply rate from stats."""
        total_sent = stats.get("sent", 0) + stats.get("delivered", 0)
        replied = stats.get("replied", 0)

        if total_sent == 0:
            return 0.0

        return (replied / total_sent) * 100

    async def _get_avg_response_time(
        self,
        campaign_id: str,
    ) -> float | None:
        """Get average response time for campaign."""
        # This would calculate based on conversation timestamps
        # For now, return a placeholder
        return None

    async def _process_contact_webhook(
        self,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        """Process contact create/update webhook."""
        contact_data = data.get("contact", {})

        # Sync contact to local database
        existing = await self.db.execute(
            select(GHLContact).where(
                GHLContact.ghl_id == contact_data["id"],
            ),
        )

        contact = existing.scalar_one_or_none()

        if not contact:
            contact = GHLContact(
                workspace_id=data.get("locationId"),
                ghl_id=contact_data["id"],
                ghl_location_id=data.get("locationId"),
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
        contact.last_synced = datetime.now(UTC)

        await self.db.commit()

        return {"status": "processed", "contact_id": contact.ghl_id}

    async def _process_conversation_webhook(
        self,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        """Process conversation update webhook."""
        conversation_data = data.get("conversation", {})

        # Update or create conversation record
        existing = await self.db.execute(
            select(GHLConversation).where(
                GHLConversation.ghl_id == conversation_data["id"],
            ),
        )

        conversation = existing.scalar_one_or_none()

        if not conversation:
            conversation = GHLConversation(
                workspace_id=data.get("locationId"),
                ghl_id=conversation_data["id"],
                ghl_contact_id=conversation_data["contactId"],
            )
            self.db.add(conversation)

        # Update conversation data
        conversation.status = conversation_data.get("status", "open")
        conversation.unread_count = conversation_data.get("unreadCount", 0)
        conversation.last_message = conversation_data.get("lastMessage", {}).get("body")
        conversation.last_message_date = datetime.fromisoformat(
            conversation_data.get("lastMessageDate", datetime.now(UTC).isoformat()),
        )

        await self.db.commit()

        return {"status": "processed", "conversation_id": conversation.ghl_id}

    async def _process_inbound_message_webhook(
        self,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        """Process inbound message webhook."""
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
            received_at=datetime.now(UTC),
        )

        self.db.add(message)

        # Update conversation if exists
        if message_data.get("conversationId"):
            existing = await self.db.execute(
                select(GHLConversation).where(
                    GHLConversation.ghl_id == message_data["conversationId"],
                ),
            )

            conversation = existing.scalar_one_or_none()
            if conversation:
                conversation.last_message = message_data.get("body")
                conversation.last_message_date = datetime.now(UTC)
                conversation.unread_count += 1

        await self.db.commit()

        # Check for auto-response triggers
        await self._check_auto_response(message_data)

        return {"status": "processed", "message_id": message.ghl_message_id}

    async def _process_outbound_message_webhook(
        self,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        """Process outbound message webhook."""
        message_data = data.get("message", {})

        # Update message status
        existing = await self.db.execute(
            select(GHLMessage).where(
                GHLMessage.ghl_message_id == message_data["id"],
            ),
        )

        message = existing.scalar_one_or_none()

        if message:
            if message_data.get("status") == "delivered":
                message.status = MessageStatus.DELIVERED
                message.delivered_at = datetime.now(UTC)
            elif message_data.get("status") == "failed":
                message.status = MessageStatus.FAILED
                message.error = message_data.get("error")

        await self.db.commit()

        return {"status": "processed", "message_id": message_data["id"]}

    async def _check_auto_response(
        self,
        message_data: dict[str, Any],
    ) -> None:
        """Check if message triggers any auto-response."""
        # Check for opt-out keywords
        message_text = message_data.get("body", "").upper()
        opt_out_keywords = ["STOP", "UNSUBSCRIBE", "CANCEL", "QUIT", "END"]

        if any(keyword in message_text for keyword in opt_out_keywords):
            # Trigger opt-out workflow
            logger.info(f"Opt-out detected for contact {message_data.get('contactId')}")
            # You can trigger a specific GHL workflow here    # Email Campaign Methods

    async def create_email_campaign(
        self,
        workspace_id: str,
        name: str,
        subject: str,
        content: str,
        from_email: str,
        reply_to: str | None = None,
        tags: list[str] | None = None,
        segment_filters: dict[str, Any] | None = None,
        schedule_time: datetime | None = None,
    ) -> dict[str, Any]:
        """Create email campaign in GHL."""
        # Create campaign data
        campaign_data = {
            "name": name,
            "type": "email",
            "subject": subject,
            "content": content,
            "fromEmail": from_email,
            "replyTo": reply_to or from_email,
            "tags": tags or [],
            "scheduleTime": schedule_time.isoformat() if schedule_time else None,
        }

        try:
            async with httpx.AsyncClient() as client:
                # Create email campaign workflow
                response = await client.post(
                    f"{self.base_url}/campaigns",
                    headers=self.headers,
                    json=campaign_data,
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
                            "reply_to": reply_to,
                        },
                        schedule_time=schedule_time,
                    )

                    self.db.add(db_campaign)
                    await self.db.commit()
                    await self.db.refresh(db_campaign)

                    return {
                        "campaign": db_campaign,
                        "ghl_response": ghl_campaign,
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
        contact_filters: dict[str, Any] | None = None,
        test_mode: bool = False,
    ) -> dict[str, Any]:
        """Send email campaign to contacts."""
        # Get campaign
        campaign = await self.db.get(GHLCampaign, campaign_id)
        if not campaign:
            raise ValueError("Campaign not found")

        # Get contacts based on filters
        contacts = await self._get_campaign_contacts(
            workspace_id=campaign.workspace_id,
            filters=contact_filters or {},
            tags=campaign.tags,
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
                        "testMode": test_mode,
                    },
                )

                if response.status_code == 200:
                    result = response.json()

                    # Update campaign stats
                    campaign.total_recipients = len(contacts)
                    campaign.status = "sending"
                    campaign.started_at = datetime.now(UTC)

                    await self.db.commit()

                    return {
                        "status": "sent",
                        "recipients": len(contacts),
                        "ghl_response": result,
                    }
                else:
                    logger.error(f"GHL email send failed: {response.text}")
                    raise Exception(f"Failed to send email campaign: {response.text}")

        except Exception as e:
            logger.error(f"Error sending email campaign: {e}")
            raise

    async def generate_email_content(
        self,
        business_info: dict[str, Any],
        campaign_goal: str,
        target_audience: str,
        tone: str = "professional",
        include_images: bool = False,
    ) -> dict[str, Any]:
        """Generate AI-optimized email content."""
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
            response = await self.openai_client.chat.completions.create(
                model="gpt-4-turbo-preview",
                messages=[
                    {"role": "system", "content": "You are an expert email marketing specialist who creates high-converting campaigns."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=2000,
            )

            content = response.choices[0].message.content

            # Parse AI response into structured format
            email_content = self._parse_email_content(content)

            # Generate images if requested
            if include_images:
                email_content["images"] = await self._generate_email_images(
                    business_info=business_info,
                    campaign_goal=campaign_goal,
                )

            return email_content

        except Exception as e:
            logger.error(f"Error generating email content: {e}")
            raise

    async def track_email_performance(
        self,
        campaign_id: str,
    ) -> dict[str, Any]:
        """Track email campaign performance metrics."""
        try:
            async with httpx.AsyncClient() as client:
                # Get campaign analytics from GHL
                response = await client.get(
                    f"{self.base_url}/campaigns/{campaign_id}/analytics",
                    headers=self.headers,
                )

                if response.status_code == 200:
                    analytics = response.json()

                    # Update local campaign stats
                    campaign = await self.db.get(GHLCampaign, campaign_id)
                    if campaign:
                        stats = campaign.performance_stats or {}
                        stats.update({
                            "opens": analytics.get("opens", 0),
                            "clicks": analytics.get("clicks", 0),
                            "bounces": analytics.get("bounces", 0),
                            "unsubscribes": analytics.get("unsubscribes", 0),
                            "open_rate": analytics.get("openRate", 0),
                            "click_rate": analytics.get("clickRate", 0),
                            "last_updated": datetime.now(UTC).isoformat(),
                        })
                        campaign.performance_stats = stats
                        await self.db.commit()

                    return analytics
                else:
                    logger.error(f"Failed to get email analytics: {response.text}")
                    return {}

        except Exception as e:
            logger.error(f"Error tracking email performance: {e}")
            return {}

    async def _parse_email_content(self, ai_response: str) -> dict[str, Any]:
        """Parse AI-generated email content into structured format."""
        try:
            # Simple parsing logic - in production, use more robust parsing
            lines = ai_response.strip().split("\n")

            content = {
                "subject": "",
                "preview_text": "",
                "html_content": "",
                "cta_suggestions": [],
                "ab_variations": [],
            }

            section = None
            for line in lines:
                line = line.strip()
                if "Subject:" in line:
                    content["subject"] = line.replace("Subject:", "").strip()
                elif "Preview:" in line:
                    content["preview_text"] = line.replace("Preview:", "").strip()
                elif "HTML Content:" in line:
                    section = "html"
                    content["html_content"] = ""
                elif "CTA Suggestions:" in line:
                    section = "cta"
                elif "A/B Variations:" in line:
                    section = "ab"
                elif section == "html" and line:
                    content["html_content"] += line + "\n"
                elif section == "cta" and line.startswith("-"):
                    content["cta_suggestions"].append(line[1:].strip())
                elif section == "ab" and line.startswith("-"):
                    content["ab_variations"].append(line[1:].strip())

            return content

        except Exception as e:
            logger.error(f"Error parsing email content: {e}")
            return {
                "subject": "Email Campaign",
                "preview_text": "Check out our latest offer",
                "html_content": ai_response,
                "cta_suggestions": ["Learn More", "Shop Now"],
                "ab_variations": [],
            }

    async def _generate_email_images(
        self,
        business_info: dict[str, Any],
        campaign_goal: str,
    ) -> list[dict[str, str]]:
        """Generate images for email campaign using DALL-E."""
        try:
            prompt = f"Professional email header image for {business_info.get('industry', 'business')} company, {campaign_goal}, modern and clean design"

            response = await self.openai_client.images.generate(
                model="dall-e-3",
                prompt=prompt,
                size="1024x1024",
                quality="standard",
                n=1,
            )

            return [{
                "url": response.data[0].url,
                "alt_text": f"{business_info.get('name', 'Company')} Email Header",
                "type": "header",
            }]

        except Exception as e:
            logger.error(f"Error generating email images: {e}")
            return []

    # CRM Methods from gohighlevel_service.py

    async def sync_contact_to_ghl(
        self,
        contact_data: dict[str, Any],
        custom_fields: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Sync contact with GoHighLevel."""
        try:
            async with httpx.AsyncClient() as client:
                # Prepare contact payload
                payload = {
                    "firstName": contact_data.get("first_name"),
                    "lastName": contact_data.get("last_name"),
                    "phone": contact_data.get("phone"),
                    "email": contact_data.get("email"),
                    "locationId": self.location_id,
                    "tags": contact_data.get("tags", []),
                    "source": contact_data.get("source", "HODOS Marketing"),
                    "customFields": custom_fields or {},
                }

                # Check if contact exists
                existing_contact = await self._find_contact_by_phone(
                    contact_data.get("phone"),
                )

                if existing_contact:
                    # Update existing contact
                    response = await client.put(
                        f"{self.base_url}/contacts/{existing_contact['id']}",
                        headers=self.headers,
                        json=payload,
                    )
                else:
                    # Create new contact
                    response = await client.post(
                        f"{self.base_url}/contacts/",
                        headers=self.headers,
                        json=payload,
                    )

                response.raise_for_status()
                contact = response.json()

                increment_counter("ghl_contacts_synced")
                logger.info(f"Synced contact to GHL: {contact.get('id')}")

                return contact

        except Exception as e:
            logger.error(f"Failed to sync contact to GHL: {e}")
            capture_exception(e)
            raise

    async def create_opportunity(
        self,
        contact_id: str,
        pipeline_id: str,
        stage_id: str,
        name: str,
        value: float | None = None,
        custom_fields: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Create opportunity in GoHighLevel pipeline."""
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "contactId": contact_id,
                    "pipelineId": pipeline_id,
                    "pipelineStageId": stage_id,
                    "name": name,
                    "status": "open",
                    "customFields": custom_fields or {},
                }

                if value:
                    payload["monetaryValue"] = value

                response = await client.post(
                    f"{self.base_url}/opportunities/",
                    headers=self.headers,
                    json=payload,
                )

                response.raise_for_status()
                opportunity = response.json()

                increment_counter("ghl_opportunities_created")
                logger.info(f"Created GHL opportunity: {opportunity['id']}")

                return opportunity

        except Exception as e:
            logger.error(f"Failed to create GHL opportunity: {e}")
            capture_exception(e)
            raise

    async def schedule_appointment(
        self,
        contact_id: str,
        calendar_id: str,
        start_time: datetime,
        duration_minutes: int = 30,
        title: str | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        """Schedule appointment in GoHighLevel calendar."""
        try:
            async with httpx.AsyncClient() as client:
                end_time = start_time + timedelta(minutes=duration_minutes)

                payload = {
                    "calendarId": calendar_id,
                    "contactId": contact_id,
                    "startTime": start_time.isoformat(),
                    "endTime": end_time.isoformat(),
                    "title": title or "Appointment",
                    "appointmentStatus": "confirmed",
                }

                if notes:
                    payload["notes"] = notes

                response = await client.post(
                    f"{self.base_url}/appointments/",
                    headers=self.headers,
                    json=payload,
                )

                response.raise_for_status()
                appointment = response.json()

                increment_counter("ghl_appointments_scheduled")
                logger.info(f"Scheduled GHL appointment: {appointment['id']}")

                return appointment

        except Exception as e:
            logger.error(f"Failed to schedule GHL appointment: {e}")
            capture_exception(e)
            raise

    async def trigger_workflow_for_contact(
        self,
        workflow_id: str,
        contact_id: str,
        custom_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Trigger a GoHighLevel workflow for a contact."""
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "workflowId": workflow_id,
                    "contactId": contact_id,
                    "customData": custom_data or {},
                }

                response = await client.post(
                    f"{self.base_url}/workflows/{workflow_id}/subscribers",
                    headers=self.headers,
                    json=payload,
                )

                response.raise_for_status()
                result = response.json()

                increment_counter("ghl_workflows_triggered")
                logger.info(f"Triggered GHL workflow: {workflow_id}")

                return result

        except Exception as e:
            logger.error(f"Failed to trigger GHL workflow: {e}")
            capture_exception(e)
            raise

    async def get_contact_activities(
        self,
        contact_id: str,
        activity_types: list[str] | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Get contact activities from GoHighLevel."""
        try:
            async with httpx.AsyncClient() as client:
                params = {
                    "contactId": contact_id,
                    "limit": limit,
                }

                if activity_types:
                    params["types"] = ",".join(activity_types)

                response = await client.get(
                    f"{self.base_url}/contacts/{contact_id}/activities",
                    headers=self.headers,
                    params=params,
                )

                response.raise_for_status()
                activities = response.json().get("activities", [])

                return activities

        except Exception as e:
            logger.error(f"Failed to get GHL contact activities: {e}")
            capture_exception(e)
            raise

    async def update_opportunity_stage(
        self,
        opportunity_id: str,
        new_stage_id: str,
        notes: str | None = None,
    ) -> dict[str, Any]:
        """Update opportunity stage in GoHighLevel."""
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "pipelineStageId": new_stage_id,
                }

                if notes:
                    payload["notes"] = notes

                response = await client.put(
                    f"{self.base_url}/opportunities/{opportunity_id}",
                    headers=self.headers,
                    json=payload,
                )

                response.raise_for_status()
                opportunity = response.json()

                increment_counter("ghl_opportunities_updated")
                logger.info(f"Updated GHL opportunity stage: {opportunity_id}")

                return opportunity

        except Exception as e:
            logger.error(f"Failed to update GHL opportunity: {e}")
            capture_exception(e)
            raise

    async def get_pipelines(self) -> list[dict[str, Any]]:
        """Get all pipelines from GoHighLevel."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/pipelines",
                    headers=self.headers,
                    params={"locationId": self.location_id},
                )

                response.raise_for_status()
                pipelines = response.json().get("pipelines", [])

                return pipelines

        except Exception as e:
            logger.error(f"Failed to get GHL pipelines: {e}")
            capture_exception(e)
            raise

    async def get_calendars(self) -> list[dict[str, Any]]:
        """Get all calendars from GoHighLevel."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/calendars",
                    headers=self.headers,
                    params={"locationId": self.location_id},
                )

                response.raise_for_status()
                calendars = response.json().get("calendars", [])

                return calendars

        except Exception as e:
            logger.error(f"Failed to get GHL calendars: {e}")
            capture_exception(e)
            raise

    async def create_task(
        self,
        contact_id: str,
        title: str,
        description: str | None = None,
        due_date: datetime | None = None,
        assigned_to: str | None = None,
    ) -> dict[str, Any]:
        """Create task in GoHighLevel."""
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "contactId": contact_id,
                    "title": title,
                    "status": "pending",
                }

                if description:
                    payload["description"] = description

                if due_date:
                    payload["dueDate"] = due_date.isoformat()

                if assigned_to:
                    payload["assignedTo"] = assigned_to

                response = await client.post(
                    f"{self.base_url}/contacts/{contact_id}/tasks/",
                    headers=self.headers,
                    json=payload,
                )

                response.raise_for_status()
                task = response.json()

                increment_counter("ghl_tasks_created")
                logger.info(f"Created GHL task: {task['id']}")

                return task

        except Exception as e:
            logger.error(f"Failed to create GHL task: {e}")
            capture_exception(e)
            raise

    async def add_note(
        self,
        contact_id: str,
        note: str,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        """Add note to contact in GoHighLevel."""
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "contactId": contact_id,
                    "body": note,
                }

                if user_id:
                    payload["userId"] = user_id

                response = await client.post(
                    f"{self.base_url}/contacts/{contact_id}/notes",
                    headers=self.headers,
                    json=payload,
                )

                response.raise_for_status()
                note_response = response.json()

                increment_counter("ghl_notes_added")
                logger.info(f"Added note to GHL contact: {contact_id}")

                return note_response

        except Exception as e:
            logger.error(f"Failed to add GHL note: {e}")
            capture_exception(e)
            raise

    async def get_custom_fields(self) -> list[dict[str, Any]]:
        """Get custom fields configuration from GoHighLevel."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/locations/{self.location_id}/customFields",
                    headers=self.headers,
                )

                response.raise_for_status()
                custom_fields = response.json().get("customFields", [])

                return custom_fields

        except Exception as e:
            logger.error(f"Failed to get GHL custom fields: {e}")
            capture_exception(e)
            raise

    # Helper method needed by sync_contact_to_ghl
    async def _find_contact_by_phone(self, phone: str) -> Dict[str, Any] | None:
        """Find contact by phone number."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/contacts",
                    headers=self.headers,
                    params={
                        "locationId": self.location_id,
                        "phone": phone,
                    },
                )

                response.raise_for_status()
                contacts = response.json().get("contacts", [])

                return contacts[0] if contacts else None

        except Exception as e:
            logger.error(f"Failed to find GHL contact: {e}")
            return None

    # =============================================================================
    # HELPER METHODS
    # =============================================================================

    async def _find_or_create_contact_by_phone(
        self, 
        workspace_id: str, 
        phone_number: str
    ) -> str:
        """Find existing contact by phone or create new one."""
        try:
            # First try to find existing contact
            existing = await self._find_contact_by_phone(phone_number)
            if existing:
                return existing["id"]
            
            # Create new contact
            contact_data = await self.create_contact(
                workspace_id=workspace_id,
                phone=phone_number,
                source="HODOS Marketing Auto-Created"
            )
            
            return contact_data["id"]
            
        except Exception as e:
            logger.error(f"Failed to find or create contact by phone: {e}")
            raise

    async def _store_contact_locally(
        self, 
        workspace_id: str, 
        contact_data: Dict[str, Any]
    ) -> GHLContact:
        """Store contact data in local database."""
        try:
            # Check if contact already exists
            existing = await self.db.execute(
                select(GHLContact).where(GHLContact.ghl_id == contact_data["id"])
            )
            contact = existing.scalar_one_or_none()
            
            if not contact:
                contact = GHLContact(
                    workspace_id=workspace_id,
                    ghl_id=contact_data["id"],
                    ghl_location_id=self.location_id
                )
                self.db.add(contact)
            
            # Update contact data
            contact.email = contact_data.get("email")
            contact.phone = contact_data.get("phone")
            contact.first_name = contact_data.get("firstName")
            contact.last_name = contact_data.get("lastName")
            contact.company = contact_data.get("companyName")
            contact.tags = contact_data.get("tags", [])
            contact.custom_fields = contact_data.get("customFields", {})
            contact.ghl_data = contact_data
            contact.last_synced = datetime.now(UTC)
            
            await self.db.commit()
            await self.db.refresh(contact)
            
            return contact
            
        except Exception as e:
            logger.error(f"Failed to store contact locally: {e}")
            raise

    async def _store_message_locally(
        self,
        workspace_id: str,
        message_data: Dict[str, Any],
        phone_number: str = None,
        message_text: str = None,
        direction: str = "outbound",
        status: MessageStatus = MessageStatus.SENT
    ) -> GHLMessage:
        """Store message data in local database."""
        try:
            message = GHLMessage(
                workspace_id=workspace_id,
                ghl_message_id=message_data.get("id"),
                ghl_contact_id=message_data.get("contactId"),
                ghl_conversation_id=message_data.get("conversationId"),
                phone_number=phone_number,
                message=message_text or message_data.get("body", message_data.get("message")),
                direction=direction,
                status=status,
                sent_at=datetime.now(UTC) if direction == "outbound" else None,
                received_at=datetime.now(UTC) if direction == "inbound" else None
            )
            
            self.db.add(message)
            await self.db.commit()
            await self.db.refresh(message)
            
            return message
            
        except Exception as e:
            logger.error(f"Failed to store message locally: {e}")
            raise

    async def _store_workflow_locally(
        self,
        workspace_id: str,
        workflow_data: Dict[str, Any]
    ) -> GHLWorkflow:
        """Store workflow data in local database."""
        try:
            # Check if workflow already exists
            existing = await self.db.execute(
                select(GHLWorkflow).where(GHLWorkflow.ghl_id == workflow_data["id"])
            )
            workflow = existing.scalar_one_or_none()
            
            if not workflow:
                workflow = GHLWorkflow(
                    workspace_id=workspace_id,
                    ghl_id=workflow_data["id"],
                    name=workflow_data["name"],
                    trigger_type=workflow_data.get("trigger", {}).get("type", "manual"),
                    ghl_data=workflow_data
                )
                self.db.add(workflow)
            else:
                # Update existing workflow
                workflow.name = workflow_data["name"]
                workflow.trigger_type = workflow_data.get("trigger", {}).get("type", "manual")
                workflow.ghl_data = workflow_data
            
            workflow.status = workflow_data.get("status", "active")
            
            await self.db.commit()
            await self.db.refresh(workflow)
            
            return workflow
            
        except Exception as e:
            logger.error(f"Failed to store workflow locally: {e}")
            raise

    async def _get_email_template(self, template_id: str) -> Optional[Dict[str, Any]]:
        """Get email template from GHL."""
        try:
            response = await self._make_request(
                method="GET",
                endpoint=f"templates/{template_id}",
                use_v2_api=True
            )
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                return None
            else:
                logger.error(f"Failed to get template: {response.status_code} - {response.text}")
                raise Exception(f"Failed to get template: {response.status_code}")
            
        except Exception as e:
            logger.error(f"Failed to get email template: {e}")
            return None

    async def _get_campaign_contacts(
        self,
        workspace_id: str,
        filters: Dict[str, Any],
        tags: List[str] = None
    ) -> List[GHLContact]:
        """Get contacts for campaign based on filters and tags."""
        try:
            query = select(GHLContact).where(GHLContact.workspace_id == workspace_id)
            
            # Apply tag filters
            if tags:
                for tag in tags:
                    query = query.where(GHLContact.tags.op('?')(tag))
            
            # Apply other filters
            if filters.get("email_not_null"):
                query = query.where(GHLContact.email.isnot(None))
            
            if filters.get("phone_not_null"):
                query = query.where(GHLContact.phone.isnot(None))
            
            if filters.get("active_only", True):
                query = query.where(GHLContact.is_active == True)
                query = query.where(GHLContact.do_not_contact == False)
            
            result = await self.db.execute(query)
            return result.scalars().all()
            
        except Exception as e:
            logger.error(f"Failed to get campaign contacts: {e}")
            raise

    def _validate_phone_number(self, phone: str) -> str:
        """Validate and format phone number."""
        if not phone:
            raise ValueError("Phone number is required")
        
        # Remove all non-digit characters
        cleaned = ''.join(c for c in phone if c.isdigit())
        
        # Add country code if missing (assume US)
        if len(cleaned) == 10:
            cleaned = "1" + cleaned
        elif len(cleaned) == 11 and cleaned.startswith("1"):
            pass  # Already has country code
        else:
            raise ValueError("Invalid phone number format")
        
        return f"+{cleaned}"

    def _validate_email(self, email: str) -> str:
        """Validate email format."""
        if not email:
            raise ValueError("Email is required")
        
        import re
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        if not re.match(email_pattern, email):
            raise ValueError("Invalid email format")
        
        return email.lower()

    async def get_service_health(self) -> Dict[str, Any]:
        """Check GHL service health and connectivity."""
        health = {
            "status": "healthy",
            "ghl_api_configured": bool(settings.GHL_API_KEY and self.location_id),
            "oauth_configured": bool(self.oauth_client_id and self.oauth_client_secret),
            "webhook_secret_configured": bool(settings.GHL_WEBHOOK_SECRET),
            "last_check": datetime.now(UTC).isoformat(),
            "errors": []
        }
        
        try:
            # Test API connectivity
            response = await self._make_request(
                method="GET",
                endpoint=f"locations/{self.location_id}",
                use_v2_api=True
            )
            
            if response.status_code == 200:
                health["api_connectivity"] = "ok"
                location_data = response.json()
                health["location_name"] = location_data.get("name", "Unknown")
            else:
                health["status"] = "degraded"
                health["api_connectivity"] = "failed"
                health["errors"].append(f"API test failed: {response.status_code}")
                
        except Exception as e:
            health["status"] = "unhealthy"
            health["api_connectivity"] = "failed"
            health["errors"].append(f"API test error: {str(e)}")
        
        return health
