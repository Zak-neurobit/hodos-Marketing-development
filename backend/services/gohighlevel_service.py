"""GoHighLevel Integration Service for HODOS Marketing Platform

This module provides integration with GoHighLevel CRM:
- Contact management and syncing
- SMS campaign automation
- Pipeline and opportunity tracking
- Calendar and appointment scheduling
- Workflow automation
- Lead tracking and nurturing
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import asyncio
import httpx
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func

from ..core.config import settings
from ..core.monitoring import capture_exception, increment_counter
from ..core.cache import cache_manager


class GoHighLevelService:
    """Main GoHighLevel integration service"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.base_url = "https://services.leadconnectorhq.com"
        self.api_key = settings.GHL_API_KEY
        self.location_id = settings.GHL_LOCATION_ID
        
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Version": "2021-07-28"
        }
        
    async def sync_contact(
        self,
        contact_data: Dict[str, Any],
        custom_fields: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Sync contact with GoHighLevel"""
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
                    "customFields": custom_fields or {}
                }
                
                # Check if contact exists
                existing_contact = await self._find_contact_by_phone(
                    contact_data.get("phone")
                )
                
                if existing_contact:
                    # Update existing contact
                    response = await client.put(
                        f"{self.base_url}/contacts/{existing_contact['id']}",
                        headers=self.headers,
                        json=payload
                    )
                else:
                    # Create new contact
                    response = await client.post(
                        f"{self.base_url}/contacts/",
                        headers=self.headers,
                        json=payload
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
            
    async def send_sms(
        self,
        contact_id: str,
        message: str,
        template_id: Optional[str] = None,
        schedule_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Send SMS through GoHighLevel"""
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "type": "SMS",
                    "contactId": contact_id,
                    "message": message
                }
                
                if template_id:
                    payload["templateId"] = template_id
                    
                if schedule_time:
                    payload["scheduledAt"] = schedule_time.isoformat()
                    
                response = await client.post(
                    f"{self.base_url}/conversations/messages",
                    headers=self.headers,
                    json=payload
                )
                
                response.raise_for_status()
                result = response.json()
                
                increment_counter("ghl_sms_sent")
                logger.info(f"Sent SMS via GHL: {result.get('messageId')}")
                
                return result
                
        except Exception as e:
            logger.error(f"Failed to send SMS via GHL: {e}")
            capture_exception(e)
            raise
            
    async def create_campaign(
        self,
        name: str,
        contacts: List[str],
        message_template: str,
        workflow_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create SMS campaign in GoHighLevel"""
        try:
            async with httpx.AsyncClient() as client:
                # Create campaign
                campaign_payload = {
                    "name": name,
                    "locationId": self.location_id,
                    "type": "sms",
                    "status": "active"
                }
                
                response = await client.post(
                    f"{self.base_url}/campaigns/",
                    headers=self.headers,
                    json=campaign_payload
                )
                
                response.raise_for_status()
                campaign = response.json()
                
                # Add contacts to campaign
                if contacts:
                    await self._add_contacts_to_campaign(
                        campaign["id"],
                        contacts
                    )
                    
                # Trigger workflow if specified
                if workflow_id:
                    await self._trigger_workflow(
                        workflow_id,
                        {"campaignId": campaign["id"]}
                    )
                    
                increment_counter("ghl_campaigns_created")
                logger.info(f"Created GHL campaign: {campaign['id']}")
                
                return campaign
                
        except Exception as e:
            logger.error(f"Failed to create GHL campaign: {e}")
            capture_exception(e)
            raise
            
    async def create_opportunity(
        self,
        contact_id: str,
        pipeline_id: str,
        stage_id: str,
        name: str,
        value: Optional[float] = None,
        custom_fields: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create opportunity in GoHighLevel pipeline"""
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "contactId": contact_id,
                    "pipelineId": pipeline_id,
                    "pipelineStageId": stage_id,
                    "name": name,
                    "status": "open",
                    "customFields": custom_fields or {}
                }
                
                if value:
                    payload["monetaryValue"] = value
                    
                response = await client.post(
                    f"{self.base_url}/opportunities/",
                    headers=self.headers,
                    json=payload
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
        title: Optional[str] = None,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """Schedule appointment in GoHighLevel calendar"""
        try:
            async with httpx.AsyncClient() as client:
                end_time = start_time + timedelta(minutes=duration_minutes)
                
                payload = {
                    "calendarId": calendar_id,
                    "contactId": contact_id,
                    "startTime": start_time.isoformat(),
                    "endTime": end_time.isoformat(),
                    "title": title or "Appointment",
                    "appointmentStatus": "confirmed"
                }
                
                if notes:
                    payload["notes"] = notes
                    
                response = await client.post(
                    f"{self.base_url}/appointments/",
                    headers=self.headers,
                    json=payload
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
            
    async def trigger_workflow(
        self,
        workflow_id: str,
        contact_id: str,
        custom_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Trigger a GoHighLevel workflow for a contact"""
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "workflowId": workflow_id,
                    "contactId": contact_id,
                    "customData": custom_data or {}
                }
                
                response = await client.post(
                    f"{self.base_url}/workflows/{workflow_id}/subscribers",
                    headers=self.headers,
                    json=payload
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
        activity_types: Optional[List[str]] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get contact activities from GoHighLevel"""
        try:
            async with httpx.AsyncClient() as client:
                params = {
                    "contactId": contact_id,
                    "limit": limit
                }
                
                if activity_types:
                    params["types"] = ",".join(activity_types)
                    
                response = await client.get(
                    f"{self.base_url}/contacts/{contact_id}/activities",
                    headers=self.headers,
                    params=params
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
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update opportunity stage in GoHighLevel"""
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "pipelineStageId": new_stage_id
                }
                
                if notes:
                    payload["notes"] = notes
                    
                response = await client.put(
                    f"{self.base_url}/opportunities/{opportunity_id}",
                    headers=self.headers,
                    json=payload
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
            
    async def get_pipelines(self) -> List[Dict[str, Any]]:
        """Get all pipelines from GoHighLevel"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/pipelines",
                    headers=self.headers,
                    params={"locationId": self.location_id}
                )
                
                response.raise_for_status()
                pipelines = response.json().get("pipelines", [])
                
                return pipelines
                
        except Exception as e:
            logger.error(f"Failed to get GHL pipelines: {e}")
            capture_exception(e)
            raise
            
    async def get_calendars(self) -> List[Dict[str, Any]]:
        """Get all calendars from GoHighLevel"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/calendars",
                    headers=self.headers,
                    params={"locationId": self.location_id}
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
        description: Optional[str] = None,
        due_date: Optional[datetime] = None,
        assigned_to: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create task in GoHighLevel"""
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "contactId": contact_id,
                    "title": title,
                    "status": "pending"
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
                    json=payload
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
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Add note to contact in GoHighLevel"""
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "contactId": contact_id,
                    "body": note
                }
                
                if user_id:
                    payload["userId"] = user_id
                    
                response = await client.post(
                    f"{self.base_url}/contacts/{contact_id}/notes",
                    headers=self.headers,
                    json=payload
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
            
    async def get_custom_fields(self) -> List[Dict[str, Any]]:
        """Get custom fields configuration from GoHighLevel"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/locations/{self.location_id}/customFields",
                    headers=self.headers
                )
                
                response.raise_for_status()
                custom_fields = response.json().get("customFields", [])
                
                return custom_fields
                
        except Exception as e:
            logger.error(f"Failed to get GHL custom fields: {e}")
            capture_exception(e)
            raise
            
    # Helper methods
    
    async def _find_contact_by_phone(self, phone: str) -> Optional[Dict[str, Any]]:
        """Find contact by phone number"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/contacts",
                    headers=self.headers,
                    params={
                        "locationId": self.location_id,
                        "phone": phone
                    }
                )
                
                response.raise_for_status()
                contacts = response.json().get("contacts", [])
                
                return contacts[0] if contacts else None
                
        except Exception as e:
            logger.error(f"Failed to find GHL contact: {e}")
            return None
            
    async def _add_contacts_to_campaign(
        self,
        campaign_id: str,
        contact_ids: List[str]
    ):
        """Add contacts to campaign"""
        try:
            async with httpx.AsyncClient() as client:
                for batch in self._batch_list(contact_ids, 100):
                    payload = {
                        "contactIds": batch
                    }
                    
                    response = await client.post(
                        f"{self.base_url}/campaigns/{campaign_id}/contacts",
                        headers=self.headers,
                        json=payload
                    )
                    
                    response.raise_for_status()
                    await asyncio.sleep(0.5)  # Rate limiting
                    
        except Exception as e:
            logger.error(f"Failed to add contacts to campaign: {e}")
            raise
            
    async def _trigger_workflow(
        self,
        workflow_id: str,
        data: Dict[str, Any]
    ):
        """Internal method to trigger workflow"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/workflows/{workflow_id}/trigger",
                    headers=self.headers,
                    json=data
                )
                
                response.raise_for_status()
                
        except Exception as e:
            logger.error(f"Failed to trigger workflow: {e}")
            raise
            
    def _batch_list(self, items: List[Any], batch_size: int) -> List[List[Any]]:
        """Split list into batches"""
        for i in range(0, len(items), batch_size):
            yield items[i:i + batch_size]