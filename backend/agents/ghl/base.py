"""GoHighLevel Automation Agent - Base Module

Core classes, configurations, and base functionality for GHL automation.
This module contains the foundation for all GHL automation features.
"""

import asyncio
import json
import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from enum import Enum
from decimal import Decimal, ROUND_HALF_UP
from dataclasses import dataclass, field

# ML imports - optional dependencies
try:
    import numpy as np
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score
    ML_AVAILABLE = True
except ImportError:
    # ML dependencies not available - fallback to rule-based only
    ML_AVAILABLE = False
    np = None
    RandomForestClassifier = None
    StandardScaler = None
    train_test_split = None
    accuracy_score = None

import httpx
from langchain_core.tools import tool
from langchain_core.messages import AIMessage, HumanMessage
from loguru import logger
from sqlalchemy import func, and_, or_, desc, select, create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.langgraph_base import BaseAgent, AgentState
from core.config import settings
from core.database import get_session
from core.monitoring import capture_exception, increment_counter
from models.ghl_integration import (
    GHLCampaign, GHLContact, GHLConversation, GHLMessage, 
    GHLWebhook, GHLWorkflow, CampaignStatus, MessageStatus
)
from models.user import User
from models.workspace import Workspace
from services.ghl_service import GHLService


class WorkflowType(Enum):
    """Types of GHL workflows that can be automated"""
    LEAD_NURTURING = "lead_nurturing"
    SALES_FOLLOW_UP = "sales_follow_up"
    CUSTOMER_ONBOARDING = "customer_onboarding"
    RETENTION_CAMPAIGN = "retention_campaign"
    REACTIVATION_SEQUENCE = "reactivation_sequence"
    EVENT_TRIGGERED = "event_triggered"


class PipelineStage(Enum):
    """Standard sales pipeline stages"""
    LEAD = "lead"
    QUALIFIED = "qualified"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"


class ContactSegment(Enum):
    """Contact segmentation categories"""
    HOT_LEAD = "hot_lead"
    WARM_LEAD = "warm_lead"
    COLD_LEAD = "cold_lead"
    CUSTOMER = "customer"
    VIP_CUSTOMER = "vip_customer"
    INACTIVE = "inactive"


class LeadBehavior(Enum):
    """Lead behavior tracking categories"""
    EMAIL_OPENED = "email_opened"
    EMAIL_CLICKED = "email_clicked"
    SMS_REPLIED = "sms_replied"
    WEBSITE_VISITED = "website_visited"
    FORM_SUBMITTED = "form_submitted"
    APPOINTMENT_BOOKED = "appointment_booked"
    PHONE_ANSWERED = "phone_answered"
    SOCIAL_ENGAGED = "social_engaged"
    DOCUMENT_VIEWED = "document_viewed"
    VIDEO_WATCHED = "video_watched"


class LeadScoringCriteria(Enum):
    """Lead scoring criteria types"""
    DEMOGRAPHIC = "demographic"
    BEHAVIORAL = "behavioral"
    ENGAGEMENT = "engagement"
    SOURCE = "source"
    TEMPORAL = "temporal"
    CUSTOM = "custom"


@dataclass
class WorkflowConfiguration:
    """Configuration for GHL workflow creation"""
    name: str
    workflow_type: WorkflowType
    triggers: List[str]
    actions: List[Dict[str, Any]]
    conditions: Dict[str, Any] = field(default_factory=dict)
    timing_settings: Dict[str, Any] = field(default_factory=dict)
    personalization_rules: Dict[str, Any] = field(default_factory=dict)
    active: bool = True


@dataclass
class PipelineConfiguration:
    """Configuration for GHL sales pipeline"""
    name: str
    stages: List[Dict[str, Any]]
    automation_rules: Dict[str, Any] = field(default_factory=dict)
    scoring_criteria: Dict[str, Any] = field(default_factory=dict)
    notification_settings: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TagRule:
    """Dynamic tag rule configuration"""
    name: str
    behavior_triggers: List[LeadBehavior]
    conditions: Dict[str, Any]
    tag_to_apply: str
    priority: int = 1
    active: bool = True


@dataclass
class LeadScore:
    """Lead scoring result"""
    contact_id: str
    total_score: float
    demographic_score: float
    behavioral_score: float
    engagement_score: float
    created_at: datetime
    factors: Dict[str, float] = field(default_factory=dict)


@dataclass
class SegmentConfiguration:
    """Contact segment configuration"""
    name: str
    criteria: Dict[str, Any]
    score_threshold: Optional[float] = None
    behavior_requirements: List[LeadBehavior] = field(default_factory=list)
    time_window_days: int = 30
    auto_update: bool = True


