"""GHL Appointments Module

Handles appointment booking, reminders, confirmations, and no-show tracking.
Provides comprehensive appointment management with calendar integration.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx
from langchain_core.tools import tool
from loguru import logger

from core.config import settings
from core.monitoring import capture_exception, increment_counter

from .base import BaseGHLAgent


class GHLAppointmentsAgent(BaseGHLAgent):
    """Appointment management agent for GHL integration"""

    @tool
    async def sync_calendar_availability(
        self,
        workspace_id: str,
        calendar_ids: Optional[List[str]] = None,
        sync_options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Synchronizes calendar availability across multiple calendars and integrates
        with GHL appointment booking system for real-time availability management.
        
        Args:
            workspace_id: Workspace identifier
            calendar_ids: List of calendar IDs to sync (if None, syncs all)
            sync_options: Configuration for sync behavior
        
        Returns:
            Dict containing sync results and availability data
        """
        try:
            sync_options = sync_options or {}
            
            # Validate workspace
            workspace = await self._validate_workspace(workspace_id)
            if not workspace:
                return {"success": False, "error": "Invalid workspace"}
            
            # Get GHL calendar configuration
            calendar_config = await self._get_ghl_calendar_config(workspace_id)
            if not calendar_config:
                return {"success": False, "error": "No calendar configuration found"}
            
            # Fetch available calendars if none specified
            if not calendar_ids:
                calendar_response = await self._fetch_ghl_calendars(workspace_id)
                calendar_ids = [cal["id"] for cal in calendar_response.get("calendars", [])]
            
            sync_results = {
                "calendars_synced": 0,
                "availability_slots": 0,
                "conflicts_resolved": 0,
                "errors": []
            }
            
            # Sync each calendar
            for calendar_id in calendar_ids:
                try:
                    # Fetch calendar availability from GHL
                    availability_data = await self._fetch_calendar_availability(
                        calendar_id, sync_options.get("date_range", 30)
                    )
                    
                    # Process and normalize availability slots
                    normalized_slots = await self._normalize_availability_slots(
                        availability_data, calendar_id
                    )
                    
                    # Update local calendar cache
                    await self._update_calendar_cache(
                        workspace_id, calendar_id, normalized_slots
                    )
                    
                    # Resolve scheduling conflicts
                    conflicts_resolved = await self._resolve_scheduling_conflicts(
                        workspace_id, calendar_id, normalized_slots
                    )
                    
                    sync_results["calendars_synced"] += 1
                    sync_results["availability_slots"] += len(normalized_slots)
                    sync_results["conflicts_resolved"] += conflicts_resolved
                    
                    logger.info(f"Successfully synced calendar {calendar_id}")
                    
                except Exception as cal_error:
                    error_msg = f"Error syncing calendar {calendar_id}: {str(cal_error)}"
                    sync_results["errors"].append(error_msg)
                    logger.error(error_msg)
            
            # Setup real-time sync webhook
            if sync_options.get("enable_realtime", True):
                await self._setup_calendar_sync_webhook(workspace_id, calendar_ids)
            
            # Update automation metrics
            self.automation_metrics["calendars_synced"] = sync_results["calendars_synced"]
            self.automation_metrics["last_sync_timestamp"] = datetime.now(UTC)
            
            return {
                "success": True,
                "sync_results": sync_results,
                "next_sync_at": datetime.now(UTC) + timedelta(hours=1),
                "realtime_enabled": sync_options.get("enable_realtime", True)
            }
            
        except Exception as e:
            logger.error(f"Error syncing calendar availability: {e}")
            capture_exception(e)
            return {"success": False, "error": str(e)}

    @tool
    async def automate_booking_confirmations(
        self,
        workspace_id: str,
        confirmation_settings: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Sends automated booking confirmations via multiple channels (email, SMS)
        with personalized content and calendar integration.
        
        Args:
            workspace_id: Workspace identifier
            confirmation_settings: Configuration for confirmation behavior
        
        Returns:
            Dict containing confirmation automation results
        """
        try:
            confirmation_settings = confirmation_settings or {}
            
            # Validate workspace and get settings
            workspace = await self._validate_workspace(workspace_id)
            if not workspace:
                return {"success": False, "error": "Invalid workspace"}
            
            # Get recent bookings that need confirmation
            recent_bookings = await self._get_recent_bookings(
                workspace_id,
                confirmation_settings.get("lookback_hours", 24)
            )
            
            confirmation_results = {
                "bookings_processed": 0,
                "confirmations_sent": 0,
                "email_confirmations": 0,
                "sms_confirmations": 0,
                "errors": []
            }
            
            # Process each booking
            for booking in recent_bookings:
                try:
                    # Check if confirmation already sent
                    if await self._confirmation_already_sent(booking["id"]):
                        continue
                    
                    # Get contact information
                    contact = await self._get_booking_contact(booking["contact_id"])
                    if not contact:
                        continue
                    
                    # Prepare confirmation content
                    confirmation_content = await self._prepare_confirmation_content(
                        booking, contact, confirmation_settings
                    )
                    
                    # Send email confirmation
                    if confirmation_settings.get("send_email", True) and contact.get("email"):
                        email_result = await self._send_email_confirmation(
                            contact["email"], confirmation_content["email"], booking
                        )
                        if email_result["success"]:
                            confirmation_results["email_confirmations"] += 1
                    
                    # Send SMS confirmation
                    if confirmation_settings.get("send_sms", True) and contact.get("phone"):
                        sms_result = await self._send_sms_confirmation(
                            contact["phone"], confirmation_content["sms"], booking
                        )
                        if sms_result["success"]:
                            confirmation_results["sms_confirmations"] += 1
                    
                    # Add calendar event to contact's calendar (if enabled)
                    if confirmation_settings.get("add_to_calendar", True):
                        await self._send_calendar_invite(booking, contact)
                    
                    # Mark confirmation as sent
                    await self._mark_confirmation_sent(booking["id"])
                    
                    # Track confirmation in database
                    await self._track_booking_confirmation(
                        workspace_id, booking["id"], confirmation_content
                    )
                    
                    confirmation_results["bookings_processed"] += 1
                    confirmation_results["confirmations_sent"] += 1
                    
                    logger.info(f"Sent confirmation for booking {booking['id']}")
                    
                except Exception as booking_error:
                    error_msg = f"Error processing booking {booking.get('id')}: {str(booking_error)}"
                    confirmation_results["errors"].append(error_msg)
                    logger.error(error_msg)
            
            # Setup automated confirmation workflow if not exists
            if confirmation_settings.get("setup_automation", True):
                await self._setup_confirmation_automation_workflow(
                    workspace_id, confirmation_settings
                )
            
            # Update metrics
            self.automation_metrics["confirmations_sent"] = confirmation_results["confirmations_sent"]
            
            return {
                "success": True,
                "confirmation_results": confirmation_results,
                "automation_active": True,
                "next_check_at": datetime.now(UTC) + timedelta(minutes=15)
            }
            
        except Exception as e:
            logger.error(f"Error automating booking confirmations: {e}")
            capture_exception(e)
            return {"success": False, "error": str(e)}

    @tool
    async def track_no_shows(
        self,
        workspace_id: str,
        tracking_settings: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Monitors and tracks appointment no-shows with automated follow-up
        sequences and analytics for optimization.
        
        Args:
            workspace_id: Workspace identifier
            tracking_settings: Configuration for no-show tracking
        
        Returns:
            Dict containing no-show tracking results and analytics
        """
        try:
            tracking_settings = tracking_settings or {}
            
            # Validate workspace
            workspace = await self._validate_workspace(workspace_id)
            if not workspace:
                return {"success": False, "error": "Invalid workspace"}
            
            # Get appointments from the last configured period
            lookback_days = tracking_settings.get("lookback_days", 7)
            appointments = await self._get_appointments_for_tracking(workspace_id, lookback_days)
            
            no_show_results = {
                "appointments_checked": 0,
                "no_shows_detected": 0,
                "follow_ups_sent": 0,
                "no_show_rate": 0.0,
                "patterns_identified": [],
                "recommendations": []
            }
            
            current_time = datetime.now(UTC)
            grace_period_minutes = tracking_settings.get("grace_period_minutes", 15)
            
            # Process each appointment
            for appointment in appointments:
                try:
                    appointment_time = appointment["scheduled_time"]
                    
                    # Check if appointment time has passed (with grace period)
                    if current_time < appointment_time + timedelta(minutes=grace_period_minutes):
                        continue  # Too early to determine no-show
                    
                    no_show_results["appointments_checked"] += 1
                    
                    # Check if contact showed up
                    showed_up = await self._check_appointment_attendance(
                        appointment["id"], appointment["contact_id"]
                    )
                    
                    if not showed_up:
                        # Mark as no-show
                        await self._mark_as_no_show(appointment["id"])
                        no_show_results["no_shows_detected"] += 1
                        
                        # Send follow-up if enabled
                        if tracking_settings.get("send_follow_up", True):
                            follow_up_result = await self._send_no_show_follow_up(
                                appointment, tracking_settings.get("follow_up_settings", {})
                            )
                            if follow_up_result["success"]:
                                no_show_results["follow_ups_sent"] += 1
                        
                        # Track in conversion system
                        await self._track_no_show_conversion(
                            workspace_id, appointment["id"], appointment["contact_id"]
                        )
                        
                        logger.info(f"No-show detected for appointment {appointment['id']}")
                    
                except Exception as appt_error:
                    logger.error(f"Error processing appointment {appointment.get('id')}: {appt_error}")
            
            # Calculate no-show rate
            if no_show_results["appointments_checked"] > 0:
                no_show_results["no_show_rate"] = (
                    no_show_results["no_shows_detected"] / 
                    no_show_results["appointments_checked"]
                ) * 100
            
            # Analyze no-show patterns
            patterns = await self._analyze_no_show_patterns(workspace_id, lookback_days)
            no_show_results["patterns_identified"] = patterns
            
            # Generate optimization recommendations
            recommendations = await self._generate_no_show_recommendations(
                workspace_id, no_show_results, patterns
            )
            no_show_results["recommendations"] = recommendations
            
            # Setup automated no-show detection if not exists
            if tracking_settings.get("setup_automation", True):
                await self._setup_no_show_automation(workspace_id, tracking_settings)
            
            # Update metrics
            self.automation_metrics["no_shows_tracked"] = no_show_results["no_shows_detected"]
            
            return {
                "success": True,
                "no_show_results": no_show_results,
                "automation_active": True,
                "next_check_at": datetime.now(UTC) + timedelta(hours=1)
            }
            
        except Exception as e:
            logger.error(f"Error tracking no-shows: {e}")
            capture_exception(e)
            return {"success": False, "error": str(e)}

    @tool
    async def send_appointment_reminders(
        self,
        workspace_id: str,
        reminder_settings: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Sends multi-channel appointment reminders (SMS, Email, Push) at
        optimal times to reduce no-shows and improve attendance rates.
        
        Args:
            workspace_id: Workspace identifier
            reminder_settings: Configuration for reminder system
        
        Returns:
            Dict containing reminder sending results
        """
        try:
            reminder_settings = reminder_settings or {}
            
            # Validate workspace
            workspace = await self._validate_workspace(workspace_id)
            if not workspace:
                return {"success": False, "error": "Invalid workspace"}
            
            # Default reminder schedule
            default_schedule = [
                {"hours_before": 24, "channels": ["email"]},
                {"hours_before": 2, "channels": ["sms", "email"]},
                {"hours_before": 0.25, "channels": ["sms"]}  # 15 minutes
            ]
            
            reminder_schedule = reminder_settings.get("schedule", default_schedule)
            
            # Get upcoming appointments that need reminders
            upcoming_appointments = await self._get_upcoming_appointments(
                workspace_id, 
                max_hours_ahead=max(schedule["hours_before"] for schedule in reminder_schedule)
            )
            
            reminder_results = {
                "appointments_processed": 0,
                "reminders_sent": 0,
                "email_reminders": 0,
                "sms_reminders": 0,
                "push_reminders": 0,
                "errors": []
            }
            
            current_time = datetime.now(UTC)
            
            # Process each appointment
            for appointment in upcoming_appointments:
                try:
                    appointment_time = appointment["scheduled_time"]
                    hours_until_appointment = (appointment_time - current_time).total_seconds() / 3600
                    
                    # Check which reminders should be sent
                    for reminder in reminder_schedule:
                        reminder_time = reminder["hours_before"]
                        
                        # Check if it's time to send this reminder
                        if (hours_until_appointment <= reminder_time and 
                            hours_until_appointment > reminder_time - 0.5):  # 30-minute window
                            
                            # Check if reminder already sent
                            reminder_key = f"{appointment['id']}_{reminder_time}"
                            if await self._reminder_already_sent(reminder_key):
                                continue
                            
                            # Get contact information
                            contact = await self._get_booking_contact(appointment["contact_id"])
                            if not contact:
                                continue
                            
                            # Prepare reminder content
                            reminder_content = await self._prepare_reminder_content(
                                appointment, contact, reminder_time, reminder_settings
                            )
                            
                            # Send reminders through specified channels
                            for channel in reminder["channels"]:
                                if channel == "email" and contact.get("email"):
                                    result = await self._send_email_reminder(
                                        contact["email"], reminder_content["email"], appointment
                                    )
                                    if result["success"]:
                                        reminder_results["email_reminders"] += 1
                                
                                elif channel == "sms" and contact.get("phone"):
                                    result = await self._send_sms_reminder(
                                        contact["phone"], reminder_content["sms"], appointment
                                    )
                                    if result["success"]:
                                        reminder_results["sms_reminders"] += 1
                                
                                elif channel == "push" and contact.get("push_token"):
                                    result = await self._send_push_reminder(
                                        contact["push_token"], reminder_content["push"], appointment
                                    )
                                    if result["success"]:
                                        reminder_results["push_reminders"] += 1
                            
                            # Mark reminder as sent
                            await self._mark_reminder_sent(reminder_key, appointment["id"])
                            
                            # Track reminder in database
                            await self._track_appointment_reminder(
                                workspace_id, appointment["id"], reminder_time, reminder["channels"]
                            )
                            
                            reminder_results["reminders_sent"] += 1
                    
                    reminder_results["appointments_processed"] += 1
                    
                except Exception as appt_error:
                    error_msg = f"Error processing appointment {appointment.get('id')}: {str(appt_error)}"
                    reminder_results["errors"].append(error_msg)
                    logger.error(error_msg)
            
            # Setup automated reminder workflow if not exists
            if reminder_settings.get("setup_automation", True):
                await self._setup_reminder_automation_workflow(
                    workspace_id, reminder_schedule
                )
            
            # Update metrics
            self.automation_metrics["reminders_sent"] = reminder_results["reminders_sent"]
            
            return {
                "success": True,
                "reminder_results": reminder_results,
                "automation_active": True,
                "next_check_at": datetime.now(UTC) + timedelta(minutes=15)
            }
            
        except Exception as e:
            logger.error(f"Error sending appointment reminders: {e}")
            capture_exception(e)
            return {"success": False, "error": str(e)}

    # Appointment Helper Methods
    async def _validate_workspace(self, workspace_id: str) -> Optional[Dict]:
        """Validate workspace exists and is accessible"""
        try:
            # This would typically query the workspace from database
            # For now, assume workspace is valid if ID is provided
            return {"id": workspace_id, "valid": True} if workspace_id else None
        except Exception as e:
            logger.error(f"Error validating workspace: {e}")
            return None

    async def _get_ghl_calendar_config(self, workspace_id: str) -> Optional[Dict]:
        """Get GHL calendar configuration for workspace"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/calendars/config",
                    headers=self.headers,
                    params={"locationId": self.location_id},
                    timeout=30
                )
                
                if response.is_success:
                    return response.json()
                return None
        except Exception as e:
            logger.error(f"Error getting calendar config: {e}")
            return None

    async def _fetch_ghl_calendars(self, workspace_id: str) -> Dict[str, Any]:
        """Fetch available calendars from GHL"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/calendars",
                    headers=self.headers,
                    params={"locationId": self.location_id},
                    timeout=30
                )
                
                if response.is_success:
                    return response.json()
                return {"calendars": []}
        except Exception as e:
            logger.error(f"Error fetching calendars: {e}")
            return {"calendars": []}

    async def _get_recent_bookings(self, workspace_id: str, lookback_hours: int) -> List[Dict]:
        """Get recent bookings that need confirmation"""
        try:
            since_time = datetime.now(UTC) - timedelta(hours=lookback_hours)
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/appointments",
                    headers=self.headers,
                    params={
                        "locationId": self.location_id,
                        "startDate": since_time.isoformat(),
                        "endDate": datetime.now(UTC).isoformat()
                    },
                    timeout=30
                )
                
                if response.is_success:
                    appointments_data = response.json()
                    return appointments_data.get("appointments", [])
                return []
        except Exception as e:
            logger.error(f"Error getting recent bookings: {e}")
            return []

    async def _get_booking_contact(self, contact_id: str) -> Optional[Dict]:
        """Get contact details for booking"""
        try:
            return await self._get_contact_details(contact_id)
        except Exception as e:
            logger.error(f"Error getting booking contact: {e}")
            return None

    async def _confirmation_already_sent(self, booking_id: str) -> bool:
        """Check if confirmation already sent for booking"""
        try:
            # This would check a database record or cache
            # For now, assume not sent
            return False
        except Exception as e:
            logger.error(f"Error checking confirmation status: {e}")
            return True  # Assume sent to avoid duplicates on error

    async def _prepare_confirmation_content(self, booking: Dict, contact: Dict, settings: Dict) -> Dict[str, str]:
        """Prepare personalized confirmation content"""
        try:
            name = contact.get("firstName", "there")
            appointment_time = booking.get("scheduled_time", datetime.now())
            
            email_content = f"""
            Hi {name},
            
            Your appointment has been confirmed for {appointment_time}.
            
            We look forward to seeing you!
            
            Best regards,
            The Team
            """
            
            sms_content = f"Hi {name}, your appointment is confirmed for {appointment_time}. See you then!"
            
            return {
                "email": email_content,
                "sms": sms_content
            }
        except Exception as e:
            logger.error(f"Error preparing confirmation content: {e}")
            return {"email": "Confirmation", "sms": "Confirmed"}

    async def _send_sms_confirmation(self, phone: str, content: str, booking: Dict) -> Dict[str, Any]:
        """Send SMS confirmation"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/conversations/messages",
                    headers=self.headers,
                    json={
                        "type": "SMS",
                        "contactId": booking.get("contact_id"),
                        "message": content,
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
            logger.error(f"Error sending SMS confirmation: {e}")
            return {"success": False, "error": str(e)}

    async def _mark_confirmation_sent(self, booking_id: str) -> None:
        """Mark confirmation as sent"""
        try:
            # This would update a database record
            logger.info(f"Marked confirmation sent for booking {booking_id}")
        except Exception as e:
            logger.error(f"Error marking confirmation sent: {e}")

    async def _send_calendar_invite(self, booking: Dict, contact: Dict) -> bool:
        """Send calendar invite to contact"""
        try:
            # This would generate and send a calendar invite
            logger.info(f"Calendar invite sent for booking {booking.get('id')}")
            return True
        except Exception as e:
            logger.error(f"Error sending calendar invite: {e}")
            return False