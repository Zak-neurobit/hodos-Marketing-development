"""Pydantic schemas for GoHighLevel (GHL) integration

This module defines the request/response schemas for GHL API v2:
- Contact synchronization schemas
- Campaign and workflow schemas
- Message and conversation schemas
- Analytics response schemas
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field, validator, EmailStr
from uuid import UUID

from ..models.ghl_integration import CampaignStatus, MessageStatus


# Email Campaign Schemas

class GHLEmailCampaignCreate(BaseModel):
    """Create email campaign schema"""
    name: str = Field(..., min_length=1, max_length=255)
    subject: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)
    from_email: EmailStr
    reply_to: Optional[EmailStr] = None
    tags: List[str] = Field(default_factory=list)
    segment_filters: Dict[str, Any] = Field(default_factory=dict)
    schedule_time: Optional[datetime] = None
    timezone: str = Field(default="UTC")


class GHLEmailContentGenerate(BaseModel):
    """Generate email content schema"""
    business_info: Dict[str, Any] = Field(..., description="Business information")
    campaign_goal: str = Field(..., min_length=1, description="Campaign objective")
    target_audience: str = Field(..., min_length=1, description="Target audience description")
    tone: str = Field(default="professional", description="Email tone")
    include_images: bool = Field(default=False, description="Include AI-generated images")


class GHLEmailContentResponse(BaseModel):
    """Email content response schema"""
    subject: str
    preview_text: str
    html_content: str
    text_content: str
    cta_suggestions: List[str]
    subject_variations: List[str]
    images: List[str] = Field(default_factory=list)


class GHLNurtureSequenceCreate(BaseModel):
    """Create nurture sequence schema"""
    workspace_id: str
    lead_source: str = Field(..., min_length=1)
    product_info: Dict[str, Any] = Field(..., description="Product/service information")
    sequence_length: int = Field(default=7, ge=3, le=14)
    channels: List[str] = Field(default=["email"], description="Communication channels")


class GHLAutomationCampaignCreate(BaseModel):
    """Complete automation campaign schema"""
    business_profile: Dict[str, Any] = Field(..., description="Complete business profile")
    campaign_config: Dict[str, Any] = Field(..., description="Campaign configuration")


# Contact Schemas

class GHLContactBase(BaseModel):
    """Base GHL contact schema"""
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, min_length=10, max_length=20)
    tags: List[str] = Field(default_factory=list)
    custom_fields: Dict[str, Any] = Field(default_factory=dict)


class GHLContactResponse(GHLContactBase):
    """GHL contact response schema"""
    id: UUID
    workspace_id: UUID
    ghl_id: str
    ghl_location_id: str
    company: Optional[str]
    ghl_data: Dict[str, Any]
    total_messages_sent: int
    total_messages_received: int
    last_contacted: Optional[datetime]
    last_replied: Optional[datetime]
    is_active: bool
    do_not_contact: bool
    last_synced: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        orm_mode = True
        from_attributes = True


# Campaign Schemas

class GHLCampaignCreate(BaseModel):
    """Schema for creating GHL campaign"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=1600)
    workflow_id: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    segment_filters: Dict[str, Any] = Field(default_factory=dict)
    schedule_time: Optional[datetime] = None
    timezone: str = Field(default="UTC", max_length=50)
    
    @validator('schedule_time')
    def validate_schedule_time(cls, v):
        if v and v <= datetime.utcnow():
            raise ValueError('Schedule time must be in the future')
        return v


