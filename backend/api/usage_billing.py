"""Usage-Based Billing API endpoints
Advanced metered billing and cost management.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from api.workspaces import get_current_workspace
from core.consolidated_rate_limiter import rate_limit
from core.database import get_db
from core.rbac import Permission, require_permission
from models import Workspace
from services.usage_billing_service import PricingTier, UsageType, usage_billing_service

router = APIRouter(prefix="/api/v1/billing/usage")


@router.post("/record")
@require_permission(Permission.MANAGE_BILLING)
@rate_limit(tier="premium")
async def record_usage(
    usage_type: UsageType,
    quantity: float = Query(..., gt=0),
    metadata: dict[str, Any] | None = None,
    idempotency_key: str | None = Query(None, description="Prevent duplicate records"),
    workspace: Workspace = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Record billable usage.

    Track usage of AI features, API calls, and other metered resources
    """
    try:
        result = await usage_billing_service.record_usage(
            workspace_id=str(workspace.id),
            usage_type=usage_type,
            quantity=Decimal(str(quantity)),
            metadata=metadata,
            idempotency_key=idempotency_key,
            db=db,
        )

        return {
            "status": "success",
            "data": result,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to record usage: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to record usage")


@router.get("/current")
@rate_limit(tier="standard")
async def get_current_usage(
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    usage_types: str | None = Query(None, description="Comma-separated usage types"),
    workspace: Workspace = Depends(get_current_workspace),
) -> dict[str, Any]:
    """Get current usage and costs.

    View detailed usage breakdown for the current billing period
    """
    # Parse usage types
    types_list = None
    if usage_types:
        try:
            types_list = [UsageType(t.strip()) for t in usage_types.split(",")]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid usage type")

    try:
        usage_data = await usage_billing_service.get_current_usage(
            workspace_id=str(workspace.id),
            start_date=start_date,
            end_date=end_date,
            usage_types=types_list,
        )

        return {
            "status": "success",
            "data": usage_data,
        }

    except Exception as e:
        logger.error(f"Failed to get usage: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get usage data")


@router.get("/forecast")
@rate_limit(tier="premium")
async def get_usage_forecast(
    forecast_days: int = Query(30, ge=1, le=365),
    workspace: Workspace = Depends(get_current_workspace),
) -> dict[str, Any]:
    """Forecast future usage and costs.

    AI-powered predictions based on historical usage patterns
    """
    try:
        forecast = await usage_billing_service.get_usage_forecast(
            workspace_id=str(workspace.id),
            forecast_days=forecast_days,
        )

        return {
            "status": "success",
            "data": forecast,
        }

    except Exception as e:
        logger.error(f"Failed to generate forecast: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to generate forecast")


@router.post("/alerts")
@rate_limit(tier="premium")
async def set_usage_alerts(
    alerts: list[dict[str, Any]] = Body(..., description="Alert configurations"),
    workspace: Workspace = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Configure usage-based alerts.

    Set up notifications for cost thresholds, usage limits, and anomalies

    Alert types:
    - cost_threshold: Trigger when costs exceed amount
    - usage_threshold: Trigger when usage exceeds limit
    - anomaly: Trigger on unusual usage patterns

    Actions:
    - email: Send email notification
    - webhook: Call webhook URL
    - api_limit: Apply API rate limiting
    """
    try:
        result = await usage_billing_service.set_usage_alerts(
            workspace_id=str(workspace.id),
            alerts=alerts,
            db=db,
        )

        return {
            "status": "success",
            "data": result,
        }

    except Exception as e:
        logger.error(f"Failed to set alerts: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to set alerts")


@router.get("/alerts")
@rate_limit(tier="standard")
async def get_usage_alerts(
    workspace: Workspace = Depends(get_current_workspace),
) -> dict[str, Any]:
    """Get configured usage alerts.

    View all active alerts and their status
    """
    try:
        from core.cache import cache_service

        alerts = await cache_service.get(f"usage:alerts:{workspace.id}")

        return {
            "status": "success",
            "data": {
                "workspace_id": str(workspace.id),
                "alerts": alerts or [],
                "monitoring_active": bool(alerts),
            },
        }

    except Exception as e:
        logger.error(f"Failed to get alerts: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get alerts")


@router.get("/optimize")
@rate_limit(tier="premium")
async def get_cost_optimizations(
    target_reduction: float | None = Query(
        None,
        ge=0,
        le=1,
        description="Target reduction percentage (0-1)",
    ),
    workspace: Workspace = Depends(get_current_workspace),
) -> dict[str, Any]:
    """Get AI-powered cost optimization recommendations.

    Receive personalized suggestions to reduce usage costs
    """
    try:
        optimizations = await usage_billing_service.optimize_usage_costs(
            workspace_id=str(workspace.id),
            target_reduction=target_reduction,
        )

        return {
            "status": "success",
            "data": optimizations,
        }

    except Exception as e:
        logger.error(f"Failed to get optimizations: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get optimizations")


@router.post("/optimize/auto")
@rate_limit(tier="premium")
async def enable_auto_optimization(
    rules: list[dict[str, Any]] = Body(..., description="Auto-optimization rules"),
    workspace: Workspace = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Enable automatic cost optimization.

    Set up rules for automatic usage throttling and scaling

    Rule types:
    - usage_limit: Limit usage of specific resource
    - cost_limit: Limit daily/weekly/monthly costs
    - auto_scale: Automatically scale resources based on usage
    """
    try:
        result = await usage_billing_service.enable_auto_optimization(
            workspace_id=str(workspace.id),
            optimization_rules=rules,
            db=db,
        )

        return {
            "status": "success",
            "data": result,
        }

    except Exception as e:
        logger.error(f"Failed to enable auto-optimization: {e!s}")
        raise HTTPException(
            status_code=500,
            detail="Failed to enable auto-optimization",
        )


@router.get("/insights")
@rate_limit(tier="premium")
async def get_usage_insights(
    insight_types: str | None = Query(
        None,
        description="Comma-separated insight types",
    ),
    workspace: Workspace = Depends(get_current_workspace),
) -> dict[str, Any]:
    """Get AI-powered usage insights.

    Understand usage patterns, cost drivers, and optimization opportunities

    Insight types:
    - usage_patterns: Analyze usage trends
    - cost_drivers: Identify primary cost contributors
    - anomalies: Detect unusual usage
    - optimization_opportunities: Find savings potential
    - growth_trends: Project future growth
    """
    # Parse insight types
    types_list = None
    if insight_types:
        types_list = [t.strip() for t in insight_types.split(",")]

    try:
        insights = await usage_billing_service.get_usage_insights(
            workspace_id=str(workspace.id),
            insight_types=types_list,
        )

        return {
            "status": "success",
            "data": insights,
        }

    except Exception as e:
        logger.error(f"Failed to get insights: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get insights")


@router.get("/pricing")
@rate_limit(tier="standard")
async def get_usage_pricing() -> dict[str, Any]:
    """Get current usage-based pricing.

    View pricing tiers and rates for all usage types
    """
    pricing_info = {}

    for usage_type in UsageType:
        if usage_type in usage_billing_service.base_prices:
            pricing = usage_billing_service.base_prices[usage_type]

            pricing_info[usage_type.value] = {
                "unit": pricing["unit"],
                "tiers": {
                    tier.value: {
                        "price_cents": price,
                        "price_formatted": f"${price / 100:.4f}",
                        "range": {
                            PricingTier.TIER_1.value: "0-1,000",
                            PricingTier.TIER_2.value: "1,001-10,000",
                            PricingTier.TIER_3.value: "10,001-100,000",
                            PricingTier.TIER_4.value: "100,001+",
                        }[tier.value],
                    }
                    for tier, price in pricing["tiers"].items()
                },
                "free_tier": usage_billing_service.free_tier_allowances.get(
                    usage_type,
                    0,
                ),
            }

    return {
        "status": "success",
        "data": {
            "pricing": pricing_info,
            "volume_discounts": "Automatic tier-based discounts apply",
            "billing_period": "Monthly",
            "currency": "USD",
        },
    }


@router.get("/history")
@rate_limit(tier="premium")
async def get_usage_history(
    start_date: datetime = Query(..., description="History start date"),
    end_date: datetime = Query(..., description="History end date"),
    usage_type: UsageType | None = None,
    granularity: str = Query("daily", pattern="^(hourly|daily|weekly|monthly)$"),
    workspace: Workspace = Depends(get_current_workspace),
) -> dict[str, Any]:
    """Get historical usage data.

    View usage trends over time with customizable granularity
    """
    try:
        # This would query time-series data in production
        history_data = {
            "workspace_id": str(workspace.id),
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
                "granularity": granularity,
            },
            "data_points": [],
            "summary": {
                "total_usage": 0,
                "total_cost_cents": 0,
                "average_daily_cost": 0,
            },
        }

        return {
            "status": "success",
            "data": history_data,
        }

    except Exception as e:
        logger.error(f"Failed to get history: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get usage history")


@router.post("/export")
@rate_limit(tier="premium")
async def export_usage_data(
    start_date: datetime,
    end_date: datetime,
    format: str = Query("csv", pattern="^(csv|json|xlsx)$"),
    include_details: bool = Query(True),
    workspace: Workspace = Depends(get_current_workspace),
) -> dict[str, Any]:
    """Export usage data.

    Download detailed usage reports in various formats
    """
    try:
        # Generate export
        export_id = str(uuid.uuid4())

        # In production, this would generate actual file
        export_data = {
            "export_id": export_id,
            "status": "generating",
            "format": format,
            "download_url": f"/api/v1/billing/usage/export/{export_id}/download",
            "expires_at": (datetime.now(UTC) + timedelta(hours=24)).isoformat(),
        }

        return {
            "status": "success",
            "data": export_data,
        }

    except Exception as e:
        logger.error(f"Failed to export data: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to export usage data")


@router.get("/comparison")
@rate_limit(tier="premium")
async def compare_usage_periods(
    period1_start: datetime,
    period1_end: datetime,
    period2_start: datetime,
    period2_end: datetime,
    workspace: Workspace = Depends(get_current_workspace),
) -> dict[str, Any]:
    """Compare usage between two periods.

    Analyze usage changes and cost variations
    """
    try:
        # Get usage for both periods
        period1_usage = await usage_billing_service.get_current_usage(
            workspace_id=str(workspace.id),
            start_date=period1_start,
            end_date=period1_end,
        )

        period2_usage = await usage_billing_service.get_current_usage(
            workspace_id=str(workspace.id),
            start_date=period2_start,
            end_date=period2_end,
        )

        # Calculate differences
        comparison = {
            "period1": {
                "start": period1_start.isoformat(),
                "end": period1_end.isoformat(),
                "total_cost": period1_usage["total_cost"],
            },
            "period2": {
                "start": period2_start.isoformat(),
                "end": period2_end.isoformat(),
                "total_cost": period2_usage["total_cost"],
            },
            "changes": {},
            "cost_change": {
                "absolute": period2_usage["total_cost"]["cents"]
                - period1_usage["total_cost"]["cents"],
                "percentage": (
                    (
                        period2_usage["total_cost"]["cents"]
                        - period1_usage["total_cost"]["cents"]
                    )
                    / period1_usage["total_cost"]["cents"]
                    * 100
                )
                if period1_usage["total_cost"]["cents"] > 0
                else 0,
            },
        }

        # Compare by usage type
        for usage_type in UsageType:
            type_str = usage_type.value
            p1_data = period1_usage["usage_by_type"].get(
                type_str,
                {"quantity": 0, "cost_cents": 0},
            )
            p2_data = period2_usage["usage_by_type"].get(
                type_str, {"quantity": 0, "cost_cents": 0}
            )

            if p1_data["quantity"] > 0 or p2_data["quantity"] > 0:
                comparison["changes"][type_str] = {
                    "quantity_change": p2_data["quantity"] - p1_data["quantity"],
                    "cost_change_cents": p2_data["cost_cents"] - p1_data["cost_cents"],
                    "percentage_change": (
                        (p2_data["quantity"] - p1_data["quantity"])
                        / p1_data["quantity"]
                        * 100
                    )
                    if p1_data["quantity"] > 0
                    else 100,
                }

        return {
            "status": "success",
            "data": comparison,
        }

    except Exception as e:
        logger.error(f"Failed to compare periods: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to compare usage periods")


@router.get("/recommendations")
@rate_limit(tier="premium")
async def get_plan_recommendations(
    workspace: Workspace = Depends(get_current_workspace),
) -> dict[str, Any]:
    """Get personalized plan recommendations.

    Based on your usage patterns, get suggestions for optimal billing plans
    """
    try:
        # Get current usage patterns
        current_usage = await usage_billing_service.get_current_usage(
            workspace_id=str(workspace.id),
        )

        # Get forecast
        forecast = await usage_billing_service.get_usage_forecast(
            workspace_id=str(workspace.id),
            forecast_days=30,
        )

        # Generate recommendations
        recommendations = []

        # Check if usage-based is more cost-effective
        monthly_cost = current_usage["total_cost"]["cents"]

        if monthly_cost < 10000:  # Less than $100
            recommendations.append(
                {
                    "plan": "pay-as-you-go",
                    "reason": "Low usage makes pay-as-you-go most cost-effective",
                    "estimated_savings": "No commitment required",
                    "confidence": 0.9,
                },
            )
        elif monthly_cost > 50000:  # More than $500
            recommendations.append(
                {
                    "plan": "enterprise",
                    "reason": "High usage qualifies for volume discounts",
                    "estimated_savings": "Up to 40% with enterprise agreement",
                    "confidence": 0.85,
                },
            )

        # Check for specific usage patterns
        if "ai_content_generation" in current_usage["usage_by_type"]:
            ai_usage = current_usage["usage_by_type"]["ai_content_generation"][
                "quantity"
            ]
            if ai_usage > 5000:
                recommendations.append(
                    {
                        "plan": "ai-unlimited",
                        "reason": "High AI usage would benefit from unlimited plan",
                        "estimated_savings": f"${(monthly_cost * 0.3) / 100:.2f}/month",
                        "confidence": 0.8,
                    },
                )

        return {
            "status": "success",
            "data": {
                "current_monthly_cost": current_usage["total_cost"],
                "forecasted_cost": forecast["total_forecasted_cost"],
                "recommendations": recommendations,
                "contact_sales": monthly_cost > 100000,  # $1000+
            },
        }

    except Exception as e:
        logger.error(f"Failed to get recommendations: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get recommendations")


# Import uuid for export endpoint
import uuid
