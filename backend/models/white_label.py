"""
White Label Models
Support for multi-tenant architecture and custom branding
"""

from sqlalchemy import Column, String, Boolean, JSON, ForeignKey, Text, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from core.database import Base


class Agency(Base):
    """Agency/Reseller account model"""
    __tablename__ = "agencies"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    slug = Column(String(100), unique=True, nullable=False)  # URL-friendly name
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Branding
    logo_url = Column(String(500))
    favicon_url = Column(String(500))
    primary_color = Column(String(7), default="#1a73e8")  # Hex color
    secondary_color = Column(String(7), default="#34a853")
    
    # Custom domain
    custom_domain = Column(String(255))
    domain_verified = Column(Boolean, default=False)
    
    # Features and limits
    plan_type = Column(String(50), default="starter")  # starter, professional, enterprise
    max_clients = Column(Integer, default=10)
    max_users_per_client = Column(Integer, default=5)
    features = Column(JSON, default=dict)  # Enabled features
    
    # Customization
    custom_css = Column(Text)
    email_templates = Column(JSON, default=dict)
    default_settings = Column(JSON, default=dict)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    
    # Relationships
    owner = relationship("User", back_populates="agencies")
    clients = relationship("Client", back_populates="agency", cascade="all, delete-orphan")
    invitations = relationship("ClientInvitation", back_populates="agency")
    
    def __repr__(self):
        return f"<Agency {self.name}>"


class Client(Base):
    """Client account under an agency"""
    __tablename__ = "clients"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agency_id = Column(UUID(as_uuid=True), ForeignKey("agencies.id"), nullable=False)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Client info
    company_name = Column(String(100), nullable=False)
    contact_email = Column(String(255), nullable=False)
    contact_phone = Column(String(50))
    
    # Branding overrides (optional)
    logo_url = Column(String(500))
    primary_color = Column(String(7))
    
    # Access control
    is_active = Column(Boolean, default=True)
    can_view_analytics = Column(Boolean, default=True)
    can_manage_campaigns = Column(Boolean, default=False)
    can_manage_budget = Column(Boolean, default=False)
    allowed_platforms = Column(JSON, default=list)  # ['facebook', 'google', etc.]
    
    # Budget limits
    monthly_budget_limit = Column(Integer)  # In cents
    total_budget_limit = Column(Integer)
    
    # Custom settings
    custom_settings = Column(JSON, default=dict)
    
    # Relationships
    agency = relationship("Agency", back_populates="clients")
    workspace = relationship("Workspace")
    users = relationship("ClientUser", back_populates="client", cascade="all, delete-orphan")
    reports = relationship("ClientReport", back_populates="client")
    
    def __repr__(self):
        return f"<Client {self.company_name}>"


class ClientUser(Base):
    """User access to client accounts"""
    __tablename__ = "client_users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Role and permissions
    role = Column(String(50), default="viewer")  # viewer, editor, admin
    permissions = Column(JSON, default=dict)
    
    # Access tracking
    last_login = Column(String(50))
    login_count = Column(Integer, default=0)
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Relationships
    client = relationship("Client", back_populates="users")
    user = relationship("User")
    
    def __repr__(self):
        return f"<ClientUser {self.user_id} -> {self.client_id}>"


class ClientInvitation(Base):
    """Invitations to join client accounts"""
    __tablename__ = "client_invitations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agency_id = Column(UUID(as_uuid=True), ForeignKey("agencies.id"), nullable=False)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)
    
    # Invitation details
    email = Column(String(255), nullable=False)
    role = Column(String(50), default="viewer")
    invited_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    # Token for invitation link
    token = Column(String(100), unique=True, nullable=False)
    expires_at = Column(String(50), nullable=False)
    
    # Status
    status = Column(String(50), default="pending")  # pending, accepted, expired
    accepted_at = Column(String(50))
    
    # Relationships
    agency = relationship("Agency", back_populates="invitations")
    client = relationship("Client")
    invited_by = relationship("User")
    
    def __repr__(self):
        return f"<ClientInvitation {self.email} -> {self.client_id}>"


class WhiteLabelTemplate(Base):
    """Templates for white-label customization"""
    __tablename__ = "white_label_templates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agency_id = Column(UUID(as_uuid=True), ForeignKey("agencies.id"), nullable=False)
    
    # Template info
    name = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)  # email, report, dashboard
    
    # Content
    content = Column(Text, nullable=False)
    variables = Column(JSON, default=dict)  # Available template variables
    
    # Status
    is_active = Column(Boolean, default=True)
    is_default = Column(Boolean, default=False)
    
    # Relationships
    agency = relationship("Agency")
    
    def __repr__(self):
        return f"<WhiteLabelTemplate {self.name}>"


class ClientReport(Base):
    """Scheduled reports for clients"""
    __tablename__ = "client_reports"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)
    
    # Report configuration
    name = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)  # performance, roi, campaign, custom
    frequency = Column(String(50), nullable=False)  # daily, weekly, monthly
    
    # Recipients
    recipients = Column(JSON, default=list)  # List of email addresses
    
    # Filters and options
    filters = Column(JSON, default=dict)
    include_sections = Column(JSON, default=list)
    
    # Schedule
    next_run = Column(String(50))
    last_run = Column(String(50))
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Relationships
    client = relationship("Client", back_populates="reports")
    
    def __repr__(self):
        return f"<ClientReport {self.name}>"