class GHLCampaignUpdate(BaseModel):
    """Schema for updating GHL campaign"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    message: Optional[str] = Field(None, min_length=1, max_length=1600)
    tags: Optional[List[str]] = None
    segment_filters: Optional[Dict[str, Any]] = None
    schedule_time: Optional[datetime] = None
    timezone: Optional[str] = Field(None, max_length=50)


class GHLCampaignResponse(GHLCampaignCreate):
    """Schema for GHL campaign response"""
    id: UUID
    workspace_id: UUID
    ghl_workflow_id: Optional[str]
    ghl_location_id: Optional[str]
    status: CampaignStatus
    total_recipients: int
    total_sent: int
    total_delivered: int
    total_failed: int
    total_replied: int
    created_at: datetime
    updated_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    
    class Config:
        orm_mode = True
        from_attributes = True


# Message Schemas

class GHLMessageSend(BaseModel):
    """Schema for sending single message via GHL"""
    phone_number: str = Field(..., min_length=10, max_length=20)
    message: str = Field(..., min_length=1, max_length=1600)
    contact_id: Optional[str] = None
    media_urls: List[str] = Field(default_factory=list)
    
    @validator('media_urls')
    def validate_media_urls(cls, v):
        if len(v) > 10:
            raise ValueError('Maximum 10 media URLs allowed')
        for url in v:
            if not url.startswith(('http://', 'https://')):
                raise ValueError(f'Invalid media URL: {url}')
        return v


class GHLMessageResponse(BaseModel):
    """Schema for GHL message response"""
    id: UUID
    workspace_id: UUID
    campaign_id: Optional[UUID]
    ghl_contact_id: Optional[str]
    ghl_message_id: Optional[str]
    ghl_conversation_id: Optional[str]
    phone_number: Optional[str]
    message: str
    media_urls: List[str]
    direction: str
    status: MessageStatus
    sent_at: Optional[datetime]
    delivered_at: Optional[datetime]
    received_at: Optional[datetime]
    read_at: Optional[datetime]
    error: Optional[str]
    click_count: int
    segments: int
    cost: float
    created_at: datetime
    
    class Config:
        orm_mode = True
        from_attributes = True


# Workflow Schemas

class GHLWorkflowCreate(BaseModel):
    """Schema for creating GHL workflow"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    trigger_type: str = Field(default="manual", max_length=50)
    actions: List[Dict[str, Any]] = Field(default_factory=list)


class GHLWorkflowResponse(BaseModel):
    """Schema for GHL workflow response"""
    id: UUID
    workspace_id: UUID
    ghl_id: str
    name: str
    description: Optional[str]
    trigger_type: str
    status: str
    total_enrollments: int
    total_completions: int
    created_at: datetime
    updated_at: datetime
    last_triggered: Optional[datetime]
    
    class Config:
        orm_mode = True
        from_attributes = True


# Conversation Schemas

class GHLConversationResponse(BaseModel):
    """Schema for GHL conversation response"""
    id: UUID
    workspace_id: UUID
    ghl_id: str
    ghl_contact_id: Optional[str]
    type: Optional[str]
    status: str
    last_message: Optional[str]
    last_message_date: Optional[datetime]
    last_message_direction: Optional[str]
    unread_count: int
    message_count: int
    assigned_to: Optional[str]
    created_at: datetime
    updated_at: datetime
    closed_at: Optional[datetime]
    
    class Config:
        orm_mode = True
        from_attributes = True


# Analytics Schemas

class GHLAnalyticsResponse(BaseModel):
    """Schema for GHL analytics response"""
    campaign: Dict[str, Any]
    metrics: Dict[str, Any]
    workflow_stats: Dict[str, Any]
    engagement: Dict[str, Any]
    
    class Config:
        orm_mode = True


# Sync Schemas

class GHLSyncResponse(BaseModel):
    """Schema for GHL sync response"""
    total_contacts: int
    synced: int
    sync_time: str


# Webhook Schemas

class GHLWebhookData(BaseModel):
    """Schema for GHL webhook data"""
    type: str
    locationId: Optional[str] = None
    contact: Optional[Dict[str, Any]] = None
    conversation: Optional[Dict[str, Any]] = None
    message: Optional[Dict[str, Any]] = None
    opportunity: Optional[Dict[str, Any]] = None
    
    class Config:
        extra = "allow"  # Allow additional GHL fields