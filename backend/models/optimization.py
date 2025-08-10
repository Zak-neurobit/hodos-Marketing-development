from uuid import uuid4
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Enum, Float, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum

from core.database import Base


class OptimizationType(str, enum.Enum):
    BUDGET_SHIFT = "budget_shift"
    AUDIENCE_CHANGE = "audience_change"
    BID_ADJUSTMENT = "bid_adjustment"
    CREATIVE_SWAP = "creative_swap"
    CAMPAIGN_PAUSE = "campaign_pause"
    CAMPAIGN_RESUME = "campaign_resume"


class OptimizationStatus(str, enum.Enum):
    PENDING = "pending"
    APPLIED = "applied"
    REJECTED = "rejected"
    FAILED = "failed"


class OptimizationLog(Base):
    __tablename__ = "optimization_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"), nullable=False)
    type = Column(Enum(OptimizationType), nullable=False)
    status = Column(Enum(OptimizationStatus), default=OptimizationStatus.PENDING)
    
    # Optimization Details
    reason = Column(Text)
    changes = Column(JSON, nullable=False)
    
    # Performance Impact
    metrics_before = Column(JSON, default={})
    metrics_after = Column(JSON, default={})
    impact_score = Column(Float)
    
    # AI Analysis
    ai_confidence = Column(Float)
    ai_reasoning = Column(JSON, default={})
    
    created_at = Column(DateTime, default=datetime.utcnow)
    applied_at = Column(DateTime)
    
    # Relationships
    campaign = relationship("Campaign", back_populates="optimization_logs")