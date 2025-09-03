"""Base classes and shared utilities for affiliate marketing modules."""

import json
import logging
import statistics
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

# Try to import optional dependencies, use fallbacks if not available
try:
    from loguru import logger
except ImportError:
    import logging

    logger = logging.getLogger(__name__)

try:
    from sqlalchemy import and_, desc, func, or_
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import selectinload

    SQLALCHEMY_AVAILABLE = True
except ImportError:
    AsyncSession = None
    SQLALCHEMY_AVAILABLE = False

# Try to import langchain components, fall back to simple implementation
try:
    from langchain_core.messages import AIMessage, HumanMessage
    from langchain_core.tools import tool

    from core.langgraph_base import AgentState, BaseAgent, MarketingAgent

    LANGCHAIN_AVAILABLE = True
except ImportError:
    from core.simple_base import BaseAgent

    MarketingAgent = BaseAgent
    LANGCHAIN_AVAILABLE = False

    # Create a simple tool decorator if langchain not available
    def tool(func):
        return func

    # Create simple message classes if langchain not available
    class AIMessage:
        def __init__(self, content: str):
            self.content = content

    class HumanMessage:
        def __init__(self, content: str):
            self.content = content


# Try to import optional services
try:
    from core.config import settings
except ImportError:
    settings = None

try:
    from core.ai_service import AIService
except ImportError:
    AIService = None

try:
    from core.database import get_db
except ImportError:
    get_db = None

# Try to import models
try:
    from models.campaign import Campaign, CampaignStatus, Platform
except ImportError:
    Campaign = None
    Platform = None
    CampaignStatus = None

try:
    from models.user import User
    from models.workspace import Workspace
except ImportError:
    User = None
    Workspace = None

# Try to import pydantic
try:
    from pydantic import BaseModel, Field, validator
except ImportError:
    BaseModel = object

    def Field(default=None, **kwargs):
        return default

    def validator(*args, **kwargs):
        def decorator(func):
            return func

        return decorator


# Try to import optional services
try:
    import numpy as np

    NUMPY_AVAILABLE = True
except ImportError:
    np = None
    NUMPY_AVAILABLE = False

try:
    import stripe

    STRIPE_AVAILABLE = True
except ImportError:
    stripe = None
    STRIPE_AVAILABLE = False

try:
    import httpx

    HTTPX_AVAILABLE = True
except ImportError:
    httpx = None
    HTTPX_AVAILABLE = False


class AffiliateType(Enum):
    """Enum for different types of affiliates."""

    INFLUENCER = "influencer"
    CONTENT_CREATOR = "content_creator"
    COUPON_SITE = "coupon_site"
    LOYALTY_PROGRAM = "loyalty_program"
    REVIEW_SITE = "review_site"
    COMPARISON_SITE = "comparison_site"
    CASHBACK_SITE = "cashback_site"
    EMAIL_MARKETER = "email_marketer"
    PPC_AFFILIATE = "ppc_affiliate"
    MOBILE_APP = "mobile_app"


class CommissionStructure(Enum):
    """Enum for commission structure types."""

    PERCENTAGE = "percentage"
    FIXED_AMOUNT = "fixed_amount"
    TIERED = "tiered"
    PERFORMANCE_BASED = "performance_based"
    HYBRID = "hybrid"
    REVENUE_SHARE = "revenue_share"


class ProgramTier(Enum):
    """Enum for program tiers."""

    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"
    PLATINUM = "platinum"
    DIAMOND = "diamond"


