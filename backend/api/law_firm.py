"""Law Firm API endpoints for comprehensive legal practice management.

Provides REST API endpoints for:
- Law firm multi-tenant management
- Client and matter tracking
- Time entry and billing
- Document management with privilege controls
- Marketing campaign integration
- Ethical wall and conflict checking
- Compliance and audit logging
"""

from datetime import date, datetime
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import and_, desc, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from models.law_firm import (
    BillingType,
    Client as LegalClient,
    ClientType,
    FirmLocation,
    FirmSize,
    FirmUser,
    LawFirm,
    LeadSource,
    LegalCampaign,
    Matter,
    MatterStatus,
    MatterType,
    PracticeArea,
    TimeEntry,
    UserRole as LegalUserRole,
)

router = APIRouter(prefix="/law-firms", tags=["law-firms"])


# Pydantic schemas for request/response models
class PracticeAreaResponse(BaseModel):
    """Practice area enum response."""

    value: str
    label: str


class FirmSizeResponse(BaseModel):
    """Firm size enum response."""

    value: str
    label: str


class LawFirmBase(BaseModel):
    """Base law firm schema."""

    name: str = Field(..., max_length=255)
    legal_name: str = Field(..., max_length=255)
    tax_id: str | None = Field(None, max_length=50)
    bar_number: Optional[str] = Field(None, max_length=50)
    size: FirmSize
    practice_areas: List[PracticeArea]
    phone: str | None = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=255)
    website: Optional[str] = Field(None, max_length=255)
    subscription_tier: str = Field(default="basic", max_length=50)
    payment_terms: int = Field(default=30)
    data_retention_years: int = Field(default=7, ge=1, le=50)
    ethical_wall_enabled: bool = Field(default=True)
    conflict_checking_enabled: bool = Field(default=True)
    trust_accounting_enabled: bool = Field(default=False)
    marketing_budget: float | None = Field(None, ge=0)
    preferred_lead_sources: Optional[List[LeadSource]] = None


class LawFirmCreate(LawFirmBase):
    """Create law firm schema."""


class LawFirmResponse(LawFirmBase):
    """Law firm response schema."""

    id: UUID
    created_at: datetime
    updated_at: datetime
    is_active: bool

    class Config:
        """Pydantic config."""

        from_attributes = True


class FirmLocationBase(BaseModel):
    """Base firm location schema."""

    name: str = Field(..., max_length=255)
    is_primary: bool = Field(default=False)
    address_line1: str = Field(..., max_length=255)
    address_line2: str | None = Field(None, max_length=255)
    city: str = Field(..., max_length=100)
    state: str = Field(..., max_length=50)
    postal_code: str = Field(..., max_length=20)
    country: str = Field(default="United States", max_length=100)
    phone: str | None = Field(None, max_length=20)
    fax: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=255)
    timezone: Optional[str] = Field(None, max_length=50)
    practice_areas: List[PracticeArea] | None = None


class FirmLocationResponse(FirmLocationBase):
    """Firm location response schema."""

    id: UUID
    firm_id: UUID
    latitude: float | None = None
    longitude: Optional[float] = None
    is_active: bool
    created_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


class FirmUserBase(BaseModel):
    """Base firm user schema."""

    email: str = Field(..., max_length=255)
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)
    middle_name: str | None = Field(None, max_length=100)
    suffix: Optional[str] = Field(None, max_length=20)
    role: LegalUserRole
    title: Optional[str] = Field(None, max_length=100)
    practice_areas: List[PracticeArea] | None = None
    bar_number: Optional[str] = Field(None, max_length=50)
    bar_states: Optional[List[str]] = None
    bar_admission_date: Optional[date] = None
    is_attorney: bool = Field(default=False)
    hire_date: date | None = None
    hourly_rate: Optional[float] = Field(None, ge=0)
    billable_hour_target: Optional[int] = Field(None, ge=0)
    phone: Optional[str] = Field(None, max_length=20)
    mobile: str | None = Field(None, max_length=20)
    can_manage_campaigns: bool = Field(default=False)
    can_view_analytics: bool = Field(default=False)
    can_approve_marketing_spend: bool = Field(default=False)


