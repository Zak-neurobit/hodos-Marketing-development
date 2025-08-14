"""Platform connectors for various advertising platforms.
"""

# Import PlatformType from models
from models.platform_account import PlatformType

from .base import (
    Ad,
    AdAccount,
    AdCreative,
    AdSet,
    BidStrategy,
    Campaign,
    CampaignMetrics,
    CampaignObjective,
    CampaignStatus,
    PlatformConnector,
    TargetingSpec,
)
from .facebook import FacebookConnector
from .google import GoogleConnector
from .linkedin import LinkedInConnector
from .tiktok import TikTokConnector

__all__ = [
    "Ad",
    "AdAccount",
    "AdCreative",
    "AdSet",
    "BidStrategy",
    "Campaign",
    "CampaignMetrics",
    "CampaignObjective",
    "CampaignStatus",
    "FacebookConnector",
    "GoogleConnector",
    "LinkedInConnector",
    "PlatformConnector",
    "PlatformType",
    "TargetingSpec",
    "TikTokConnector",
]
