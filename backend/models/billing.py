"""Additional Billing Models.

Handle billing events and coupons. Core billing models are in subscription.py.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from core.database import Base


class BillingEvent(Base):
    """Billing-related events and webhooks."""

    __tablename__ = "billing_events"
    __table_args__ = {"extend_existing": True}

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
    """Discount coupons."""

    __tablename__ = "coupons"
    __table_args__ = {"extend_existing": True}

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
