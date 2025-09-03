"""Platform-Specific Agents Registry.

Registration for platform-specific advertising and marketing agents
including Google Ads, Facebook, LinkedIn, TikTok, YouTube, and other platforms.
"""

from .types import AgentCategory, AgentCapability, AgentDict


def register_platform_agents() -> AgentDict:
    """Register all platform-specific agents."""
    agents: AgentDict = {}

    # GOOGLE ADS
    agents["google_ads"] = {
        "name": "Google Ads Specialist",
        "module": "google_ads_agent",
        "class": "GoogleAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Google Ads campaign management",
        "priority": 2
    }

    # FACEBOOK/META PLATFORMS
    agents["facebook_ads"] = {
        "name": "Facebook Ads Specialist",
        "module": "facebook_ads_agent",
        "class": "FacebookAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Facebook & Instagram advertising",
        "priority": 2
    }

    agents["instagram_ads"] = {
        "name": "Instagram Ads Specialist",
        "module": "instagram_ads_agent",
        "class": "InstagramAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Instagram advertising",
        "priority": 2
    }

    # LINKEDIN
    agents["linkedin_ads"] = {
        "name": "LinkedIn Ads Specialist",
        "module": "linkedin_ads_agent",
        "class": "LinkedInAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "LinkedIn B2B marketing",
        "priority": 2
    }

    # VIDEO PLATFORMS
    agents["tiktok_ads"] = {
        "name": "TikTok Ads Specialist",
        "module": "tiktok_ads_agent",
        "class": "TikTokAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "TikTok advertising campaigns",
        "priority": 2
    }

    agents["youtube_ads"] = {
        "name": "YouTube Ads Specialist",
        "module": "youtube_ads_agent",
        "class": "YouTubeAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "YouTube video advertising",
        "priority": 2
    }

    # SOCIAL MEDIA PLATFORMS
    agents["twitter_ads"] = {
        "name": "Twitter Ads Specialist",
        "module": "twitter_ads_agent",
        "class": "TwitterAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Twitter/X advertising",
        "priority": 3
    }

    agents["pinterest_ads"] = {
        "name": "Pinterest Ads Specialist",
        "module": "pinterest_ads_agent",
        "class": "PinterestAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Pinterest advertising",
        "priority": 3
    }

    # EMAIL AND SMS PLATFORMS
    agents["email_marketing"] = {
        "name": "Email Marketing Agent",
        "module": "email_marketing_agent",
        "class": "EmailMarketingAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Email campaign management",
        "priority": 2
    }

    agents["sms_marketing"] = {
        "name": "SMS Marketing Agent",
        "module": "sms_marketing_agent",
        "class": "SMSMarketingAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "SMS campaign management",
        "priority": 3
    }

    return agents