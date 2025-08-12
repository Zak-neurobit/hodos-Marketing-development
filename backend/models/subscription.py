"""
Subscription and billing models
"""

from uuid import uuid4
from datetime import datetime
from decimal import Decimal
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Boolean, Numeric, Integer, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum

from core.database import Base


class SubscriptionStatus(str, enum.Enum):
    ACTIVE = "active"
    CANCELED = "canceled"
    PAST_DUE = "past_due"
    PAUSED = "paused"
    TRIALING = "trialing"
    INCOMPLETE = "incomplete"
    INCOMPLETE_EXPIRED = "incomplete_expired"


class BillingInterval(str, enum.Enum):
    MONTHLY = "monthly"
    YEARLY = "yearly"
    QUARTERLY = "quarterly"


class PlanTier(str, enum.Enum):
    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class SubscriptionPlan(Base):
    """Subscription plan definitions"""
    __tablename__ = "subscription_plans"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(100), nullable=False, unique=True)
    tier = Column(SQLEnum(PlanTier), nullable=False)
    interval = Column(SQLEnum(BillingInterval), nullable=False)
    
    # Pricing
    price = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default="USD")
    stripe_price_id = Column(String(255), unique=True)
    
    # Features
    features = Column(JSON, default={})
    limits = Column(JSON, default={
        "campaigns": 10,
        "workspaces": 1,
        "team_members": 3,
        "ai_credits": 1000,
        "api_calls": 10000,
        "storage_gb": 10
    })
    
    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    subscriptions = relationship("Subscription", back_populates="plan")


class Subscription(Base):
    """User/Workspace subscriptions"""
    __tablename__ = "subscriptions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("subscription_plans.id"), nullable=False)
    
    # Stripe IDs
    stripe_subscription_id = Column(String(255), unique=True, index=True)
    stripe_customer_id = Column(String(255), index=True)
    
    # Status
    status = Column(SQLEnum(SubscriptionStatus), nullable=False, default=SubscriptionStatus.INCOMPLETE)
    
    # Billing
    current_period_start = Column(DateTime)
    current_period_end = Column(DateTime)
    trial_start = Column(DateTime)
    trial_end = Column(DateTime)
    
    # Usage tracking
    usage = Column(JSON, default={})
    
    # Cancellation
    cancel_at = Column(DateTime)
    canceled_at = Column(DateTime)
    cancel_reason = Column(String(500))
    
    # Additional data
    extra_data = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="subscription")
    plan = relationship("SubscriptionPlan", back_populates="subscriptions")
    invoices = relationship("Invoice", back_populates="subscription")
    usage_records = relationship("UsageRecord", back_populates="subscription")


class Invoice(Base):
    """Billing invoices"""
    __tablename__ = "invoices"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=False)
    
    # Stripe
    stripe_invoice_id = Column(String(255), unique=True, index=True)
    
    # Invoice details
    invoice_number = Column(String(50), unique=True)
    status = Column(String(50), nullable=False)  # draft, open, paid, void, uncollectible
    
    # Amounts
    amount_due = Column(Numeric(10, 2), nullable=False)
    amount_paid = Column(Numeric(10, 2), default=0)
    currency = Column(String(3), default="USD")
    
    # Dates
    due_date = Column(DateTime)
    paid_at = Column(DateTime)
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    
    # PDF
    invoice_pdf_url = Column(String(500))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    subscription = relationship("Subscription", back_populates="invoices")
    line_items = relationship("InvoiceLineItem", back_populates="invoice")


class InvoiceLineItem(Base):
    """Invoice line items"""
    __tablename__ = "invoice_line_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=False)
    
    description = Column(String(500), nullable=False)
    quantity = Column(Integer, default=1)
    unit_price = Column(Numeric(10, 2), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    
    # Type of charge
    type = Column(String(50))  # subscription, usage, one_time
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    invoice = relationship("Invoice", back_populates="line_items")


class PaymentMethod(Base):
    """Stored payment methods"""
    __tablename__ = "payment_methods"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Stripe
    stripe_payment_method_id = Column(String(255), unique=True, index=True)
    
    # Card details (last 4 digits only)
    type = Column(String(50))  # card, bank_account
    brand = Column(String(50))  # visa, mastercard, amex
    last4 = Column(String(4))
    exp_month = Column(Integer)
    exp_year = Column(Integer)
    
    # Status
    is_default = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="payment_methods")


class UsageRecord(Base):
    """Track usage for metered billing"""
    __tablename__ = "usage_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=False)
    
    # What was used
    metric = Column(String(50), nullable=False)  # ai_credits, api_calls, storage_gb
    quantity = Column(Numeric(10, 2), nullable=False)
    
    # When
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    
    # Details
    extra_data = Column(JSON, default={})
    
    # Relationships
    subscription = relationship("Subscription", back_populates="usage_records")