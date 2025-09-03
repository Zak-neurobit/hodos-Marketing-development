"""Automation and Workflow Agents Registry.

Registration for automation, workflow, and integration agents including
GoHighLevel, n8n, and other automation platforms.
"""

from .types import AgentCapability, AgentCategory, AgentDict


def register_automation_agents() -> AgentDict:
    """Register all automation and workflow agents."""
    agents: AgentDict = {}

    # GOHIGHLEVEL AUTOMATION
    agents["ghl_automation"] = {
        "name": "GoHighLevel Automation",
        "module": "ghl_automation_agent",
        "class": "GHLAutomationAgent",
        "category": AgentCategory.AUTOMATION,
        "capabilities": [AgentCapability.LAW_FIRM_MARKETING],
        "description": "GoHighLevel CRM automation",
        "priority": 2,
    }

    agents["ghl_email"] = {
        "name": "GoHighLevel Email Agent",
        "module": "ghl_email_agent",
        "class": "GHLEmailAgent",
        "category": AgentCategory.AUTOMATION,
        "capabilities": [AgentCapability.LAW_FIRM_MARKETING],
        "description": "GoHighLevel email automation",
        "priority": 3,
    }

    # WORKFLOW AUTOMATION
    agents["n8n_automation"] = {
        "name": "n8n Automation Agent",
        "module": "n8n_automation_agent",
        "class": "N8NAutomationAgent",
        "category": AgentCategory.AUTOMATION,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "n8n workflow automation",
        "priority": 3,
    }

    # BUDGET AND OPTIMIZATION AUTOMATION
    agents["enhanced_budget_optimizer"] = {
        "name": "Enhanced Budget Optimizer",
        "module": "enhanced_budget_optimizer",
        "class": "EnhancedBudgetOptimizer",
        "category": AgentCategory.OPTIMIZATION,
        "capabilities": [
            AgentCapability.BUDGET_OPTIMIZATION,
            AgentCapability.MULTI_PLATFORM,
        ],
        "description": "World-class budget optimization with ML",
        "priority": 1,
    }

    # SEO OPTIMIZATION AGENTS
    agents["seo_optimizer"] = {
        "name": "SEO Optimizer",
        "module": "seo_optimizer_agent",
        "class": "SEOOptimizerAgent",
        "category": AgentCategory.OPTIMIZATION,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "SEO optimization specialist",
        "priority": 2,
    }

    agents["local_seo"] = {
        "name": "Local SEO Agent",
        "module": "local_seo_agent",
        "class": "LocalSEOAgent",
        "category": AgentCategory.OPTIMIZATION,
        "capabilities": [AgentCapability.LAW_FIRM_MARKETING],
        "description": "Local SEO specialist",
        "priority": 2,
    }

    agents["keyword_research"] = {
        "name": "Keyword Research Agent",
        "module": "keyword_research_agent",
        "class": "KeywordResearchAgent",
        "category": AgentCategory.OPTIMIZATION,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "Keyword research and analysis",
        "priority": 3,
    }

    # RETARGETING AND OPTIMIZATION
    agents["retargeting_strategist"] = {
        "name": "Retargeting Strategist",
        "module": "retargeting_strategist_agent",
        "class": "RetargetingStrategistAgent",
        "category": AgentCategory.OPTIMIZATION,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Advanced retargeting strategies",
        "priority": 2,
    }

    return agents
