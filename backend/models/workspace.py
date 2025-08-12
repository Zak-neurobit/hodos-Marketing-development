from uuid import uuid4
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum

from core.database import Base


class WorkspaceRole(str, enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


class Workspace(Base):
    __tablename__ = "workspaces"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, nullable=False)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Billing
    stripe_customer_id = Column(String(255), unique=True, index=True)
    
    settings = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    owner = relationship("User", back_populates="owned_workspaces")
    members = relationship("WorkspaceMember", back_populates="workspace")
    team_members = relationship("TeamMember", back_populates="workspace")
    campaigns = relationship("Campaign", back_populates="workspace")
    platform_accounts = relationship("PlatformAccount", back_populates="workspace")
    ai_content = relationship("AIContent", back_populates="workspace")
    predictive_models = relationship("PredictiveModel", back_populates="workspace")
    automated_creatives = relationship("AutomatedCreative", back_populates="workspace")
    ai_insights = relationship("AIInsight", back_populates="workspace")
    creative_templates = relationship("CreativeTemplate", back_populates="workspace")
    
    # New relationships
    subscription = relationship("Subscription", back_populates="workspace", uselist=False)
    payment_methods = relationship("PaymentMethod", back_populates="workspace")
    integrations = relationship("PlatformIntegration", back_populates="workspace")
    
    # GoHighLevel relationships
    ghl_campaigns = relationship("GHLCampaign", back_populates="workspace")
    ghl_messages = relationship("GHLMessage", back_populates="workspace")
    ghl_contacts = relationship("GHLContact", back_populates="workspace")
    ghl_workflows = relationship("GHLWorkflow", back_populates="workspace")
    ghl_conversations = relationship("GHLConversation", back_populates="workspace")


class WorkspaceMember(Base):
    __tablename__ = "workspace_members"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    role = Column(Enum(WorkspaceRole), nullable=False, default=WorkspaceRole.MEMBER)
    joined_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="members")
    user = relationship("User", back_populates="workspace_memberships")