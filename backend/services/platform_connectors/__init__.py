"""
Platform connectors for various advertising platforms
"""

from .base import PlatformConnector, AdAccount, Campaign, AdSet, Ad, AdCreative
from .facebook import FacebookConnector
from .google import GoogleConnector
from .tiktok import TikTokConnector
from .linkedin import LinkedInConnector

__all__ = [
    'PlatformConnector',
    'AdAccount',
    'Campaign',
    'AdSet',
    'Ad',
    'AdCreative',
    'FacebookConnector',
    'GoogleConnector',
    'TikTokConnector',
    'LinkedInConnector'
]