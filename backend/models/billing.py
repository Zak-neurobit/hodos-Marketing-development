"""
Billing and Subscription Models
Handle payments, subscriptions, and usage tracking
"""

from sqlalchemy import Column, String, Boolean, JSON, ForeignKey, Text, Integer, Numeric, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class SubscriptionPlan(Base):
    """Available subscription plans"""
    __tablename__ = "subscription_plans"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    slug = Column(String(50), unique=True, nullable=False)
    
    # Pricing
    price_monthly = Column(Numeric(10, 2), nullable=False)
    price_yearly = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default="USD")
    
    # Features and limits
    features = Column(JSON, default=dict)
    limits = Column(JSON, default=dict)
    
    # AI Usage limits
    ai_content_credits = Column(Integer, default=1000)  # Monthly credits
    ai_image_credits = Column(Integer, default=100)
    ai_optimization_runs = Column(Integer, default=50)
    
    # Platform limits
    max_campaigns = Column(Integer, default=10)
    max_platforms = Column(Integer, default=2)
    max_users = Column(Integer, default=1)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_featured = Column(Boolean, default=False)
    
    # Stripe/Payment provider IDs
    stripe_monthly_price_id = Column(String(100))
    stripe_yearly_price_id = Column(String(100))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    subscriptions = relationship("Subscription", back_populates="plan")
    
    def __repr__(self):
        return f"<SubscriptionPlan {self.name}>"


class Subscription(Base):
    """User/Workspace subscriptions"""
    __tablename__ = "subscriptions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("subscription_plans.id"), nullable=False)
    
    # Billing info
    billing_period = Column(String(20), nullable=False)  # monthly, yearly
    status = Column(String(50), nullable=False)  # active, canceled, past_due, trialing
    
    # Dates
    trial_start = Column(DateTime)
    trial_end = Column(DateTime)
    current_period_start = Column(DateTime, nullable=False)
    current_period_end = Column(DateTime, nullable=False)
    canceled_at = Column(DateTime)
    
    # Payment provider info
    stripe_subscription_id = Column(String(100), unique=True)
    stripe_customer_id = Column(String(100))
    
    # Usage tracking
    usage_data = Column(JSON, default=dict)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace")
    plan = relationship("SubscriptionPlan", back_populates="subscriptions")
    invoices = relationship("Invoice", back_populates="subscription")
    usage_records = relationship("UsageRecord", back_populates="subscription")
    
    def __repr__(self):
        return f"<Subscription {self.workspace_id} - {self.status}>"


class PaymentMethod(Base):
    """Payment methods for workspaces"""
    __tablename__ = "payment_methods"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Payment info
    type = Column(String(50), nullable=False)  # card, paypal, bank_transfer
    is_default = Column(Boolean, default=False)
    
    # Card details (encrypted/tokenized)
    last4 = Column(String(4))
    brand = Column(String(50))  # visa, mastercard, etc
    exp_month = Column(Integer)
    exp_year = Column(Integer)
    
    # Billing address
    billing_name = Column(String(255))
    billing_email = Column(String(255))
    billing_address = Column(JSON)
    
    # Payment provider info
    stripe_payment_method_id = Column(String(100), unique=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace")
    
    def __repr__(self):
        return f"<PaymentMethod {self.type} ****{self.last4}>"


class Invoice(Base):
    """Invoices for subscriptions"""
    __tablename__ = "invoices"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=False)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Invoice details
    invoice_number = Column(String(100), unique=True, nullable=False)
    status = Column(String(50), nullable=False)  # draft, open, paid, void, uncollectible
    
    # Amounts (in cents)
    subtotal = Column(Integer, nullable=False)
    tax = Column(Integer, default=0)
    total = Column(Integer, nullable=False)
    amount_paid = Column(Integer, default=0)
    amount_due = Column(Integer, nullable=False)
    
    # Dates
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    due_date = Column(DateTime)
    paid_at = Column(DateTime)
    
    # Payment info
    payment_method_id = Column(UUID(as_uuid=True), ForeignKey("payment_methods.id"))
    stripe_invoice_id = Column(String(100), unique=True)
    
    # URLs
    invoice_pdf_url = Column(String(500))
    hosted_invoice_url = Column(String(500))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    subscription = relationship("Subscription", back_populates="invoices")
    workspace = relationship("Workspace")
    payment_method = relationship("PaymentMethod")
    line_items = relationship("InvoiceLineItem", back_populates="invoice")
    
    def __repr__(self):
        return f"<Invoice {self.invoice_number} - {self.status}>"


class InvoiceLineItem(Base):
    """Line items on invoices"""
    __tablename__ = "invoice_line_items"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=False)
    
    # Item details
    description = Column(String(500), nullable=False)
    quantity = Column(Integer, default=1)
    unit_amount = Column(Integer, nullable=False)  # In cents
    amount = Column(Integer, nullable=False)  # quantity * unit_amount
    
    # Type
    type = Column(String(50), nullable=False)  # subscription, usage, addon
    
    # Additional data
    extra_data = Column(JSON, default=dict)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    invoice = relationship("Invoice", back_populates="line_items")
    
    def __repr__(self):
        return f"<InvoiceLineItem {self.description}>"


class UsageRecord(Base):
    """Track usage of AI and platform features"""
    __tablename__ = "usage_records"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=False)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Usage type
    usage_type = Column(String(50), nullable=False)  # ai_content, ai_image, api_call, etc
    feature = Column(String(100))  # Specific feature used
    
    # Quantity
    quantity = Column(Integer, default=1)
    credits_used = Column(Integer, default=0)
    
    # Additional data
    extra_data = Column(JSON, default=dict)
    
    # Timestamp
    recorded_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    subscription = relationship("Subscription", back_populates="usage_records")
    workspace = relationship("Workspace")
    
    def __repr__(self):
        return f"<UsageRecord {self.usage_type} - {self.quantity}>"


class BillingEvent(Base):
    """Billing-related events and webhooks"""
    __tablename__ = "billing_events"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"))
    
    # Event info
    event_type = Column(String(100), nullable=False)
    source = Column(String(50), nullable=False)  # stripe, paypal, system
    
    # Event data
    data = Column(JSON, nullable=False)
    
    # Processing
    status = Column(String(50), default="pending")  # pending, processed, failed
    processed_at = Column(DateTime)
    error_message = Column(Text)
    
    # External reference
    external_id = Column(String(200))  # Stripe event ID, etc
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace")
    
    def __repr__(self):
        return f"<BillingEvent {self.event_type} - {self.status}>"


class Coupon(Base):
    """Discount coupons"""
    __tablename__ = "coupons"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(50), unique=True, nullable=False)
    
    # Discount details
    discount_type = Column(String(20), nullable=False)  # percentage, amount
    discount_value = Column(Numeric(10, 2), nullable=False)
    
    # Validity
    valid_from = Column(DateTime, default=datetime.utcnow)
    valid_until = Column(DateTime)
    max_uses = Column(Integer)
    used_count = Column(Integer, default=0)
    
    # Restrictions
    applicable_plans = Column(JSON, default=list)  # List of plan slugs
    minimum_amount = Column(Integer)  # Minimum purchase amount in cents
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Additional info
    description = Column(String(500))
    extra_data = Column(JSON, default=dict)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<Coupon {self.code}>"