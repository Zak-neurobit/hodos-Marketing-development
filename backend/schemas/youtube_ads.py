"""YouTube Ads Schemas
Pydantic models for YouTube advertising endpoints.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

# Request Schemas

class YouTubeVideoCampaignCreate(BaseModel):
    """Create YouTube video campaign schema."""

    customer_id: str = Field(..., description="Google Ads customer ID")
    name: str = Field(..., min_length=1, max_length=255)
    video_type: str = Field(..., description="Type of video campaign")
    daily_budget: float = Field(..., gt=0, description="Daily budget in dollars")
    bidding_strategy: str = Field(..., description="Bidding strategy type")
    target_cpa: float | None = Field(None, gt=0, description="Target CPA for conversion bidding")
    target_cpm: float | None = Field(None, gt=0, description="Target CPM for impression bidding")
    start_date: datetime = Field(..., description="Campaign start date")
    end_date: datetime | None = Field(None, description="Campaign end date")
    include_display_network: bool = Field(default=True, description="Include Google Display Network")
    targeting: dict[str, Any] | None = Field(default_factory=dict, description="Initial targeting settings")

    @field_validator("video_type")
    @classmethod
    def validate_video_type(cls, v):
        valid_types = ["skippable_instream", "non_skippable_instream", "video_discovery", "bumper", "outstream", "masthead"]
        if v not in valid_types:
            raise ValueError(f'Invalid video type. Must be one of: {", ".join(valid_types)}')
        return v

    @field_validator("bidding_strategy")
    @classmethod
    def validate_bidding_strategy(cls, v):
        valid_strategies = ["manual_cpv", "target_cpa", "target_cpm", "maximize_conversions"]
        if v not in valid_strategies:
            raise ValueError(f'Invalid bidding strategy. Must be one of: {", ".join(valid_strategies)}')
        return v

    @field_validator("end_date")
    @classmethod
    def validate_dates(cls, v, values):
        if v and "start_date" in values and v <= values["start_date"]:
            raise ValueError("End date must be after start date")
        return v


class YouTubeVideoAdCreate(BaseModel):
    """Create video ad schema."""

    customer_id: str = Field(..., description="Google Ads customer ID")
    name: str = Field(..., min_length=1, max_length=255)
    video_type: str = Field(..., description="Type of video ad")
    video_id: str = Field(..., description="YouTube video ID or Google Ads video resource ID")
    video_url: str | None = Field(None, description="YouTube video URL")
    thumbnail_url: str | None = Field(None, description="Video thumbnail URL")
    duration: int | None = Field(None, gt=0, description="Video duration in seconds")
    headline: str | None = Field(None, max_length=30, description="Ad headline")
    cta_text: str | None = Field(None, max_length=15, description="Call-to-action button text")
    landing_url: str = Field(..., description="Landing page URL")
    mobile_landing_url: str | None = Field(None, description="Mobile-specific landing URL")
    tracking_template: str | None = Field(None, description="Tracking URL template")
    companion_banner: str | None = Field(None, description="Companion banner resource")
    max_cpv: float | None = Field(0.10, gt=0, description="Maximum cost per view")


class YouTubeTargetingCreate(BaseModel):
    """YouTube campaign targeting schema."""

    customer_id: str = Field(..., description="Google Ads customer ID")
    demographics: dict[str, Any] | None = Field(None, description="Demographic targeting")
    interests: dict[str, Any] | None = Field(None, description="Interest targeting")
    placements: dict[str, Any] | None = Field(None, description="Placement targeting")
    keywords: list[dict[str, str]] | None = Field(None, description="Keyword targeting")
    topics: list[str] | None = Field(None, description="Topic targeting")
    devices: dict[str, Any] | None = Field(None, description="Device targeting")
    locations: list[dict[str, Any]] | None = Field(None, description="Location targeting")

    class Config:
        schema_extra = {
            "example": {
                "customer_id": "1234567890",
                "demographics": {
                    "age_ranges": ["18-24", "25-34"],
                    "genders": ["male", "female"],
                    "parental_status": "parent",
                },
                "interests": {
                    "affinity_audiences": ["sports_fans", "technology_enthusiasts"],
                    "in_market_audiences": ["autos_vehicles"],
                },
                "placements": {
                    "youtube_channels": ["UCxxxxx"],
                    "youtube_videos": ["dQw4w9WgXcQ"],
                },
                "keywords": [
                    {"text": "marketing software", "match_type": "broad"},
                    {"text": "crm platform", "match_type": "phrase"},
                ],
                "devices": {
                    "types": ["mobile", "desktop"],
                    "bid_modifiers": {"mobile": 1.2},
                },
            },
        }


class YouTubeOptimizationRequest(BaseModel):
    """YouTube campaign optimization request."""

    target_cpv: float | None = Field(None, gt=0, description="Target cost per view")
    target_cpa: float | None = Field(None, gt=0, description="Target cost per action")
    optimization_goals: list[str] = Field(..., description="Optimization objectives")
    auto_apply: bool = Field(default=False, description="Automatically apply recommendations")

    @field_validator("optimization_goals")
    @classmethod
    def validate_goals(cls, v):
        valid_goals = ["views", "conversions", "brand_awareness", "consideration", "reach"]
        for goal in v:
            if goal not in valid_goals:
                raise ValueError(f"Invalid optimization goal: {goal}")
        return v


class YouTubeRemarketingCreate(BaseModel):
    """Create YouTube remarketing list schema."""

    customer_id: str = Field(..., description="Google Ads customer ID")
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(None, max_length=500)
    membership_days: int = Field(default=30, ge=1, le=540, description="Membership duration in days")
    youtube_channel_id: str | None = Field(None, description="YouTube channel ID for engagement")
    youtube_video_ids: list[str] | None = Field(None, description="YouTube video IDs for engagement")
    engagement_type: str = Field(default="viewed", description="Type of engagement to track")

    @field_validator("engagement_type")
    @classmethod
    def validate_engagement_type(cls, v):
        valid_types = ["viewed", "liked", "subscribed", "shared", "commented"]
        if v not in valid_types:
            raise ValueError(f'Invalid engagement type. Must be one of: {", ".join(valid_types)}')
        return v


# Response Schemas

class YouTubeCampaignResponse(BaseModel):
    """YouTube campaign creation response."""

    campaign_id: UUID
    google_campaign_id: str
    status: str
    message: str


class YouTubeVideoMetrics(BaseModel):
    """Video performance metrics."""

    impressions: int
    video_views: int
    video_view_rate: float
    average_cpv: float
    video_quartile_25: float
    video_quartile_50: float
    video_quartile_75: float
    video_quartile_100: float
    clicks: int
    ctr: float
    conversions: float
    cost: float
    cost_per_conversion: float
    view_through_conversions: float


class YouTubePerformanceResponse(BaseModel):
    """YouTube campaign performance response."""

    campaign_id: str
    date_range: dict[str, datetime]
    total_metrics: YouTubeVideoMetrics
    daily_metrics: list[dict[str, Any]]
    performance_insights: list[dict[str, Any]]


class YouTubeAdGroupResponse(BaseModel):
    """YouTube ad group response."""

    ad_group_id: str
    ad_id: str
    creative_id: UUID
    status: str
    message: str


class YouTubeTargetingSummary(BaseModel):
    """Targeting configuration summary."""

    demographics: list[str]
    interests: list[str]
    placements: list[str]
    keywords: list[str]
    locations: list[str]


class YouTubeOptimizationRecommendation(BaseModel):
    """Optimization recommendation."""

    type: str
    priority: str
    issue: str
    recommendation: str
    expected_impact: str


class YouTubeOptimizationResponse(BaseModel):
    """Optimization analysis response."""

    status: str
    recommendations: list[YouTubeOptimizationRecommendation]
    performance_summary: dict[str, Any]
    applied_optimizations: list[dict[str, Any]] | None = None
    insights: list[dict[str, Any]] | None = None


class YouTubeVideoScriptResponse(BaseModel):
    """AI-generated video script response."""

    status: str
    script: dict[str, Any]
    message: str


class YouTubeBestPracticesResponse(BaseModel):
    """Video ad best practices response."""

    video_type: str
    best_practices: dict[str, Any]
    technical_specs: dict[str, Any]