class BaseGHLAgent:
    """
    Base class for GHL automation modules providing common functionality
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self.ghl_service = GHLService(session)
        
        # GHL API configuration
        self.base_url = "https://services.leadconnectorhq.com"
        self.headers = {
            "Authorization": f"Bearer {settings.GHL_API_KEY}",
            "Content-Type": "application/json",
            "Version": "2021-07-28",
        }
        self.location_id = settings.GHL_LOCATION_ID
        
        # Performance tracking
        self.automation_metrics = {
            "workflows_created": 0,
            "contacts_synced": 0,
            "pipelines_optimized": 0,
            "conversions_tracked": 0,
            "automation_success_rate": 0.0,
            "last_sync_timestamp": datetime.now(UTC)
        }
        
        # Initialize ML models for lead scoring
        self.lead_scoring_model = None
        self.scaler = StandardScaler() if ML_AVAILABLE else None
        self._initialize_ml_models()

    def _initialize_ml_models(self):
        """Initialize machine learning models for lead scoring"""
        try:
            if ML_AVAILABLE and RandomForestClassifier is not None:
                # Initialize Random Forest model for lead scoring
                self.lead_scoring_model = RandomForestClassifier(
                    n_estimators=100,
                    max_depth=10,
                    min_samples_split=5,
                    min_samples_leaf=2,
                    random_state=42
                )
                logger.info("ML models initialized for lead scoring")
            else:
                logger.info("ML dependencies not available - using rule-based scoring only")
                self.lead_scoring_model = None
        except Exception as e:
            logger.error(f"Failed to initialize ML models: {e}")
            self.lead_scoring_model = None

    def _validate_ghl_credentials(self) -> bool:
        """Validate GHL API credentials and connection"""
        try:
            # Simple validation check
            return (
                bool(settings.GHL_API_KEY) and
                bool(settings.GHL_LOCATION_ID) and
                len(settings.GHL_API_KEY) > 20  # Basic key format validation
            )
        except Exception as e:
            logger.error(f"GHL credentials validation failed: {e}")
            return False

    async def _find_existing_contact(self, workspace_id: str, contact_data: Dict) -> Optional[GHLContact]:
        """Find existing contact by email or phone"""
        try:
            email = contact_data.get("email")
            phone = contact_data.get("phone")
            
            if not email and not phone:
                return None
                
            query = select(GHLContact).where(
                and_(
                    GHLContact.workspace_id == workspace_id,
                    or_(
                        GHLContact.email == email if email else False,
                        GHLContact.phone == phone if phone else False
                    )
                )
            )
            
            result = await self.session.execute(query)
            return result.scalar_one_or_none()
            
        except Exception as e:
            logger.error(f"Error finding existing contact: {e}")
            return None

    async def _create_contact_record(self, workspace_id: str, contact_data: Dict):
        """Create a new GHL contact record"""
        try:
            ghl_contact = GHLContact(
                workspace_id=workspace_id,
                ghl_contact_id=contact_data.get("id", str(uuid.uuid4())),
                email=contact_data.get("email"),
                phone=contact_data.get("phone"),
                first_name=contact_data.get("firstName", ""),
                last_name=contact_data.get("lastName", ""),
                tags=contact_data.get("tags", []),
                source=contact_data.get("source", "API"),
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC)
            )
            
            self.session.add(ghl_contact)
            await self.session.commit()
            
            logger.info(f"Created GHL contact record: {ghl_contact.ghl_contact_id}")
            
        except Exception as e:
            logger.error(f"Error creating contact record: {e}")
            await self.session.rollback()
            raise

    def _format_workflow_actions(self, actions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format workflow actions for GHL API"""
        formatted_actions = []
        
        for action in actions:
            action_type = action.get("type", "")
            
            if action_type == "send_sms":
                formatted_actions.append({
                    "id": str(uuid.uuid4()),
                    "type": "send_message",
                    "settings": {
                        "type": "SMS",
                        "message": action.get("message", ""),
                        "delay": action.get("delay", 0)
                    }
                })
            elif action_type == "send_email":
                formatted_actions.append({
                    "id": str(uuid.uuid4()),
                    "type": "send_email",
                    "name": action.get("name", "Send Email"),
                    "settings": {
                        "subject": action.get("subject", ""),
                        "body": action.get("body", ""),
                        "delay": action.get("delay", 0)
                    }
                })
            elif action_type == "add_tag":
                formatted_actions.append({
                    "id": str(uuid.uuid4()),
                    "type": "add_tags",
                    "settings": {
                        "tags": action.get("tags", [])
                    }
                })
                
        return formatted_actions

    def _get_default_pipeline_stages(self) -> List[Dict[str, Any]]:
        """Get default pipeline stages configuration"""
        return [
            {
                "id": str(uuid.uuid4()),
                "name": "New Lead",
                "position": 0,
                "color": "#3b82f6"
            },
            {
                "id": str(uuid.uuid4()),
                "name": "Qualified",
                "position": 1,
                "color": "#8b5cf6"
            },
            {
                "id": str(uuid.uuid4()),
                "name": "Proposal Sent",
                "position": 2,
                "color": "#f59e0b"
            },
            {
                "id": str(uuid.uuid4()),
                "name": "Negotiating",
                "position": 3,
                "color": "#ef4444"
            },
            {
                "id": str(uuid.uuid4()),
                "name": "Closed Won",
                "position": 4,
                "color": "#10b981"
            },
            {
                "id": str(uuid.uuid4()),
                "name": "Closed Lost",
                "position": 5,
                "color": "#6b7280"
            }
        ]