class FirmUserResponse(FirmUserBase):
    """Firm user response schema."""

    id: UUID
    firm_id: UUID
    location_id: UUID | None = None
    is_active: bool
    last_login: Optional[datetime] = None
    created_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


class ClientBase(BaseModel):
    """Base client schema."""

    client_number: str = Field(..., max_length=50)
    client_type: ClientType = Field(default=ClientType.INDIVIDUAL)
    first_name: str | None = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    middle_name: Optional[str] = Field(None, max_length=100)
    suffix: Optional[str] = Field(None, max_length=20)
    date_of_birth: date | None = None
    business_name: Optional[str] = Field(None, max_length=255)
    business_type: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    phone: str | None = Field(None, max_length=20)
    mobile: Optional[str] = Field(None, max_length=20)
    preferred_contact: str = Field(default="email", max_length=20)
    address_line1: Optional[str] = Field(None, max_length=255)
    address_line2: str | None = Field(None, max_length=255)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=50)
    postal_code: Optional[str] = Field(None, max_length=20)
    country: str = Field(default="United States", max_length=100)
    lead_source: LeadSource | None = None
    referral_source: Optional[str] = Field(None, max_length=255)
    estimated_case_value: Optional[float] = Field(None, ge=0)
    language_preference: str = Field(default="en", max_length=10)


class ClientResponse(ClientBase):
    """Client response schema."""

    id: UUID
    firm_id: UUID
    campaign_id: UUID | None = None
    lead_created_date: Optional[datetime] = None
    first_contact_date: Optional[datetime] = None
    is_active: bool
    conflict_checked: bool
    conflict_check_date: datetime | None = None
    created_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


class MatterBase(BaseModel):
    """Base matter schema."""

    matter_number: str = Field(..., max_length=50)
    matter_name: str = Field(..., max_length=255)
    practice_area: PracticeArea
    matter_type: MatterType
    description: str | None = None
    case_summary: Optional[str] = None
    status: MatterStatus = Field(default=MatterStatus.PROSPECTIVE)
    opened_date: date
    statute_limitations: date | None = None
    estimated_value: Optional[float] = Field(None, ge=0)
    billing_type: BillingType = Field(default=BillingType.HOURLY)
    contingency_percentage: Optional[float] = Field(None, ge=0, le=100)
    hourly_rate: float | None = Field(None, ge=0)
    flat_fee_amount: Optional[float] = Field(None, ge=0)
    retainer_amount: Optional[float] = Field(None, ge=0)
    court_name: Optional[str] = Field(None, max_length=255)
    case_number: str | None = Field(None, max_length=100)
    judge_name: Optional[str] = Field(None, max_length=255)
    jurisdiction: Optional[str] = Field(None, max_length=100)
    priority_level: int = Field(default=3, ge=1, le=5)
    case_complexity: str | None = Field(None, max_length=20)
    estimated_hours: Optional[int] = Field(None, ge=0)


class MatterResponse(MatterBase):
    """Matter response schema."""

    id: UUID
    firm_id: UUID
    client_id: UUID
    closed_date: date | None = None
    settlement_amount: Optional[float] = None
    judgment_amount: Optional[float] = None
    fees_collected: Optional[float] = None
    costs_incurred: float | None = None
    lead_source: Optional[LeadSource] = None
    campaign_id: Optional[UUID] = None
    estimated_marketing_cost: Optional[float] = None
    ethical_wall_exempt: bool = Field(default=False)
    conflict_waiver_signed: bool = Field(default=False)
    created_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


class TimeEntryBase(BaseModel):
    """Base time entry schema."""

    entry_date: date
    hours: float = Field(..., gt=0, le=24)
    hourly_rate: float = Field(..., ge=0)
    is_billable: bool = Field(default=True)
    description: str = Field(..., min_length=1)
    task_category: str | None = Field(None, max_length=100)


class TimeEntryResponse(TimeEntryBase):
    """Time entry response schema."""

    id: UUID
    firm_id: UUID
    matter_id: UUID | None = None
    user_id: UUID
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    billed_amount: float | None = None
    is_approved: bool = Field(default=False)
    approved_by: Optional[UUID] = None
    approved_date: Optional[datetime] = None
    is_invoiced: bool = Field(default=False)
    created_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


