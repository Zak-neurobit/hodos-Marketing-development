"""Marketing Strategy and Campaign Agents Registry.

Registration for marketing strategy, brand foundation, campaign management,
and orchestration agents.
"""

from .types import AgentCategory, AgentCapability, AgentDict


def register_marketing_agents() -> AgentDict:
    """Register all marketing strategy and campaign agents."""
    agents: AgentDict = {}

    # BRAND STRATEGY AGENTS
    agents["brand_foundation"] = {
        "name": "Brand Foundation Specialist",
        "module": "brand_foundation_agent",
        "class": "BrandFoundationAgent",
        "category": AgentCategory.BRAND_STRATEGY,
        "capabilities": [
            AgentCapability.BRAND_FOUNDATION,
            AgentCapability.LUXURY_BRAND,
            AgentCapability.LAW_FIRM_MARKETING
        ],
        "description": "Establishes vision, mission, values, and brand voice",
        "priority": 1
    }

    # CAMPAIGN MANAGEMENT AGENTS
    agents["campaign_strategy"] = {
        "name": "Campaign Strategy Agent",
        "module": "campaign_strategy_agent",
        "class": "CampaignStrategyAgent",
        "category": AgentCategory.CAMPAIGN_MANAGEMENT,
        "capabilities": [AgentCapability.CAMPAIGN_ORCHESTRATION],
        "description": "Strategic campaign planning and execution",
        "priority": 2
    }

    agents["multi_platform_orchestrator"] = {
        "name": "Multi-Platform Campaign Orchestrator",
        "module": "multi_platform_orchestrator",
        "class": "MultiPlatformOrchestrator",
        "category": AgentCategory.CAMPAIGN_MANAGEMENT,
        "capabilities": [
            AgentCapability.MULTI_PLATFORM,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
            AgentCapability.BUDGET_OPTIMIZATION
        ],
        "description": "Orchestrates campaigns across all platforms",
        "priority": 1
    }

    # CREW COORDINATION AGENTS
    agents["marketing_crew"] = {
        "name": "Marketing Crew",
        "module": "marketing_crew",
        "class": "MarketingCrew",
        "category": AgentCategory.CAMPAIGN_MANAGEMENT,
        "capabilities": [
            AgentCapability.CAMPAIGN_ORCHESTRATION,
            AgentCapability.MULTI_PLATFORM
        ],
        "description": "Coordinated marketing team",
        "priority": 1
    }

    agents["marketing_crew_v2"] = {
        "name": "Marketing Crew V2",
        "module": "marketing_crew_v2",
        "class": "MarketingCrewV2",
        "category": AgentCategory.CAMPAIGN_MANAGEMENT,
        "capabilities": [
            AgentCapability.CAMPAIGN_ORCHESTRATION,
            AgentCapability.MULTI_PLATFORM
        ],
        "description": "Enhanced marketing crew with LangGraph",
        "priority": 1
    }

    # SYSTEM ORCHESTRATION AGENTS
    agents["autonomous_system"] = {
        "name": "Autonomous Marketing System",
        "module": "autonomous_marketing_system",
        "class": "AutonomousMarketingSystem",
        "category": AgentCategory.CAMPAIGN_MANAGEMENT,
        "capabilities": [
            AgentCapability.CAMPAIGN_ORCHESTRATION,
            AgentCapability.MULTI_PLATFORM,
            AgentCapability.BUDGET_OPTIMIZATION
        ],
        "description": "Fully autonomous marketing system",
        "priority": 1
    }

    # CONTENT CREATION AGENTS
    agents["content_generator"] = {
        "name": "Content Generator",
        "module": "content_generator_agent",
        "class": "ContentGeneratorAgent",
        "category": AgentCategory.CONTENT,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "AI content generation",
        "priority": 2
    }

    agents["copywriter"] = {
        "name": "Copywriter Agent",
        "module": "copywriter_agent",
        "class": "CopywriterAgent",
        "category": AgentCategory.CONTENT,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "Professional copywriting",
        "priority": 2
    }

    agents["blog_writer"] = {
        "name": "Blog Writer Agent",
        "module": "blog_writer_agent",
        "class": "BlogWriterAgent",
        "category": AgentCategory.CONTENT,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "Blog content creation",
        "priority": 3
    }

    agents["video_script"] = {
        "name": "Video Script Agent",
        "module": "video_script_agent",
        "class": "VideoScriptAgent",
        "category": AgentCategory.CONTENT,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "Video script writing",
        "priority": 3
    }

    agents["social_media_content"] = {
        "name": "Social Media Content Agent",
        "module": "social_media_content_agent",
        "class": "SocialMediaContentAgent",
        "category": AgentCategory.CONTENT,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "Social media content creation",
        "priority": 2
    }

    agents["email_copy"] = {
        "name": "Email Copy Agent",
        "module": "email_copy_agent",
        "class": "EmailCopyAgent",
        "category": AgentCategory.CONTENT,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "Email copywriting specialist",
        "priority": 2
    }

    return agents