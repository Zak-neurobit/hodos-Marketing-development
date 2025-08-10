"""
Marketing Automation Models
Revolutionary AI-powered automation that exceeds HubSpot, Marketo, and all competitors
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Float, Integer, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class WorkflowStatus(str, Enum):
    """Workflow status types"""
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class TriggerType(str, Enum):
    """Types of workflow triggers"""
    FORM_SUBMISSION = "form_submission"
    PAGE_VISIT = "page_visit"
    EMAIL_OPEN = "email_open"
    EMAIL_CLICK = "email_click"
    LEAD_SCORE = "lead_score"
    DATE_BASED = "date_based"
    PROPERTY_CHANGE = "property_change"
    LIST_MEMBERSHIP = "list_membership"
    WEBHOOK = "webhook"
    CONVERSION = "conversion"
    ENGAGEMENT = "engagement"
    CUSTOM_EVENT = "custom_event"
    AI_PREDICTED = "ai_predicted"


class ActionType(str, Enum):
    """Types of workflow actions"""
    SEND_EMAIL = "send_email"
    SEND_SMS = "send_sms"
    SEND_WHATSAPP = "send_whatsapp"
    WAIT = "wait"
    BRANCH = "branch"
    UPDATE_PROPERTY = "update_property"
    ADD_TO_LIST = "add_to_list"
    REMOVE_FROM_LIST = "remove_from_list"
    CREATE_TASK = "create_task"
    NOTIFY_USER = "notify_user"
    WEBHOOK = "webhook"
    AI_DECISION = "ai_decision"
    PERSONALIZE_CONTENT = "personalize_content"
    SCORE_LEAD = "score_lead"
    ASSIGN_OWNER = "assign_owner"


class EnrollmentStatus(str, Enum):
    """Contact enrollment status"""
    ACTIVE = "active"
    COMPLETED = "completed"
    EXITED = "exited"
    ERROR = "error"


class Workflow(Base):
    """Marketing automation workflows with AI enhancement"""
    __tablename__ = "workflows"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Workflow details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    category = Column(String(100))  # nurture, onboarding, re-engagement, etc.
    
    # Status
    status = Column(String(50), default=WorkflowStatus.DRAFT)
    is_recurring = Column(Boolean, default=False)
    allow_re_enrollment = Column(Boolean, default=False)
    
    # Goals
    goal = Column(String(255))  # What this workflow aims to achieve
    success_metric = Column(JSON, default={})  # How to measure success
    
    # AI features
    ai_optimized = Column(Boolean, default=True)
    ai_personalization_enabled = Column(Boolean, default=True)
    ai_timing_optimization = Column(Boolean, default=True)
    ai_content_generation = Column(Boolean, default=True)
    
    # Performance
    total_enrolled = Column(Integer, default=0)
    currently_active = Column(Integer, default=0)
    total_completed = Column(Integer, default=0)
    total_exited = Column(Integer, default=0)
    
    # Success metrics
    conversion_rate = Column(Float, default=0.0)
    engagement_rate = Column(Float, default=0.0)
    revenue_generated = Column(Float, default=0.0)
    
    # AI insights
    ai_performance_score = Column(Float, default=0.0)  # 0-100
    ai_recommendations = Column(JSON, default=[])
    predicted_improvement = Column(Float, default=0.0)
    
    # Timing
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    activated_at = Column(DateTime)
    
    # Relationships
    triggers = relationship("WorkflowTrigger", back_populates="workflow", cascade="all, delete-orphan")
    actions = relationship("WorkflowAction", back_populates="workflow", cascade="all, delete-orphan")
    enrollments = relationship("WorkflowEnrollment", back_populates="workflow")
    branches = relationship("WorkflowBranch", back_populates="workflow", cascade="all, delete-orphan")


class WorkflowTrigger(Base):
    """Triggers that start workflows"""
    __tablename__ = "workflow_triggers"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey("workflows.id"), nullable=False)
    
    # Trigger configuration
    trigger_type = Column(String(50), nullable=False)
    trigger_name = Column(String(255))
    
    # Trigger criteria
    criteria = Column(JSON, nullable=False)  # Specific trigger conditions
    
    # Re-enrollment
    allow_re_trigger = Column(Boolean, default=False)
    re_trigger_delay_hours = Column(Integer)
    
    # Filters
    segment_filters = Column(JSON, default={})  # Additional filters on who can trigger
    
    # AI enhancement
    ai_predicted_trigger = Column(Boolean, default=False)
    prediction_threshold = Column(Float, default=0.8)  # For AI triggers
    
    # Status
    is_active = Column(Boolean, default=True)
    times_triggered = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    workflow = relationship("Workflow", back_populates="triggers")


class WorkflowAction(Base):
    """Actions taken in workflows"""
    __tablename__ = "workflow_actions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey("workflows.id"), nullable=False)
    
    # Action details
    action_type = Column(String(50), nullable=False)
    action_name = Column(String(255))
    position = Column(Integer)  # Order in workflow
    
    # Configuration
    config = Column(JSON, nullable=False)  # Action-specific configuration
    
    # Timing
    delay_minutes = Column(Integer, default=0)  # Delay before action
    
    # Conditions
    conditions = Column(JSON, default={})  # When to execute
    skip_conditions = Column(JSON, default={})  # When to skip
    
    # AI features
    ai_personalization = Column(Boolean, default=True)
    ai_timing_optimization = Column(Boolean, default=True)
    ai_content_variation = Column(Boolean, default=False)
    
    # Performance
    times_executed = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    error_count = Column(Integer, default=0)
    avg_engagement_rate = Column(Float, default=0.0)
    
    # Branch connections
    next_action_id = Column(UUID(as_uuid=True))  # Default next action
    branch_id = Column(UUID(as_uuid=True), ForeignKey("workflow_branches.id"))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    workflow = relationship("Workflow", back_populates="actions")
    branch = relationship("WorkflowBranch", back_populates="actions")
    executions = relationship("ActionExecution", back_populates="action")


class WorkflowBranch(Base):
    """Conditional branches in workflows"""
    __tablename__ = "workflow_branches"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey("workflows.id"), nullable=False)
    parent_action_id = Column(UUID(as_uuid=True), ForeignKey("workflow_actions.id"))
    
    # Branch details
    branch_name = Column(String(255))
    branch_type = Column(String(50))  # if/else, switch, ai_decision
    
    # Conditions
    conditions = Column(JSON, nullable=False)  # Branch logic
    
    # AI branching
    ai_powered = Column(Boolean, default=False)
    ai_model = Column(String(100))  # Which AI model to use
    ai_criteria = Column(JSON, default={})  # What AI should consider
    
    # Performance
    times_evaluated = Column(Integer, default=0)
    true_count = Column(Integer, default=0)  # Times condition was true
    false_count = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    workflow = relationship("Workflow", back_populates="branches")
    actions = relationship("WorkflowAction", back_populates="branch")


class WorkflowEnrollment(Base):
    """Contacts enrolled in workflows"""
    __tablename__ = "workflow_enrollments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey("workflows.id"), nullable=False)
    contact_id = Column(UUID(as_uuid=True), ForeignKey("contacts.id"), nullable=False)
    
    # Enrollment details
    status = Column(String(50), default=EnrollmentStatus.ACTIVE)
    enrolled_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    exited_at = Column(DateTime)
    
    # Progress
    current_action_id = Column(UUID(as_uuid=True))
    current_step = Column(Integer, default=0)
    
    # Trigger info
    trigger_type = Column(String(50))
    trigger_data = Column(JSON, default={})
    
    # Performance
    actions_completed = Column(Integer, default=0)
    emails_sent = Column(Integer, default=0)
    emails_opened = Column(Integer, default=0)
    emails_clicked = Column(Integer, default=0)
    conversions = Column(Integer, default=0)
    revenue_attributed = Column(Float, default=0.0)
    
    # AI insights
    engagement_score = Column(Float, default=0.0)  # 0-100
    likelihood_to_convert = Column(Float, default=0.0)  # 0-100
    recommended_path = Column(JSON, default={})
    
    # Exit reason
    exit_reason = Column(String(255))
    
    # Relationships
    workflow = relationship("Workflow", back_populates="enrollments")
    contact = relationship("Contact", back_populates="workflow_enrollments")
    executions = relationship("ActionExecution", back_populates="enrollment")


class ActionExecution(Base):
    """Log of action executions"""
    __tablename__ = "action_executions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    enrollment_id = Column(UUID(as_uuid=True), ForeignKey("workflow_enrollments.id"), nullable=False)
    action_id = Column(UUID(as_uuid=True), ForeignKey("workflow_actions.id"), nullable=False)
    
    # Execution details
    executed_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(50))  # success, error, skipped
    
    # Results
    result_data = Column(JSON, default={})
    error_message = Column(Text)
    
    # Performance
    execution_time_ms = Column(Integer)
    
    # AI decisions
    ai_personalization_applied = Column(JSON, default={})
    ai_decision_reasoning = Column(Text)
    
    # Engagement tracking
    engagement_data = Column(JSON, default={})  # Opens, clicks, etc.
    
    # Relationships
    enrollment = relationship("WorkflowEnrollment", back_populates="executions")
    action = relationship("WorkflowAction", back_populates="executions")


class Contact(Base):
    """Unified contact record for automation"""
    __tablename__ = "contacts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Identity
    email = Column(String(255), unique=True)
    phone = Column(String(50))
    first_name = Column(String(100))
    last_name = Column(String(100))
    
    # Source
    source = Column(String(100))  # Where they came from
    source_detail = Column(JSON, default={})
    
    # Properties (flexible schema)
    properties = Column(JSON, default={})
    
    # Lifecycle
    lifecycle_stage = Column(String(50))  # subscriber, lead, mql, sql, customer
    lead_status = Column(String(50))
    
    # Scoring
    lead_score = Column(Integer, default=0)
    engagement_score = Column(Float, default=0.0)
    
    # AI insights
    propensity_to_buy = Column(Float, default=0.0)  # 0-100
    predicted_ltv = Column(Float, default=0.0)
    churn_risk = Column(Float, default=0.0)  # 0-100
    best_channel = Column(String(50))  # email, sms, whatsapp
    best_send_time = Column(String(50))
    interests = Column(JSON, default=[])
    
    # Activity
    last_activity_at = Column(DateTime)
    total_emails_sent = Column(Integer, default=0)
    total_emails_opened = Column(Integer, default=0)
    total_emails_clicked = Column(Integer, default=0)
    
    # Revenue
    total_revenue = Column(Float, default=0.0)
    first_purchase_date = Column(DateTime)
    last_purchase_date = Column(DateTime)
    
    # Consent
    email_opted_in = Column(Boolean, default=True)
    sms_opted_in = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workflow_enrollments = relationship("WorkflowEnrollment", back_populates="contact")
    list_memberships = relationship("ListMembership", back_populates="contact")
    activities = relationship("ContactActivity", back_populates="contact")


class ContactList(Base):
    """Dynamic or static contact lists"""
    __tablename__ = "contact_lists"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # List details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Type
    is_dynamic = Column(Boolean, default=False)
    criteria = Column(JSON, default={})  # For dynamic lists
    
    # Stats
    total_contacts = Column(Integer, default=0)
    
    # AI features
    ai_segmentation = Column(Boolean, default=False)
    predicted_performance = Column(JSON, default={})
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    members = relationship("ListMembership", back_populates="list")


class ListMembership(Base):
    """Contact list membership"""
    __tablename__ = "list_memberships"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    list_id = Column(UUID(as_uuid=True), ForeignKey("contact_lists.id"), nullable=False)
    contact_id = Column(UUID(as_uuid=True), ForeignKey("contacts.id"), nullable=False)
    
    # Membership details
    added_at = Column(DateTime, default=datetime.utcnow)
    added_by = Column(String(50))  # manual, import, workflow, etc.
    
    # Relationships
    list = relationship("ContactList", back_populates="members")
    contact = relationship("Contact", back_populates="list_memberships")


class ContactActivity(Base):
    """Track all contact activities"""
    __tablename__ = "contact_activities"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    contact_id = Column(UUID(as_uuid=True), ForeignKey("contacts.id"), nullable=False)
    
    # Activity details
    activity_type = Column(String(50))  # email_open, page_view, form_submit, etc.
    activity_data = Column(JSON, default={})
    
    # Source
    source = Column(String(50))  # email, web, workflow, etc.
    source_id = Column(UUID(as_uuid=True))  # ID of email, workflow, etc.
    
    # Tracking
    ip_address = Column(String(45))
    user_agent = Column(String(500))
    
    occurred_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    contact = relationship("Contact", back_populates="activities")


class WorkflowTemplate(Base):
    """Pre-built workflow templates"""
    __tablename__ = "workflow_templates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Template info
    name = Column(String(255), nullable=False)
    description = Column(Text)
    category = Column(String(100))
    industry = Column(String(100))
    
    # Template data
    workflow_config = Column(JSON, nullable=False)  # Complete workflow structure
    
    # Performance
    avg_performance_score = Column(Float, default=0.0)
    times_used = Column(Integer, default=0)
    
    # AI features
    ai_optimized = Column(Boolean, default=True)
    requires_ai = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)