class AffiliateBaseAgent(MarketingAgent):
    """Base class for all affiliate marketing agents with shared functionality."""

    def __init__(self, db: AsyncSession, **kwargs):
        super().__init__(db=db, **kwargs)
        self.db = db

    def _create_final_response(self, context: dict, results: Dict) -> AIMessage:
        """Create a comprehensive response with context and results."""
        try:
            response_content = {
                "status": "success",
                "context": context,
                "results": results,
                "timestamp": datetime.now(UTC).isoformat(),
                "agent_type": "affiliate_marketing",
            }

            # Create formatted summary
            summary_parts = []
            if results.get("program_architecture"):
                summary_parts.append("✅ Affiliate Program Architecture Designed")
            if results.get("recruitment_strategy"):
                summary_parts.append("✅ Affiliate Recruitment Strategy Created")
            if results.get("tracking_system"):
                summary_parts.append("✅ Sales Tracking System Configured")
            if results.get("commission_calculations"):
                summary_parts.append("✅ Commission Calculations Completed")
            if results.get("optimization_strategy"):
                summary_parts.append("✅ Performance Optimization Strategy Developed")

            if not summary_parts:
                summary_parts = ["✅ Affiliate Marketing Analysis Completed"]

            formatted_response = f"""
**Affiliate Marketing Expert Analysis Complete**

{chr(10).join(summary_parts)}

**Key Recommendations:**
{self._format_recommendations(results)}

**Implementation Priority:**
{self._format_implementation_steps(results)}

**Expected Outcomes:**
{self._format_expected_outcomes(results)}

**Next Steps:**
{self._format_next_steps(results)}
"""

            return AIMessage(content=formatted_response)

        except Exception as e:
            logger.error(f"Error creating response: {e!s}")
            return AIMessage(
                content=f"Analysis completed with some formatting issues: {str(e)}"
            )

    def _format_recommendations(self, results: dict) -> str:
        """Format key recommendations from results."""
        recommendations = []

        if results.get("program_architecture", {}).get("commission_framework"):
            commission_data = results["program_architecture"]["commission_framework"]
            if commission_data.get("optimal_rates"):
                recommendations.append(
                    f"• Implement {commission_data['optimal_rates']} commission structure",
                )

        if results.get("recruitment_strategy", {}).get("sourcing_channels"):
            channels = results["recruitment_strategy"]["sourcing_channels"]
            top_channels = [ch["channel"] for ch in channels[:2]]
            if top_channels:
                recommendations.append(
                    f"• Focus recruitment on {', '.join(top_channels)}",
                )

        if results.get("optimization_strategy", {}).get("improvement_strategies"):
            opt_data = results["optimization_strategy"]["improvement_strategies"]
            if opt_data.get("top_performers"):
                recommendations.append("• Accelerate top performer programs")

        return (
            "\n".join(recommendations)
            if recommendations
            else "• Review detailed analysis for specific recommendations"
        )

    def _format_implementation_steps(self, results: dict) -> str:
        """Format implementation steps from results."""
        steps = []

        if results.get("program_architecture"):
            steps.append("1. Set up program architecture and tracking")
        if results.get("recruitment_strategy"):
            steps.append("2. Launch affiliate recruitment campaigns")
        if results.get("optimization_strategy"):
            steps.append("3. Implement performance optimization systems")

        return (
            "\n".join(steps) if steps else "1. Review analysis and plan implementation"
        )

    def _format_expected_outcomes(self, results: dict) -> str:
        """Format expected outcomes from results."""
        outcomes = []

        if (
            results.get("program_architecture", {})
            .get("program_structure", {})
            .get("projected_performance")
        ):
            perf = results["program_architecture"]["program_structure"][
                "projected_performance"
            ]
            if perf.get("revenue_potential"):
                outcomes.append(f"• Revenue potential: {perf['revenue_potential']}")

        if results.get("recruitment_strategy", {}).get("recruitment_projections"):
            proj = results["recruitment_strategy"]["recruitment_projections"]
            if proj.get("expected_affiliates"):
                outcomes.append(f"• Expected affiliates: {proj['expected_affiliates']}")

        return (
            "\n".join(outcomes)
            if outcomes
            else "• Improved affiliate program performance"
        )

    def _format_next_steps(self, results: dict) -> str:
        """Format next steps from results."""
        next_steps = [
            "• Review and approve program configuration",
            "• Begin affiliate recruitment process",
            "• Set up tracking and attribution systems",
            "• Monitor performance and optimize continuously",
        ]
        return "\n".join(next_steps)


def validate_json_input(
    input_str: str, required_fields: list[str] = None
) -> Dict[str, Any]:
    """Validate and parse JSON input with required fields check."""
    try:
        data = json.loads(input_str)

        if required_fields:
            missing_fields = [field for field in required_fields if field not in data]
            if missing_fields:
                raise ValueError(f"Missing required fields: {missing_fields}")

        return data
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON format: {e!s}")
    except Exception as e:
        raise ValueError(f"Input validation error: {str(e)}")


def safe_calculate_percentage(
    value: float,
    total: float,
    default: float = 0.0,
) -> float:
    """Safely calculate percentage with division by zero protection."""
    try:
        if total == 0:
            return default
        return round((value / total) * 100, 2)
    except (TypeError, ValueError, ZeroDivisionError):
        return default


def format_currency(amount: float, currency: str = "USD") -> str:
    """Format currency amount with proper symbol."""
    try:
        if currency.upper() == "USD":
            return f"${amount:,.2f}"
        else:
            return f"{amount:,.2f} {currency}"
    except (TypeError, ValueError):
        return f"{amount} {currency}"


def calculate_commission_amount(
    sale_amount: float,
    commission_rate: float,
    commission_type: str = "percentage",
) -> float:
    """Calculate commission amount based on type and rate."""
    try:
        if commission_type == "percentage":
            return (sale_amount * commission_rate) / 100
        elif commission_type == "fixed_amount":
            return commission_rate
        else:
            return 0.0
    except (TypeError, ValueError):
        return 0.0


def get_performance_grade(performance_score: float) -> str:
    """Get performance grade based on score (0-100)."""
    if performance_score >= 90:
        return "A+"
    elif performance_score >= 80:
        return "A"
    elif performance_score >= 70:
        return "B"
    elif performance_score >= 60:
        return "C"
    elif performance_score >= 50:
        return "D"
    else:
        return "F"
