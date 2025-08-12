"""
Platform connectors for various advertising platforms
"""

from .base import (
    PlatformConnector, AdAccount, Campaign, AdSet, Ad, AdCreative,
    CampaignStatus, CampaignObjective, BidStrategy, TargetingSpec,
    CampaignMetrics
)
from .facebook import FacebookConnector
from .google import GoogleConnector
from .tiktok import TikTokConnector
from .linkedin import LinkedInConnector

# Import PlatformType from models
from models.platform_account import PlatformType

__all__ = [
    'PlatformConnector',
    'AdAccount',
    'Campaign',
    'AdSet',
    'Ad',
    'AdCreative',
    'CampaignStatus',
    'CampaignObjective',
    'BidStrategy',
    'TargetingSpec',
    'CampaignMetrics',
    'PlatformType',
    'FacebookConnector',
    'GoogleConnector',
    'TikTokConnector',
    'LinkedInConnector'
]