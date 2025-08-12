"""Pydantic schemas for GoHighLevel integration

This module defines the request/response schemas for GHL endpoints:
- Contact management schemas
- Campaign and workflow schemas
- Opportunity and pipeline schemas
- Appointment schemas
- Task and note schemas
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field, validator, EmailStr
from uuid import UUID


# Contact Schemas

class GHLContactBase(BaseModel):
    """Base contact schema"""
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    phone: str = Field(..., min_length=10, max_length=20)
    email: Optional[EmailStr] = None
    tags: List[str] = Field(default_factory=list)
    source: str = Field(default="HODOS Marketing", max_length=100)
    
    @validator('phone')
    def validate_phone(cls, v):
        """Basic phone validation"""
        import re
        cleaned = re.sub(r'[\s\-\(\)\.]', '', v)
        if not re.match(r'^\+?\d{10,15}$', cleaned):
            raise ValueError('Invalid phone number format')
        return cleaned


class GHLContactCreate(GHLContactBase):
    """Schema for creating contact"""
    custom_fields: Dict[str, Any] = Field(default_factory=dict)


class GHLContactSync(GHLContactBase):
    """Schema for syncing contact"""
    workspace_id: Optional[UUID] = None
    custom_fields: Dict[str, Any] = Field(default_factory=dict)


class GHLContactResponse(BaseModel):
    """Contact response schema"""
    id: str
    firstName: str
    lastName: Optional[str]
    phone: str
    email: Optional[str]
    locationId: str
    tags: List[str]
    dateAdded: datetime
    
    class Config:
        orm_mode = True


# Campaign Schemas

class GHLCampaignCreate(BaseModel):
    """Schema for creating campaign"""
    name: str = Field(..., min_length=1, max_length=255)
    contact_ids: List[str] = Field(..., min_items=1)
    message_template: str = Field(..., min_length=1)
    workflow_id: Optional[str] = None


class GHLCampaignResponse(BaseModel):
    """Campaign response schema"""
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
    """Schema for sending SMS"""
    contact_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1, max_length=1600)
    template_id: Optional[str] = None
    schedule_time: Optional[datetime] = None
    
    @validator('schedule_time')
    def validate_future_time(cls, v):
        if v and v <= datetime.utcnow():
            raise ValueError('Schedule time must be in the future')
        return v


class GHLSMSResponse(BaseModel):
    """SMS response schema"""
    messageId: str
    contactId: str
    status: str
    dateAdded: datetime
    
    class Config:
        orm_mode = True


# Opportunity Schemas

class GHLOpportunityCreate(BaseModel):
    """Schema for creating opportunity"""
    contact_id: str = Field(..., min_length=1)
    pipeline_id: str = Field(..., min_length=1)
    stage_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1, max_length=255)
    value: Optional[float] = Field(None, ge=0)
    custom_fields: Dict[str, Any] = Field(default_factory=dict)


class GHLOpportunityUpdate(BaseModel):
    """Schema for updating opportunity"""
    stage_id: str = Field(..., min_length=1)
    notes: Optional[str] = None


class GHLOpportunityResponse(BaseModel):
    """Opportunity response schema"""
    id: str
    contactId: str
    pipelineId: str
    pipelineStageId: str
    name: str
    monetaryValue: Optional[float]
    status: str
    createdAt: datetime
    
    class Config:
        orm_mode = True


# Appointment Schemas

class GHLAppointmentCreate(BaseModel):
    """Schema for creating appointment"""
    contact_id: str = Field(..., min_length=1)
    calendar_id: str = Field(..., min_length=1)
    start_time: datetime
    duration_minutes: int = Field(default=30, ge=15, le=480)
    title: Optional[str] = Field(None, max_length=255)
    notes: Optional[str] = None
    
    @validator('start_time')
    def validate_future_appointment(cls, v):
        if v <= datetime.utcnow():
            raise ValueError('Appointment must be in the future')
        return v


class GHLAppointmentResponse(BaseModel):
    """Appointment response schema"""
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
    """Schema for triggering workflow"""
    workflow_id: str = Field(..., min_length=1)
    contact_id: str = Field(..., min_length=1)
    custom_data: Dict[str, Any] = Field(default_factory=dict)


class GHLWorkflowDesign(BaseModel):
    """Schema for designing workflow with AI"""
    business_info: Dict[str, Any]
    workflow_goal: str = Field(..., min_length=1)
    target_audience: Dict[str, Any]
    available_channels: List[str] = Field(default=["sms", "email", "voice"])


class GHLWorkflowResponse(BaseModel):
    """Workflow response schema"""
    workflow_design: str
    created_at: datetime
    
    class Config:
        orm_mode = True


# Task Schemas

class GHLTaskCreate(BaseModel):
    """Schema for creating task"""
    contact_id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    assigned_to: Optional[str] = None


class GHLTaskResponse(BaseModel):
    """Task response schema"""
    id: str
    contactId: str
    title: str
    status: str
    dueDate: Optional[datetime]
    createdAt: datetime
    
    class Config:
        orm_mode = True


# Note Schemas

class GHLNoteCreate(BaseModel):
    """Schema for creating note"""
    note: str = Field(..., min_length=1)
    user_id: Optional[str] = None


class GHLNoteResponse(BaseModel):
    """Note response schema"""
    id: str
    body: str
    createdAt: datetime
    
    class Config:
        orm_mode = True


# Pipeline Schemas

class GHLPipelineStage(BaseModel):
    """Pipeline stage schema"""
    id: str
    name: str
    order: int


class GHLPipeline(BaseModel):
    """Pipeline schema"""
    id: str
    name: str
    stages: List[GHLPipelineStage]
    createdAt: datetime


# Calendar Schemas

class GHLCalendar(BaseModel):
    """Calendar schema"""
    id: str
    name: str
    description: Optional[str]
    isActive: bool
    teamMembers: List[str]


# Custom Field Schemas

class GHLCustomField(BaseModel):
    """Custom field schema"""
    id: str
    name: str
    fieldKey: str
    dataType: str
    position: int
    picklistOptions: Optional[List[str]] = None


# Analytics Schemas

class GHLCampaignAnalytics(BaseModel):
    """Campaign analytics schema"""
    campaign_id: str
    total_sent: int
    total_delivered: int
    total_opened: int
    total_clicked: int
    total_replied: int
    conversion_rate: float
    cost_per_conversion: float


class GHLPipelineAnalytics(BaseModel):
    """Pipeline analytics schema"""
    pipeline_id: str
    total_opportunities: int
    total_value: float
    conversion_rate: float
    average_deal_size: float
    average_cycle_days: float
    stage_conversion_rates: Dict[str, float]