class LegalCampaignBase(BaseModel):
    """Base legal campaign schema."""

    name: str = Field(..., max_length=255)
    description: str | None = None
    campaign_type: str = Field(..., max_length=50)
    practice_areas: List[PracticeArea]
    target_locations: Optional[List[str]] = None
    status: str = Field(default="draft", max_length=20)
    start_date: date | None = None
    end_date: Optional[date] = None
    total_budget: Optional[float] = Field(None, ge=0)
    daily_budget: Optional[float] = Field(None, ge=0)


class LegalCampaignResponse(LegalCampaignBase):
    """Legal campaign response schema."""

    id: UUID
    firm_id: UUID
    spent_amount: float = Field(default=0)
    impressions: int = Field(default=0)
    clicks: int = Field(default=0)
    leads_generated: int = Field(default=0)
    consultations_scheduled: int = Field(default=0)
    clients_retained: int = Field(default=0)
    cases_signed: int = Field(default=0)
    total_case_value: float = Field(default=0)
    average_case_value: float = Field(default=0)
    cost_per_case: float | None = None
    tracking_phone: Optional[str] = None
    landing_page_url: Optional[str] = None
    created_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


# API Endpoints
@router.get("/practice-areas", response_model=list[PracticeAreaResponse])
async def get_practice_areas():
    """Get all available practice areas."""
    return [
        {"value": area.value, "label": area.value.replace("_", " ").title()}
        for area in PracticeArea
    ]


@router.get("/firm-sizes", response_model=list[FirmSizeResponse])
async def get_firm_sizes():
    """Get all available firm sizes."""
    return [
        {"value": size.value, "label": size.value.replace("_", " ").title()}
        for size in FirmSize
    ]


@router.post("/", response_model=LawFirmResponse, status_code=status.HTTP_201_CREATED)
async def create_law_firm(firm_data: LawFirmCreate, db: AsyncSession = Depends(get_db)):
    """Create a new law firm."""
    # Check if firm name already exists
    existing_firm = await db.execute(
        db.select(LawFirm).filter(LawFirm.name == firm_data.name),
    )
    if existing_firm.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Law firm with this name already exists",
        )

    # Create new law firm
    firm = LawFirm(**firm_data.model_dump())
    db.add(firm)
    await db.commit()
    await db.refresh(firm)

    return firm


@router.get("/", response_model=list[LawFirmResponse])
async def get_law_firms(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    search: str | None = Query(None),
    practice_area: Optional[PracticeArea] = Query(None),
    size: Optional[FirmSize] = Query(None),
    active_only: bool = Query(True),
    db: AsyncSession = Depends(get_db),
):
    """Get law firms with filtering and pagination."""
    query = db.select(LawFirm)

    # Apply filters
    if active_only:
        query = query.filter(LawFirm.is_active)

    if search:
        query = query.filter(
            or_(
                LawFirm.name.ilike(f"%{search}%"),
                LawFirm.legal_name.ilike(f"%{search}%"),
                LawFirm.email.ilike(f"%{search}%"),
            ),
        )

    if practice_area:
        query = query.filter(LawFirm.practice_areas.contains([practice_area]))

    if size:
        query = query.filter(LawFirm.size == size)

    # Apply pagination and ordering
    query = query.order_by(LawFirm.name).offset(skip).limit(limit)

    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{firm_id}", response_model=LawFirmResponse)
