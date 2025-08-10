from uuid import uuid4
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Enum, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum

from core.database import Base


class ContentType(str, enum.Enum):
    AD_COPY = "ad_copy"
    IMAGE = "image"
    VIDEO = "video"
    VOICE = "voice"
    MEME = "meme"
    SOCIAL_POST = "social_post"
    LANDING_PAGE = "landing_page"


class ContentStatus(str, enum.Enum):
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"
    APPROVED = "approved"
    REJECTED = "rejected"


class AIContent(Base):
    __tablename__ = "ai_content"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    type = Column(Enum(ContentType), nullable=False)
    status = Column(Enum(ContentStatus), default=ContentStatus.GENERATING)
    
    # Generation Details
    prompt = Column(Text)
    model_used = Column(String(100))
    parameters = Column(JSON, default={})
    
    # Output
    output = Column(JSON, nullable=False)
    variations = Column(JSON, default=[])
    
    # Metadata
    platform = Column(String(50))
    brand_voice = Column(JSON, default={})
    performance_score = Column(JSON, default={})
    
    # Usage
    used_in_campaigns = Column(JSON, default=[])
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="ai_content")