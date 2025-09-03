"""Pydantic schemas for GoHighLevel integration.

This module defines the request/response schemas for GHL endpoints:
- Contact management schemas
- Campaign and workflow schemas
- Opportunity and pipeline schemas
- Appointment schemas
- Task and note schemas
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

# Contact Schemas

class GHLContactBase(BaseModel):
    """Base contact schema."""

    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str | None = Field(None, max_length=100)
    phone: str = Field(..., min_length=10, max_length=20)
    email: EmailStr | None = None
    tags: list[str] = Field(default_factory=list)
    source: str = Field(default="HODOS Marketing", max_length=100)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v):
        """Basic phone validation."""
        import re
        cleaned = re.sub(r"[\s\-\(\)\.]", "", v)
        if not re.match(r"^\+?\d{10,15}$", cleaned):
            raise ValueError("Invalid phone number format")
        return cleaned


class GHLContactCreate(GHLContactBase):
    """Schema for creating contact."""

    custom_fields: dict[str, Any] = Field(default_factory=dict)


class GHLContactSync(GHLContactBase):
    """Schema for syncing contact."""

    workspace_id: UUID | None = None
    custom_fields: dict[str, Any] = Field(default_factory=dict)


class GHLContactResponse(BaseModel):
    """Contact response schema."""

    id: str
    firstName: str
    lastName: str | None
    phone: str
    email: str | None
    locationId: str
    tags: list[str]
    dateAdded: datetime

    class Config:
        orm_mode = True


# Campaign Schemas

class GHLCampaignCreate(BaseModel):
    """Schema for creating campaign."""

    name: str = Field(..., min_length=1, max_length=255)
    contact_ids: list[str] = Field(..., min_items=1)
    message_template: str = Field(..., min_length=1)
    workflow_id: str | None = None


class GHLCampaignResponse(BaseModel):
    """Campaign response schema."""

    id: str
    name: str
    locationId: str
    type: str
    status: str
    createdAt: datetime

    class Config:
        orm_mode = True


# SMS Schemas

class GHLSMSSend(BaseModel):
    """Schema for sending SMS."""

    contact_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1, max_length=1600)
    template_id: str | None = None
    schedule_time: datetime | None = None

    @field_validator("schedule_time")
    @classmethod
    def validate_future_time(cls, v):
        if v and v <= datetime.now(UTC):
            raise ValueError("Schedule time must be in the future")
        return v


class GHLSMSResponse(BaseModel):
    """SMS response schema."""

    messageId: str
    contactId: str
    status: str
    dateAdded: datetime

    class Config:
        orm_mode = True


# Opportunity Schemas

class GHLOpportunityCreate(BaseModel):
    """Schema for creating opportunity."""

    contact_id: str = Field(..., min_length=1)
    pipeline_id: str = Field(..., min_length=1)
    stage_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1, max_length=255)
    value: float | None = Field(None, ge=0)
    custom_fields: dict[str, Any] = Field(default_factory=dict)


class GHLOpportunityUpdate(BaseModel):
    """Schema for updating opportunity."""

    stage_id: str = Field(..., min_length=1)
    notes: str | None = None


class GHLOpportunityResponse(BaseModel):
    """Opportunity response schema."""

    id: str
    contactId: str
    pipelineId: str
    pipelineStageId: str
    name: str
    monetaryValue: float | None
    status: str
    createdAt: datetime

    class Config:
        orm_mode = True


# Appointment Schemas

class GHLAppointmentCreate(BaseModel):
    """Schema for creating appointment."""

    contact_id: str = Field(..., min_length=1)
    calendar_id: str = Field(..., min_length=1)
    start_time: datetime
    duration_minutes: int = Field(default=30, ge=15, le=480)
    title: str | None = Field(None, max_length=255)
    notes: str | None = None

    @field_validator("start_time")
    @classmethod
    def validate_future_appointment(cls, v):
        if v <= datetime.now(UTC):
            raise ValueError("Appointment must be in the future")
        return v


class GHLAppointmentResponse(BaseModel):
    """Appointment response schema."""

    id: str
    calendarId: str
    contactId: str
    startTime: datetime
    endTime: datetime
    title: str
    appointmentStatus: str
    createdAt: datetime

    class Config:
        orm_mode = True


# Workflow Schemas

class GHLWorkflowTrigger(BaseModel):
    """Schema for triggering workflow."""

    workflow_id: str = Field(..., min_length=1)
    contact_id: str = Field(..., min_length=1)
    custom_data: dict[str, Any] = Field(default_factory=dict)


class GHLWorkflowDesign(BaseModel):
    """Schema for designing workflow with AI."""

    business_info: dict[str, Any]
    workflow_goal: str = Field(..., min_length=1)
    target_audience: dict[str, Any]
    available_channels: list[str] = Field(default=["sms", "email", "voice"])


class GHLWorkflowResponse(BaseModel):
    """Workflow response schema."""

    workflow_design: str
    created_at: datetime

    class Config:
        orm_mode = True


# Task Schemas

class GHLTaskCreate(BaseModel):
    """Schema for creating task."""

    contact_id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    due_date: datetime | None = None
    assigned_to: str | None = None


class GHLTaskResponse(BaseModel):
    """Task response schema."""

    id: str
    contactId: str
    title: str
    status: str
    dueDate: datetime | None
    createdAt: datetime

    class Config:
        orm_mode = True


# Note Schemas

class GHLNoteCreate(BaseModel):
    """Schema for creating note."""

    note: str = Field(..., min_length=1)
    user_id: str | None = None


class GHLNoteResponse(BaseModel):
    """Note response schema."""

    id: str
    body: str
    createdAt: datetime

    class Config:
        orm_mode = True


# Pipeline Schemas

class GHLPipelineStage(BaseModel):
    """Pipeline stage schema."""

    id: str
    name: str
    order: int


class GHLPipeline(BaseModel):
    """Pipeline schema."""

    id: str
    name: str
    stages: list[GHLPipelineStage]
    createdAt: datetime


# Calendar Schemas

class GHLCalendar(BaseModel):
    """Calendar schema."""

    id: str
    name: str
    description: str | None
    isActive: bool
    teamMembers: list[str]


# Custom Field Schemas

class GHLCustomField(BaseModel):
    """Custom field schema."""

    id: str
    name: str
    fieldKey: str
    dataType: str
    position: int
    picklistOptions: list[str] | None = None


# Analytics Schemas

class GHLCampaignAnalytics(BaseModel):
    """Campaign analytics schema."""

    campaign_id: str
    total_sent: int
    total_delivered: int
    total_opened: int
    total_clicked: int
    total_replied: int
    conversion_rate: float
    cost_per_conversion: float


class GHLPipelineAnalytics(BaseModel):
    """Pipeline analytics schema."""

    pipeline_id: str
    total_opportunities: int
    total_value: float
    conversion_rate: float
    average_deal_size: float
    average_cycle_days: float
    stage_conversion_rates: dict[str, float]