async def get_law_firm(firm_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a specific law firm by ID."""
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )
    return firm


@router.put("/{firm_id}", response_model=LawFirmResponse)
async def update_law_firm(
    firm_id: UUID,
    firm_data: LawFirmCreate,
    db: AsyncSession = Depends(get_db),
):
    """Update a law firm."""
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    # Update firm data
    for field, value in firm_data.model_dump(exclude_unset=True).items():
        setattr(firm, field, value)

    await db.commit()
    await db.refresh(firm)
    return firm


@router.delete("/{firm_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_law_firm(firm_id: UUID, db: AsyncSession = Depends(get_db)):
    """Soft delete a law firm."""
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    firm.is_active = False
    await db.commit()


# Firm Locations
@router.post(
    "/{firm_id}/locations",
    response_model=FirmLocationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_firm_location(
    firm_id: UUID,
    location_data: FirmLocationBase,
    db: AsyncSession = Depends(get_db),
):
    """Create a new firm location."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    location = FirmLocation(firm_id=firm_id, **location_data.model_dump())
    db.add(location)
    await db.commit()
    await db.refresh(location)

    return location


@router.get("/{firm_id}/locations", response_model=list[FirmLocationResponse])
async def get_firm_locations(firm_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get all locations for a law firm."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    result = await db.execute(
        db.select(FirmLocation)
        .filter(FirmLocation.firm_id == firm_id)
        .filter(FirmLocation.is_active)
        .order_by(FirmLocation.is_primary.desc(), FirmLocation.name)
    )
    return result.scalars().all()


# Firm Users
@router.post(
    "/{firm_id}/users",
    response_model=FirmUserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_firm_user(
    firm_id: UUID,
    user_data: FirmUserBase,
    db: AsyncSession = Depends(get_db),
):
    """Create a new firm user."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    # Check if user email already exists in firm
    existing_user = await db.execute(
        db.select(FirmUser).filter(
            and_(FirmUser.firm_id == firm_id, FirmUser.email == user_data.email),
        )
    )
    if existing_user.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists in the firm",
        )

    user = FirmUser(firm_id=firm_id, **user_data.model_dump())
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return user


@router.get("/{firm_id}/users", response_model=list[FirmUserResponse])
async def get_firm_users(
    firm_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    role: LegalUserRole | None = Query(None),
    active_only: bool = Query(True),
    db: AsyncSession = Depends(get_db),
):
    """Get firm users with filtering and pagination."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    query = db.select(FirmUser).filter(FirmUser.firm_id == firm_id)

    if active_only:
        query = query.filter(FirmUser.is_active)

    if role:
        query = query.filter(FirmUser.role == role)

    query = (
        query.order_by(FirmUser.last_name, FirmUser.first_name)
        .offset(skip)
        .limit(limit)
    )

    result = await db.execute(query)
    return result.scalars().all()


# Clients
@router.post(
    "/{firm_id}/clients",
    response_model=ClientResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_client(
    firm_id: UUID,
    client_data: ClientBase,
    db: AsyncSession = Depends(get_db),
):
    """Create a new client."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    # Check if client number already exists in firm
    existing_client = await db.execute(
        db.select(LegalClient).filter(
            and_(
                LegalClient.firm_id == firm_id,
                LegalClient.client_number == client_data.client_number,
            ),
        )
    )
    if existing_client.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Client with this number already exists in the firm",
        )

    client = LegalClient(firm_id=firm_id, **client_data.model_dump())
    db.add(client)
    await db.commit()
    await db.refresh(client)

    return client


@router.get("/{firm_id}/clients", response_model=list[ClientResponse])
async def get_firm_clients(
    firm_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    search: str | None = Query(None),
    client_type: Optional[ClientType] = Query(None),
    lead_source: Optional[LeadSource] = Query(None),
    active_only: bool = Query(True),
    db: AsyncSession = Depends(get_db),
):
    """Get firm clients with filtering and pagination."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    query = db.select(LegalClient).filter(LegalClient.firm_id == firm_id)

    if active_only:
        query = query.filter(LegalClient.is_active)

    if search:
        query = query.filter(
            or_(
                LegalClient.first_name.ilike(f"%{search}%"),
                LegalClient.last_name.ilike(f"%{search}%"),
                LegalClient.business_name.ilike(f"%{search}%"),
                LegalClient.email.ilike(f"%{search}%"),
            ),
        )

    if client_type:
        query = query.filter(LegalClient.client_type == client_type)

    if lead_source:
        query = query.filter(LegalClient.lead_source == lead_source)

    query = (
        query.order_by(LegalClient.last_name, LegalClient.first_name)
        .offset(skip)
        .limit(limit)
    )

    result = await db.execute(query)
    return result.scalars().all()


# Matters
@router.post(
    "/{firm_id}/matters",
    response_model=MatterResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_matter(
    firm_id: UUID,
    matter_data: MatterBase,
    db: AsyncSession = Depends(get_db),
):
    """Create a new matter."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    # Check if matter number already exists in firm
    existing_matter = await db.execute(
        db.select(Matter).filter(
            and_(
                Matter.firm_id == firm_id,
                Matter.matter_number == matter_data.matter_number,
            ),
        )
    )
    if existing_matter.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Matter with this number already exists in the firm",
        )

    matter = Matter(firm_id=firm_id, **matter_data.model_dump())
    db.add(matter)
    await db.commit()
    await db.refresh(matter)

    return matter


@router.get("/{firm_id}/matters", response_model=list[MatterResponse])
async def get_firm_matters(
    firm_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    search: str | None = Query(None),
    practice_area: Optional[PracticeArea] = Query(None),
    status: Optional[MatterStatus] = Query(None),
    client_id: Optional[UUID] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Get firm matters with filtering and pagination."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    query = db.select(Matter).filter(Matter.firm_id == firm_id)

    if search:
        query = query.filter(
            or_(
                Matter.matter_name.ilike(f"%{search}%"),
                Matter.matter_number.ilike(f"%{search}%"),
                Matter.description.ilike(f"%{search}%"),
            ),
        )

    if practice_area:
        query = query.filter(Matter.practice_area == practice_area)

    if status:
        query = query.filter(Matter.status == status)

    if client_id:
        query = query.filter(Matter.client_id == client_id)

    query = (
        query.order_by(desc(Matter.opened_date), Matter.matter_name)
        .offset(skip)
        .limit(limit)
    )

    result = await db.execute(query)
    return result.scalars().all()


# Time Entries
@router.post(
    "/{firm_id}/time-entries",
    response_model=TimeEntryResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_time_entry(
    firm_id: UUID,
    user_id: UUID,
    matter_id: UUID | None,
    entry_data: TimeEntryBase,
    db: AsyncSession = Depends(get_db),
):
    """Create a new time entry."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    # Verify user exists and belongs to firm
    user = await db.execute(
        db.select(FirmUser).filter(
            and_(FirmUser.id == user_id, FirmUser.firm_id == firm_id),
        )
    )
    if not user.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found or doesn't belong to this firm",
        )

    # Verify matter exists if provided
    if matter_id:
        matter = await db.execute(
            db.select(Matter).filter(
                and_(Matter.id == matter_id, Matter.firm_id == firm_id),
            )
        )
        if not matter.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Matter not found or doesn't belong to this firm",
            )

    time_entry = TimeEntry(
        firm_id=firm_id,
        user_id=user_id,
        matter_id=matter_id,
        **entry_data.model_dump(),
    )
    db.add(time_entry)
    await db.commit()
    await db.refresh(time_entry)

    return time_entry


@router.get("/{firm_id}/time-entries", response_model=list[TimeEntryResponse])
async def get_firm_time_entries(
    firm_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    user_id: UUID | None = Query(None),
    matter_id: Optional[UUID] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    billable_only: bool | None = Query(None),
    approved_only: Optional[bool] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Get firm time entries with filtering and pagination."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    query = db.select(TimeEntry).filter(TimeEntry.firm_id == firm_id)

    if user_id:
        query = query.filter(TimeEntry.user_id == user_id)

    if matter_id:
        query = query.filter(TimeEntry.matter_id == matter_id)

    if start_date:
        query = query.filter(TimeEntry.entry_date >= start_date)

    if end_date:
        query = query.filter(TimeEntry.entry_date <= end_date)

    if billable_only is not None:
        query = query.filter(TimeEntry.is_billable == billable_only)

    if approved_only is not None:
        query = query.filter(TimeEntry.is_approved == approved_only)

    query = (
        query.order_by(desc(TimeEntry.entry_date), desc(TimeEntry.created_at))
        .offset(skip)
        .limit(limit)
    )

    result = await db.execute(query)
    return result.scalars().all()


# Legal Campaigns
@router.post(
    "/{firm_id}/campaigns",
    response_model=LegalCampaignResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_legal_campaign(
    firm_id: UUID,
    campaign_data: LegalCampaignBase,
    db: AsyncSession = Depends(get_db),
):
    """Create a new legal marketing campaign."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    campaign = LegalCampaign(firm_id=firm_id, **campaign_data.model_dump())
    db.add(campaign)
    await db.commit()
    await db.refresh(campaign)

    return campaign


@router.get("/{firm_id}/campaigns", response_model=list[LegalCampaignResponse])
async def get_firm_campaigns(
    firm_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    practice_area: PracticeArea | None = Query(None),
    status: Optional[str] = Query(None),
    active_only: bool = Query(False),
    db: AsyncSession = Depends(get_db),
):
    """Get firm legal campaigns with filtering and pagination."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    query = db.select(LegalCampaign).filter(LegalCampaign.firm_id == firm_id)

    if practice_area:
        query = query.filter(LegalCampaign.practice_areas.contains([practice_area]))

    if status:
        query = query.filter(LegalCampaign.status == status)

    if active_only:
        query = query.filter(LegalCampaign.status == "active")

    query = query.order_by(desc(LegalCampaign.created_at)).offset(skip).limit(limit)

    result = await db.execute(query)
    return result.scalars().all()


# Analytics and Reporting
@router.get("/{firm_id}/analytics/summary")
async def get_firm_analytics_summary(
    firm_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Get firm analytics summary dashboard data."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    # Get key metrics
    clients_count = await db.scalar(
        db.select(func.count(LegalClient.id)).filter(
            and_(LegalClient.firm_id == firm_id, LegalClient.is_active)
        )
    )

    active_matters_count = await db.scalar(
        db.select(func.count(Matter.id)).filter(
            and_(Matter.firm_id == firm_id, Matter.status.in_(["active", "pending"])),
        )
    )

    total_matters_count = await db.scalar(
        db.select(func.count(Matter.id)).filter(Matter.firm_id == firm_id),
    )

    # Get billable hours for current month
    from datetime import datetime

    current_month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0)
    billable_hours = (
        await db.scalar(
            db.select(func.sum(TimeEntry.hours)).filter(
                and_(
                    TimeEntry.firm_id == firm_id,
                    TimeEntry.is_billable,
                    TimeEntry.entry_date >= current_month_start.date(),
                )
            )
        )
        or 0
    )

    # Get total case values
    total_case_value = (
        await db.scalar(
            db.select(func.sum(Matter.estimated_value)).filter(
                and_(Matter.firm_id == firm_id, Matter.estimated_value.isnot(None)),
            )
        )
        or 0
    )

    settled_case_value = (
        await db.scalar(
            db.select(func.sum(Matter.settlement_amount)).filter(
                and_(Matter.firm_id == firm_id, Matter.settlement_amount.isnot(None)),
            )
        )
        or 0
    )

    return {
        "clients_count": clients_count or 0,
        "active_matters_count": active_matters_count or 0,
        "total_matters_count": total_matters_count or 0,
        "billable_hours_current_month": float(billable_hours),
        "total_estimated_case_value": float(total_case_value),
        "total_settled_case_value": float(settled_case_value),
        "active_campaigns_count": 0,  # TODO: Add campaign count
        "conversion_rate": (
            (clients_count / total_matters_count * 100)
            if total_matters_count > 0
            else 0
        ),
    }


@router.get("/{firm_id}/analytics/practice-areas")
async def get_practice_area_analytics(
    firm_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Get analytics breakdown by practice area."""
    # Verify firm exists
    firm = await db.get(LawFirm, firm_id)
    if not firm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Law firm not found",
        )

    # Get matter counts by practice area
    result = await db.execute(
        db.select(Matter.practice_area, func.count(Matter.id).label("count"))
        .filter(Matter.firm_id == firm_id)
        .group_by(Matter.practice_area)
        .order_by(func.count(Matter.id).desc()),
    )

    practice_area_stats = []
    for practice_area, count in result:
        # Get average case value for this practice area
        avg_value = await db.scalar(
            db.select(func.avg(Matter.estimated_value)).filter(
                and_(
                    Matter.firm_id == firm_id,
                    Matter.practice_area == practice_area,
                    Matter.estimated_value.isnot(None),
                ),
            )
        )

        practice_area_stats.append(
            {
                "practice_area": practice_area.value,
                "matter_count": count,
                "average_case_value": float(avg_value) if avg_value else 0,
            },
        )

    return practice_area_stats
