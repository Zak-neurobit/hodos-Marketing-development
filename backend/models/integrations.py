"""
Integration Models
For third-party service connections
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Text, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class IntegrationType(str, Enum):
    """Types of integrations"""
    ZAPIER = "zapier"
    SLACK = "slack"
    SALESFORCE = "salesforce"
    HUBSPOT = "hubspot"
    PIPEDRIVE = "pipedrive"
    MAILCHIMP = "mailchimp"
    SENDGRID = "sendgrid"
    GOHIGHLEVEL = "gohighlevel"
    GOOGLE_SHEETS = "google_sheets"
    WEBHOOK = "webhook"
    CUSTOM_API = "custom_api"


class IntegrationStatus(str, Enum):
    """Integration connection status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    PENDING = "pending"
    EXPIRED = "expired"


class Integration(Base):
    """Third-party integration connections"""
    __tablename__ = "integrations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Integration details
    type = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Authentication
    auth_type = Column(String(50))  # oauth2, api_key, basic, custom
    credentials = Column(JSON)  # Encrypted in production
    access_token = Column(Text)  # Encrypted
    refresh_token = Column(Text)  # Encrypted
    token_expires_at = Column(DateTime)
    
    # Configuration
    config = Column(JSON, default={})
    webhook_url = Column(String(500))
    webhook_secret = Column(String(255))
    
    # Status
    status = Column(String(50), default=IntegrationStatus.PENDING)
    last_sync_at = Column(DateTime)
    last_error = Column(Text)
    error_count = Column(Integer, default=0)
    
    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="integrations")
    workflows = relationship("IntegrationWorkflow", back_populates="integration")
    logs = relationship("IntegrationLog", back_populates="integration")


class IntegrationWorkflow(Base):
    """Automated workflows for integrations"""
    __tablename__ = "integration_workflows"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    integration_id = Column(UUID(as_uuid=True), ForeignKey("integrations.id"), nullable=False)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Workflow details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    trigger_type = Column(String(50))  # event, schedule, webhook, manual
    trigger_config = Column(JSON)
    
    # Actions
    actions = Column(JSON)  # List of actions to perform
    conditions = Column(JSON)  # Conditions for execution
    
    # Execution
    is_active = Column(Boolean, default=True)
    last_run_at = Column(DateTime)
    next_run_at = Column(DateTime)
    run_count = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    failure_count = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    integration = relationship("Integration", back_populates="workflows")
    workspace = relationship("Workspace", back_populates="integration_workflows")
    executions = relationship("WorkflowExecution", back_populates="workflow")


class WorkflowExecution(Base):
    """Execution history for workflows"""
    __tablename__ = "workflow_executions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey("integration_workflows.id"), nullable=False)
    
    # Execution details
    status = Column(String(50))  # running, completed, failed, cancelled
    trigger_data = Column(JSON)
    execution_data = Column(JSON)
    result = Column(JSON)
    
    # Timing
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    duration_ms = Column(Integer)
    
    # Error handling
    error_message = Column(Text)
    error_details = Column(JSON)
    retry_count = Column(Integer, default=0)
    
    # Relationships
    workflow = relationship("IntegrationWorkflow", back_populates="executions")


class IntegrationLog(Base):
    """Logs for integration activities"""
    __tablename__ = "integration_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    integration_id = Column(UUID(as_uuid=True), ForeignKey("integrations.id"), nullable=False)
    
    # Log details
    event_type = Column(String(50))  # sync, webhook, error, auth
    direction = Column(String(20))  # inbound, outbound
    status = Column(String(50))
    
    # Request/Response
    request_data = Column(JSON)
    response_data = Column(JSON)
    headers = Column(JSON)
    
    # Metadata
    ip_address = Column(String(45))
    user_agent = Column(String(500))
    duration_ms = Column(Integer)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    integration = relationship("Integration", back_populates="logs")


class ZapierApp(Base):
    """Zapier app configuration"""
    __tablename__ = "zapier_apps"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # App details
    app_key = Column(String(255), unique=True, nullable=False)
    app_secret = Column(String(255), nullable=False)  # Encrypted
    
    # Triggers
    available_triggers = Column(JSON)
    
    # Actions
    available_actions = Column(JSON)
    
    # Webhooks
    webhook_subscriptions = Column(JSON)
    
    # Usage
    total_tasks = Column(Integer, default=0)
    active_zaps = Column(Integer, default=0)
    
    # Status
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace")


class SlackWorkspace(Base):
    """Slack workspace connections"""
    __tablename__ = "slack_workspaces"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Slack details
    slack_workspace_id = Column(String(255), unique=True, nullable=False)
    slack_workspace_name = Column(String(255))
    slack_team_id = Column(String(255))
    
    # OAuth
    access_token = Column(Text)  # Encrypted
    bot_user_id = Column(String(255))
    bot_access_token = Column(Text)  # Encrypted
    
    # Configuration
    default_channel = Column(String(255))
    notification_settings = Column(JSON)
    
    # Webhooks
    incoming_webhook_url = Column(String(500))
    slash_commands = Column(JSON)
    event_subscriptions = Column(JSON)
    
    # Status
    is_active = Column(Boolean, default=True)
    last_activity_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace")
    channels = relationship("SlackChannel", back_populates="slack_workspace")


class SlackChannel(Base):
    """Slack channels for notifications"""
    __tablename__ = "slack_channels"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slack_workspace_id = Column(UUID(as_uuid=True), ForeignKey("slack_workspaces.id"), nullable=False)
    
    # Channel details
    channel_id = Column(String(255), nullable=False)
    channel_name = Column(String(255))
    is_private = Column(Boolean, default=False)
    
    # Notification settings
    notification_types = Column(JSON)  # List of enabled notifications
    alert_rules = Column(JSON)
    
    # Status
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    slack_workspace = relationship("SlackWorkspace", back_populates="channels")


class CRMConnection(Base):
    """CRM system connections"""
    __tablename__ = "crm_connections"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # CRM details
    crm_type = Column(String(50))  # salesforce, hubspot, pipedrive
    instance_url = Column(String(500))
    api_version = Column(String(50))
    
    # Authentication
    auth_type = Column(String(50))  # oauth2, api_key
    access_token = Column(Text)  # Encrypted
    refresh_token = Column(Text)  # Encrypted
    api_key = Column(Text)  # Encrypted
    
    # Sync configuration
    sync_enabled = Column(Boolean, default=True)
    sync_direction = Column(String(50))  # bidirectional, to_crm, from_crm
    sync_frequency = Column(String(50))  # realtime, hourly, daily
    field_mappings = Column(JSON)
    
    # Objects to sync
    sync_contacts = Column(Boolean, default=True)
    sync_accounts = Column(Boolean, default=True)
    sync_opportunities = Column(Boolean, default=False)
    sync_campaigns = Column(Boolean, default=True)
    
    # Status
    last_sync_at = Column(DateTime)
    last_sync_status = Column(String(50))
    total_synced_records = Column(Integer, default=0)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace")