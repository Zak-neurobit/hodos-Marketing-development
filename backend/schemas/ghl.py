"""Pydantic schemas for GoHighLevel (GHL) integration.

This module defines the request/response schemas for GHL API v2:
- Contact synchronization schemas
- Campaign and workflow schemas
- Message and conversation schemas
- Analytics response schemas
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from ..models.ghl_integration import CampaignStatus, MessageStatus

# Email Campaign Schemas

class GHLEmailCampaignCreate(BaseModel):
    """Create email campaign schema."""

    name: str = Field(..., min_length=1, max_length=255)
    subject: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)
    from_email: EmailStr
    reply_to: EmailStr | None = None
    tags: list[str] = Field(default_factory=list)
    segment_filters: dict[str, Any] = Field(default_factory=dict)
    schedule_time: datetime | None = None
    timezone: str = Field(default="UTC")


class GHLEmailContentGenerate(BaseModel):
    """Generate email content schema."""

    business_info: dict[str, Any] = Field(..., description="Business information")
    campaign_goal: str = Field(..., min_length=1, description="Campaign objective")
    target_audience: str = Field(..., min_length=1, description="Target audience description")
    tone: str = Field(default="professional", description="Email tone")
    include_images: bool = Field(default=False, description="Include AI-generated images")


class GHLEmailContentResponse(BaseModel):
    """Email content response schema."""

    subject: str
    preview_text: str
    html_content: str
    text_content: str
    cta_suggestions: list[str]
    subject_variations: list[str]
    images: list[str] = Field(default_factory=list)


class GHLNurtureSequenceCreate(BaseModel):
    """Create nurture sequence schema."""

    workspace_id: str
    lead_source: str = Field(..., min_length=1)
    product_info: dict[str, Any] = Field(..., description="Product/service information")
    sequence_length: int = Field(default=7, ge=3, le=14)
    channels: list[str] = Field(default=["email"], description="Communication channels")


class GHLAutomationCampaignCreate(BaseModel):
    """Complete automation campaign schema."""

    business_profile: dict[str, Any] = Field(..., description="Complete business profile")
    campaign_config: dict[str, Any] = Field(..., description="Campaign configuration")


# Contact Schemas

class GHLContactBase(BaseModel):
    """Base GHL contact schema."""

    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str | None = Field(None, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(None, min_length=10, max_length=20)
    tags: list[str] = Field(default_factory=list)
    custom_fields: dict[str, Any] = Field(default_factory=dict)


class GHLContactResponse(GHLContactBase):
    """GHL contact response schema."""

    id: UUID
    workspace_id: UUID
    ghl_id: str
    ghl_location_id: str
    company: str | None
    ghl_data: dict[str, Any]
    total_messages_sent: int
    total_messages_received: int
    last_contacted: datetime | None
    last_replied: datetime | None
    is_active: bool
    do_not_contact: bool
    last_synced: datetime | None
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True
        from_attributes = True


# Campaign Schemas

class GHLCampaignCreate(BaseModel):
    """Schema for creating GHL campaign."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    message: str = Field(..., min_length=1, max_length=1600)
    workflow_id: str | None = None
    tags: list[str] = Field(default_factory=list)
    segment_filters: dict[str, Any] = Field(default_factory=dict)
    schedule_time: datetime | None = None
    timezone: str = Field(default="UTC", max_length=50)

    @field_validator("schedule_time")
    @classmethod
    def validate_schedule_time(cls, v):
        if v and v <= datetime.now(UTC):
            raise ValueError("Schedule time must be in the future")
        return v


class GHLCampaignUpdate(BaseModel):
    """Schema for updating GHL campaign."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    message: str | None = Field(None, min_length=1, max_length=1600)
    tags: list[str] | None = None
    segment_filters: dict[str, Any] | None = None
    schedule_time: datetime | None = None
    timezone: str | None = Field(None, max_length=50)


class GHLCampaignResponse(GHLCampaignCreate):
    """Schema for GHL campaign response."""

    id: UUID
    workspace_id: UUID
    ghl_workflow_id: str | None
    ghl_location_id: str | None
    status: CampaignStatus
    total_recipients: int
    total_sent: int
    total_delivered: int
    total_failed: int
    total_replied: int
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None
    completed_at: datetime | None

    class Config:
        orm_mode = True
        from_attributes = True


# Message Schemas

class GHLMessageSend(BaseModel):
    """Schema for sending single message via GHL."""

    phone_number: str = Field(..., min_length=10, max_length=20)
    message: str = Field(..., min_length=1, max_length=1600)
    contact_id: str | None = None
    media_urls: list[str] = Field(default_factory=list)

    @field_validator("media_urls")
    @classmethod
    def validate_media_urls(cls, v):
        if len(v) > 10:
            raise ValueError("Maximum 10 media URLs allowed")
        for url in v:
            if not url.startswith(("http://", "https://")):
                raise ValueError(f"Invalid media URL: {url}")
        return v


class GHLMessageResponse(BaseModel):
    """Schema for GHL message response."""

    id: UUID
    workspace_id: UUID
    campaign_id: UUID | None
    ghl_contact_id: str | None
    ghl_message_id: str | None
    ghl_conversation_id: str | None
    phone_number: str | None
    message: str
    media_urls: list[str]
    direction: str
    status: MessageStatus
    sent_at: datetime | None
    delivered_at: datetime | None
    received_at: datetime | None
    read_at: datetime | None
    error: str | None
    click_count: int
    segments: int
    cost: float
    created_at: datetime

    class Config:
        orm_mode = True
        from_attributes = True


# Workflow Schemas

class GHLWorkflowCreate(BaseModel):
    """Schema for creating GHL workflow."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    trigger_type: str = Field(default="manual", max_length=50)
    actions: list[dict[str, Any]] = Field(default_factory=list)


class GHLWorkflowResponse(BaseModel):
    """Schema for GHL workflow response."""

    id: UUID
    workspace_id: UUID
    ghl_id: str
    name: str
    description: str | None
    trigger_type: str
    status: str
    total_enrollments: int
    total_completions: int
    created_at: datetime
    updated_at: datetime
    last_triggered: datetime | None

    class Config:
        orm_mode = True
        from_attributes = True


# Conversation Schemas

class GHLConversationResponse(BaseModel):
    """Schema for GHL conversation response."""

    id: UUID
    workspace_id: UUID
    ghl_id: str
    ghl_contact_id: str | None
    type: str | None
    status: str
    last_message: str | None
    last_message_date: datetime | None
    last_message_direction: str | None
    unread_count: int
    message_count: int
    assigned_to: str | None
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None

    class Config:
        orm_mode = True
        from_attributes = True


# Analytics Schemas

class GHLAnalyticsResponse(BaseModel):
    """Schema for GHL analytics response."""

    campaign: dict[str, Any]
    metrics: dict[str, Any]
    workflow_stats: dict[str, Any]
    engagement: dict[str, Any]

    class Config:
        orm_mode = True


# Sync Schemas

class GHLSyncResponse(BaseModel):
    """Schema for GHL sync response."""

    total_contacts: int
    synced: int
    sync_time: str


# Webhook Schemas

class GHLWebhookData(BaseModel):
    """Schema for GHL webhook data."""

    type: str
    locationId: str | None = None
    contact: dict[str, Any] | None = None
    conversation: dict[str, Any] | None = None
    message: dict[str, Any] | None = None
    opportunity: dict[str, Any] | None = None

    class Config:
        extra = "allow"  # Allow additional GHL fields
