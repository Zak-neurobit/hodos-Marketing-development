"""GHL Automation Agent - Modular GoHighLevel CRM Integration.

This module provides comprehensive GoHighLevel CRM automation capabilities
organized into focused, maintainable modules.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from langchain.tools import tool

from .base import BaseGHLAgent
from .sms import GHLSMSAgent
from .email import GHLEmailAgent
from .leads import GHLLeadsAgent
from .appointments import GHLAppointmentsAgent
from .conversions import GHLConversionsAgent
from .pipelines import GHLPipelinesAgent
from .utils import GHLUtils


class GHLAutomationAgent(BaseGHLAgent):
    """
    🚀 COMPREHENSIVE GHL AUTOMATION AGENT
    
    Modular GoHighLevel CRM automation with advanced marketing capabilities:
    - SMS and Email Marketing Automation
    - Lead Management and Scoring  
    - Appointment Scheduling and Management
    - Conversion Tracking and Attribution
    - Sales Pipeline Optimization
    - Multi-channel Campaign Management
    """
    
    def __init__(self, session: AsyncSession):
        super().__init__(session)
        
        # Initialize specialized agents
        self.sms_agent = GHLSMSAgent(session)
        self.email_agent = GHLEmailAgent(session)
        self.leads_agent = GHLLeadsAgent(session)
        self.appointments_agent = GHLAppointmentsAgent(session)
        self.conversions_agent = GHLConversionsAgent(session)
        self.pipelines_agent = GHLPipelinesAgent(session)
        self.utils = GHLUtils(session)
        
        # Agent metadata
        self.agent_name = "GHL Automation Agent"
        self.version = "2.0.0"
        self.capabilities = [
            "SMS Marketing Automation",
            "Email Campaign Management", 
            "Lead Scoring and Segmentation",
            "Appointment Booking and Management",
            "Conversion Tracking and Attribution",
            "Sales Pipeline Optimization",
            "Multi-channel Campaign Orchestration",
            "Customer Lifetime Value Analysis"
        ]

    # ============================================================================
    # SMS MARKETING TOOLS
    # ============================================================================
    
    @tool
    async def create_sms_campaign(self, workspace_id: str, campaign_config: dict) -> dict:
        """Create and launch SMS marketing campaign with advanced targeting and automation."""
        return await self.sms_agent.create_sms_campaign(workspace_id, campaign_config)
    
    @tool
    async def send_bulk_sms(self, workspace_id: str, sms_data: dict) -> dict:
        """Send bulk SMS messages with personalization and delivery tracking."""
        return await self.sms_agent.send_bulk_sms(workspace_id, sms_data)
    
    @tool
    async def schedule_sms_drip_sequence(self, workspace_id: str, sequence_config: dict) -> dict:
        """Set up automated SMS drip sequences with conditional logic."""
        return await self.sms_agent.schedule_sms_drip_sequence(workspace_id, sequence_config)
    
    @tool
    async def track_sms_delivery_status(self, workspace_id: str, tracking_options: dict = None) -> dict:
        """Monitor SMS delivery status and engagement metrics."""
        return await self.sms_agent.track_sms_delivery_status(workspace_id, tracking_options)
    
    @tool
    async def handle_sms_replies(self, workspace_id: str, reply_config: dict = None) -> dict:
        """Process and automate responses to incoming SMS messages."""
        return await self.sms_agent.handle_sms_replies(workspace_id, reply_config)

    # ============================================================================
    # EMAIL MARKETING TOOLS  
    # ============================================================================
    
    @tool
    async def create_email_campaign(self, workspace_id: str, campaign_config: dict) -> dict:
        """Create and launch email marketing campaign with advanced targeting."""
        return await self.email_agent.create_email_campaign(workspace_id, campaign_config)
    
    @tool
    async def send_bulk_email(self, workspace_id: str, email_data: dict) -> dict:
        """Send bulk emails with personalization and engagement tracking."""
        return await self.email_agent.send_bulk_email(workspace_id, email_data)
    
    @tool
    async def schedule_email_drip_sequence(self, workspace_id: str, sequence_config: dict) -> dict:
        """Set up automated email drip sequences with behavioral triggers."""
        return await self.email_agent.schedule_email_drip_sequence(workspace_id, sequence_config)
    
    @tool
    async def track_email_engagement(self, workspace_id: str, tracking_options: dict = None) -> dict:
        """Monitor email engagement metrics and optimize campaigns."""
        return await self.email_agent.track_email_engagement(workspace_id, tracking_options)
    
    @tool
    async def manage_email_templates(self, workspace_id: str, template_config: dict) -> dict:
        """Create and manage email templates with A/B testing."""
        return await self.email_agent.manage_email_templates(workspace_id, template_config)

    # ============================================================================
    # LEAD MANAGEMENT TOOLS
    # ============================================================================
    
    @tool
    async def auto_tag_based_on_behavior(self, workspace_id: str, tagging_config: dict) -> dict:
        """Automatically tag contacts based on behavioral triggers and patterns."""
        return await self.leads_agent.auto_tag_based_on_behavior(workspace_id, tagging_config)
    
    @tool
    async def create_dynamic_tag_rules(self, workspace_id: str, rules_config: dict) -> dict:
        """Create dynamic tagging rules with conditional logic and automation."""
        return await self.leads_agent.create_dynamic_tag_rules(workspace_id, rules_config)
    
    @tool
    async def segment_contacts_by_behavior(self, workspace_id: str, segment_config: dict) -> dict:
        """Segment contacts into behavioral groups for targeted marketing."""
        return await self.leads_agent.segment_contacts_by_behavior(workspace_id, segment_config)
    
    @tool
    async def implement_lead_scoring(self, workspace_id: str, scoring_config: dict) -> dict:
        """Implement ML-powered lead scoring system with continuous learning."""
        return await self.leads_agent.implement_lead_scoring(workspace_id, scoring_config)

    # ============================================================================
    # APPOINTMENT MANAGEMENT TOOLS
    # ============================================================================
    
    @tool
    async def sync_calendar_availability(self, workspace_id: str, calendar_config: dict) -> dict:
        """Sync calendar availability across multiple platforms and team members."""
        return await self.appointments_agent.sync_calendar_availability(workspace_id, calendar_config)
    
    @tool
    async def automate_booking_confirmations(self, workspace_id: str, confirmation_config: dict) -> dict:
        """Automate appointment booking confirmations with personalized messaging."""
        return await self.appointments_agent.automate_booking_confirmations(workspace_id, confirmation_config)
    
    @tool
    async def track_no_shows(self, workspace_id: str, tracking_config: dict = None) -> dict:
        """Track appointment no-shows and implement follow-up automation."""
        return await self.appointments_agent.track_no_shows(workspace_id, tracking_config)
    
    @tool
    async def send_appointment_reminders(self, workspace_id: str, reminder_config: dict) -> dict:
        """Send automated appointment reminders across multiple channels."""
        return await self.appointments_agent.send_appointment_reminders(workspace_id, reminder_config)

    # ============================================================================
    # CONVERSION TRACKING TOOLS
    # ============================================================================
    
    @tool
    async def track_form_submissions(self, workspace_id: str, tracking_options: dict = None) -> dict:
        """Track and analyze form submissions with conversion attribution."""
        return await self.conversions_agent.track_form_submissions(workspace_id, tracking_options)
    
    @tool
    async def monitor_call_conversions(self, workspace_id: str, monitoring_options: dict = None) -> dict:
        """Monitor phone call conversions with automated lead qualification."""
        return await self.conversions_agent.monitor_call_conversions(workspace_id, monitoring_options)
    
    @tool
    async def track_revenue_attribution(self, workspace_id: str, attribution_options: dict = None) -> dict:
        """Track revenue attribution across marketing channels and touchpoints."""
        return await self.conversions_agent.track_revenue_attribution(workspace_id, attribution_options)
    
    @tool
    async def calculate_customer_lifetime_value(self, workspace_id: str, clv_options: dict = None) -> dict:
        """Calculate and predict customer lifetime value with ML analytics."""
        return await self.conversions_agent.calculate_customer_lifetime_value(workspace_id, clv_options)

    # ============================================================================
    # PIPELINE MANAGEMENT TOOLS
    # ============================================================================
    
    @tool
    async def create_sales_pipeline(self, workspace_id: str, pipeline_config: dict) -> dict:
        """Create optimized sales pipeline with automated stage transitions."""
        return await self.pipelines_agent.create_sales_pipeline(workspace_id, pipeline_config)
    
    @tool
    async def move_leads_between_stages(self, workspace_id: str, transition_config: dict) -> dict:
        """Automatically move leads between pipeline stages based on conditions."""
        return await self.pipelines_agent.move_leads_between_stages(workspace_id, transition_config)
    
    @tool
    async def track_pipeline_velocity(self, workspace_id: str, velocity_options: dict = None) -> dict:
        """Track and optimize sales pipeline velocity and conversion rates."""
        return await self.pipelines_agent.track_pipeline_velocity(workspace_id, velocity_options)

    # ============================================================================
    # UTILITY AND HELPER METHODS
    # ============================================================================
    
    async def get_agent_status(self) -> dict:
        """Get comprehensive status of all agent modules."""
        return {
            "agent_name": self.agent_name,
            "version": self.version,
            "capabilities": self.capabilities,
            "modules": {
                "sms_agent": "active" if self.sms_agent else "inactive",
                "email_agent": "active" if self.email_agent else "inactive", 
                "leads_agent": "active" if self.leads_agent else "inactive",
                "appointments_agent": "active" if self.appointments_agent else "inactive",
                "conversions_agent": "active" if self.conversions_agent else "inactive",
                "pipelines_agent": "active" if self.pipelines_agent else "inactive"
            },
            "automation_metrics": getattr(self, 'automation_metrics', {}),
            "last_updated": self.get_current_utc_time().isoformat()
        }
    
    async def validate_workspace_access(self, workspace_id: str) -> bool:
        """Validate workspace access across all modules."""
        return bool(await self.utils.validate_workspace(workspace_id))
    
    def get_available_tools(self) -> list[str]:
        """Get list of all available automation tools."""
        tools = []
        for attr_name in dir(self):
            attr = getattr(self, attr_name)
            if hasattr(attr, '__wrapped__') and hasattr(attr.__wrapped__, '_tool'):
                tools.append(attr_name)
        return sorted(tools)


# Factory function for creating GHL automation agent instances
async def get_ghl_automation_agent(session: AsyncSession) -> GHLAutomationAgent:
    """Factory function to create a GHLAutomationAgent instance."""
    return GHLAutomationAgent(session)


# Module exports
__all__ = [
    "GHLAutomationAgent",
    "get_ghl_automation_agent",
    "BaseGHLAgent",
    "GHLSMSAgent", 
    "GHLEmailAgent",
    "GHLLeadsAgent",
    "GHLAppointmentsAgent",
    "GHLConversionsAgent",
    "GHLPipelinesAgent",
    "GHLUtils"
]