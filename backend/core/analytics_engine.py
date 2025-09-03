"""Analytics Engine for HODOS Marketing Dashboard.

Provides comprehensive campaign performance analytics, ROI calculations,
conversion funnel analysis, and predictive insights.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.cache import cache


class MetricSummary(BaseModel):
    """Summary of key performance metrics."""

    impressions: int = 0
    clicks: int = 0
    conversions: int = 0
    spend: float = 0.0
    revenue: float = 0.0
    ctr: float = 0.0  # Click-through rate
    cpc: float = 0.0  # Cost per click
    cpa: float = 0.0  # Cost per acquisition
    roas: float = 0.0  # Return on ad spend
    roi: float = 0.0  # Return on investment
    conversion_rate: float = 0.0


class FunnelStage(BaseModel):
    """Conversion funnel stage data."""

    stage: str
    users: int
    conversion_rate: float
    drop_off_rate: float


class CohortData(BaseModel):
    """Cohort analysis data point."""

    cohort_period: str
    period_number: int
    users: int
    retention_rate: float
    revenue: float
    ltv: float  # Lifetime value


class PredictiveMetrics(BaseModel):
    """Predictive analytics results."""

    forecast_period: str
    predicted_impressions: int
    predicted_clicks: int
    predicted_conversions: int
    predicted_spend: float
    predicted_revenue: float
    confidence_interval: dict[str, float]
    trend: str  # 'increasing', 'decreasing', 'stable'


class AnalyticsEngine:
    """Core analytics engine for marketing metrics and insights."""

    def __init__(self):
        self.default_conversion_value = 150.0  # Default conversion value
        self.cache_ttl = 300  # 5 minutes cache

    async def calculate_campaign_metrics(
        self,
        campaign_id: str,
        start_date: datetime,
        end_date: datetime,
        db: AsyncSession,
    ) -> MetricSummary:
        """Calculate comprehensive campaign metrics."""
        cache_key = (
            f"campaign_metrics:{campaign_id}:{start_date.date()}:{end_date.date()}"
        )

        async def compute_metrics():
            # This would query actual campaign data from database
            # For now, we'll simulate with sample data
            metrics = await self._fetch_campaign_data(
                campaign_id,
                start_date,
                end_date,
                db,
            )

            return self._calculate_derived_metrics(metrics)

        return await cache.get_or_set(
            cache_key,
            compute_metrics,
            ttl=self.cache_ttl,
        )

    async def calculate_workspace_metrics(
        self,
        workspace_id: str,
        start_date: datetime,
        end_date: datetime,
        db: AsyncSession,
    ) -> MetricSummary:
        """Calculate aggregated workspace metrics."""
        cache_key = (
            f"workspace_metrics:{workspace_id}:{start_date.date()}:{end_date.date()}"
        )

        async def compute_metrics():
            # Get all campaigns for workspace
            campaign_ids = await self._get_workspace_campaigns(workspace_id, db)

            # Aggregate metrics across all campaigns
            total_metrics = MetricSummary()
            for campaign_id in campaign_ids:
                campaign_metrics = await self.calculate_campaign_metrics(
                    campaign_id,
                    start_date,
                    end_date,
                    db,
                )

                total_metrics.impressions += campaign_metrics.impressions
                total_metrics.clicks += campaign_metrics.clicks
                total_metrics.conversions += campaign_metrics.conversions
                total_metrics.spend += campaign_metrics.spend
                total_metrics.revenue += campaign_metrics.revenue

            # Recalculate derived metrics
            return self._calculate_derived_metrics(total_metrics)

        return await cache.get_or_set(
            cache_key,
            compute_metrics,
            ttl=self.cache_ttl,
        )

    def _calculate_derived_metrics(self, metrics: MetricSummary) -> MetricSummary:
        """Calculate derived metrics from base metrics."""
        # Click-through rate
        metrics.ctr = (
            (metrics.clicks / metrics.impressions * 100)
            if metrics.impressions > 0
            else 0.0
        )

        # Cost per click
        metrics.cpc = metrics.spend / metrics.clicks if metrics.clicks > 0 else 0.0

        # Cost per acquisition
        metrics.cpa = (
            metrics.spend / metrics.conversions if metrics.conversions > 0 else 0.0
        )

        # Conversion rate
        metrics.conversion_rate = (
            (metrics.conversions / metrics.clicks * 100) if metrics.clicks > 0 else 0.0
        )

        # Return on ad spend
        metrics.roas = metrics.revenue / metrics.spend if metrics.spend > 0 else 0.0

        # Return on investment
        profit = metrics.revenue - metrics.spend
        metrics.roi = (profit / metrics.spend * 100) if metrics.spend > 0 else 0.0

        # Round all float values
        for field_name, field_value in metrics.model_dump().items():
            if isinstance(field_value, float):
                setattr(metrics, field_name, round(field_value, 2))

        return metrics

    async def analyze_conversion_funnel(
        self,
        workspace_id: str,
        start_date: datetime,
        end_date: datetime,
        db: AsyncSession,
    ) -> list[FunnelStage]:
        """Analyze conversion funnel performance."""
        cache_key = (
            f"funnel_analysis:{workspace_id}:{start_date.date()}:{end_date.date()}"
        )

        async def compute_funnel():
            # Simulate funnel data - in production, this would query real data
            funnel_data = await self._fetch_funnel_data(
                workspace_id,
                start_date,
                end_date,
                db,
            )

            stages = []
            previous_users = None

            for stage_name, users in funnel_data.items():
                if previous_users is not None:
                    conversion_rate = (
                        (users / previous_users * 100) if previous_users > 0 else 0
                    )
                    drop_off_rate = 100 - conversion_rate
                else:
                    conversion_rate = 100.0  # First stage
                    drop_off_rate = 0.0

                stages.append(
                    FunnelStage(
                        stage=stage_name,
                        users=users,
                        conversion_rate=round(conversion_rate, 2),
                        drop_off_rate=round(drop_off_rate, 2),
                    ),
                )

                previous_users = users

            return stages

        return await cache.get_or_set(
            cache_key,
            compute_funnel,
            ttl=self.cache_ttl,
        )

    async def calculate_customer_ltv(
        self,
        workspace_id: str,
        cohort_period: str,
        db: AsyncSession,
    ) -> list[CohortData]:
        """Calculate customer lifetime value by cohort."""
        cache_key = f"ltv_analysis:{workspace_id}:{cohort_period}"

        async def compute_ltv():
            # Simulate cohort data - in production, this would analyze real customer data
            cohorts = []

            # Generate sample cohort data
            base_users = 1000
            base_revenue = 5000.0

            for period in range(12):  # 12 months of data
                retention_rate = max(100 - (period * 8), 20)  # Declining retention
                users = int(base_users * (retention_rate / 100))
                revenue = base_revenue * (retention_rate / 100) * (1 + period * 0.1)
                ltv = revenue / max(users, 1)

                cohorts.append(
                    CohortData(
                        cohort_period=cohort_period,
                        period_number=period + 1,
                        users=users,
                        retention_rate=round(retention_rate, 2),
                        revenue=round(revenue, 2),
                        ltv=round(ltv, 2),
                    ),
                )

            return cohorts

        return await cache.get_or_set(
            cache_key,
            compute_ltv,
            ttl=3600,  # Cache for 1 hour
        )

    async def generate_predictive_metrics(
        self,
        campaign_id: str,
        forecast_days: int,
        db: AsyncSession,
    ) -> PredictiveMetrics:
        """Generate predictive analytics for campaign performance."""
        cache_key = f"predictive_metrics:{campaign_id}:{forecast_days}"

        async def compute_predictions():
            # Get historical data for trend analysis
            end_date = datetime.now(UTC)
            start_date = end_date - timedelta(days=30)  # 30 days of history

            historical_metrics = await self.calculate_campaign_metrics(
                campaign_id,
                start_date,
                end_date,
                db,
            )

            # Simple trend analysis (in production, use more sophisticated ML models)
            growth_rate = 0.05  # 5% growth rate assumption
            confidence = 0.85

            # Calculate predictions
            predicted_impressions = int(
                historical_metrics.impressions * (1 + growth_rate),
            )
            predicted_clicks = int(historical_metrics.clicks * (1 + growth_rate))
            predicted_conversions = int(
                historical_metrics.conversions * (1 + growth_rate),
            )
            predicted_spend = historical_metrics.spend * (1 + growth_rate)
            predicted_revenue = historical_metrics.revenue * (1 + growth_rate)

            # Determine trend
            if growth_rate > 0.02:
                trend = "increasing"
            elif growth_rate < -0.02:
                trend = "decreasing"
            else:
                trend = "stable"

            return PredictiveMetrics(
                forecast_period=f"{forecast_days}d",
                predicted_impressions=predicted_impressions,
                predicted_clicks=predicted_clicks,
                predicted_conversions=predicted_conversions,
                predicted_spend=round(predicted_spend, 2),
                predicted_revenue=round(predicted_revenue, 2),
                confidence_interval={
                    "lower": round(confidence - 0.1, 2),
                    "upper": round(confidence + 0.1, 2),
                },
                trend=trend,
            )

        return await cache.get_or_set(
            cache_key,
            compute_predictions,
            ttl=1800,  # Cache for 30 minutes
        )

    async def calculate_attribution_metrics(
        self,
        workspace_id: str,
        attribution_model: str,
        start_date: datetime,
        end_date: datetime,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Calculate attribution metrics using specified model."""
        cache_key = f"attribution:{workspace_id}:{attribution_model}:{start_date.date()}:{end_date.date()}"

        async def compute_attribution():
            # Get touchpoint data
            touchpoints = await self._fetch_touchpoint_data(
                workspace_id,
                start_date,
                end_date,
                db,
            )

            if attribution_model == "first_touch":
                return self._calculate_first_touch_attribution(touchpoints)
            elif attribution_model == "last_touch":
                return self._calculate_last_touch_attribution(touchpoints)
            elif attribution_model == "linear":
                return self._calculate_linear_attribution(touchpoints)
            elif attribution_model == "time_decay":
                return self._calculate_time_decay_attribution(touchpoints)
            else:
                return self._calculate_position_based_attribution(touchpoints)

        return await cache.get_or_set(
            cache_key,
            compute_attribution,
            ttl=self.cache_ttl,
        )

    async def detect_performance_anomalies(
        self,
        workspace_id: str,
        metric_type: str,
        lookback_days: int,
        db: AsyncSession,
    ) -> list[dict[str, Any]]:
        """Detect performance anomalies using statistical analysis."""
        # Get historical data
        end_date = datetime.now(UTC)
        start_date = end_date - timedelta(days=lookback_days)

        metrics_history = await self._fetch_daily_metrics(
            workspace_id,
            metric_type,
            start_date,
            end_date,
            db,
        )

        if len(metrics_history) < 7:  # Need at least a week of data
            return []

        # Calculate statistical thresholds
        values = [m["value"] for m in metrics_history]
        mean_value = np.mean(values)
        std_value = np.std(values)
        upper_threshold = mean_value + (2 * std_value)
        lower_threshold = mean_value - (2 * std_value)

        # Detect anomalies
        anomalies = []
        for metric in metrics_history[-7:]:  # Check last week
            value = metric["value"]
            if value > upper_threshold or value < lower_threshold:
                severity = (
                    "high" if abs(value - mean_value) > (3 * std_value) else "medium"
                )

                anomalies.append(
                    {
                        "date": metric["date"],
                        "metric_type": metric_type,
                        "value": value,
                        "expected_range": {
                            "lower": round(lower_threshold, 2),
                            "upper": round(upper_threshold, 2),
                        },
                        "deviation": round(abs(value - mean_value) / std_value, 2),
                        "severity": severity,
                        "direction": "above" if value > upper_threshold else "below",
                    },
                )

        return anomalies

    # Helper methods for data fetching (would be implemented with real database queries)

    async def _fetch_campaign_data(
        self,
        campaign_id: str,
        start_date: datetime,
        end_date: datetime,
        db: AsyncSession,
    ) -> MetricSummary:
        """Fetch campaign performance data from database."""
        # Simulate data - in production, query actual campaign metrics
        return MetricSummary(
            impressions=50000,
            clicks=2500,
            conversions=125,
            spend=1250.0,
            revenue=18750.0,  # 125 conversions * $150 each
        )

    async def _get_workspace_campaigns(
        self,
        workspace_id: str,
        db: AsyncSession,
    ) -> list[str]:
        """Get all campaign IDs for a workspace."""
        # Simulate campaign IDs - in production, query from campaigns table
        return ["camp1", "camp2", "camp3"]

    async def _fetch_funnel_data(
        self,
        workspace_id: str,
        start_date: datetime,
        end_date: datetime,
        db: AsyncSession,
    ) -> dict[str, int]:
        """Fetch conversion funnel data."""
        # Simulate funnel data
        return {
            "Visitors": 10000,
            "Page Views": 8500,
            "Add to Cart": 1200,
            "Checkout Started": 800,
            "Purchase": 125,
        }

    async def _fetch_touchpoint_data(
        self,
        workspace_id: str,
        start_date: datetime,
        end_date: datetime,
        db: AsyncSession,
    ) -> list[dict[str, Any]]:
        """Fetch customer touchpoint data for attribution analysis."""
        # Simulate touchpoint data
        return [
            {
                "customer_id": "cust1",
                "touchpoints": [
                    {"channel": "google_ads", "timestamp": start_date, "value": 100},
                    {
                        "channel": "facebook_ads",
                        "timestamp": start_date + timedelta(days=1),
                        "value": 50,
                    },
                    {"channel": "email", "timestamp": end_date, "value": 150},
                ],
            },
        ]

    async def _fetch_daily_metrics(
        self,
        workspace_id: str,
        metric_type: str,
        start_date: datetime,
        end_date: datetime,
        db: AsyncSession,
    ) -> list[dict[str, Any]]:
        """Fetch daily metrics for anomaly detection."""
        # Simulate daily metrics with some randomness
        import random

        metrics = []
        current_date = start_date
        base_value = {
            "impressions": 5000,
            "clicks": 250,
            "conversions": 12,
            "spend": 125,
        }.get(metric_type, 100)

        while current_date <= end_date:
            # Add some random variation
            value = base_value * (1 + random.uniform(-0.3, 0.3))
            metrics.append({"date": current_date.date().isoformat(), "value": value})
            current_date += timedelta(days=1)

        return metrics

    # Attribution model implementations

    def _calculate_first_touch_attribution(
        self,
        touchpoints: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Calculate first-touch attribution."""
        attribution = {}
        for customer in touchpoints:
            if customer["touchpoints"]:
                first_touch = customer["touchpoints"][0]
                channel = first_touch["channel"]
                attribution[channel] = (
                    attribution.get(channel, 0) + first_touch["value"]
                )
        return attribution

    def _calculate_last_touch_attribution(
        self,
        touchpoints: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Calculate last-touch attribution."""
        attribution = {}
        for customer in touchpoints:
            if customer["touchpoints"]:
                last_touch = customer["touchpoints"][-1]
                channel = last_touch["channel"]
                attribution[channel] = attribution.get(channel, 0) + last_touch["value"]
        return attribution

    def _calculate_linear_attribution(
        self,
        touchpoints: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Calculate linear attribution (equal credit to all touchpoints)."""
        attribution = {}
        for customer in touchpoints:
            touchpoint_count = len(customer["touchpoints"])
            if touchpoint_count > 0:
                for touchpoint in customer["touchpoints"]:
                    channel = touchpoint["channel"]
                    credit = touchpoint["value"] / touchpoint_count
                    attribution[channel] = attribution.get(channel, 0) + credit
        return attribution

    def _calculate_time_decay_attribution(
        self,
        touchpoints: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Calculate time-decay attribution (more recent touchpoints get more credit)."""
        attribution = {}
        decay_rate = 0.7  # Exponential decay factor

        for customer in touchpoints:
            touchpoint_list = customer["touchpoints"]
            if touchpoint_list:
                total_weight = sum(decay_rate**i for i in range(len(touchpoint_list)))

                for i, touchpoint in enumerate(touchpoint_list):
                    weight = decay_rate**i / total_weight
                    channel = touchpoint["channel"]
                    credit = touchpoint["value"] * weight
                    attribution[channel] = attribution.get(channel, 0) + credit

        return attribution

    def _calculate_position_based_attribution(
        self,
        touchpoints: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Calculate position-based attribution (40% first, 40% last, 20% middle)."""
        attribution = {}

        for customer in touchpoints:
            touchpoint_list = customer["touchpoints"]
            touchpoint_count = len(touchpoint_list)

            if touchpoint_count == 0:
                continue
            elif touchpoint_count == 1:
                # Single touchpoint gets 100%
                channel = touchpoint_list[0]["channel"]
                attribution[channel] = (
                    attribution.get(channel, 0) + touchpoint_list[0]["value"]
                )
            elif touchpoint_count == 2:
                # First and last get 50% each
                for touchpoint in touchpoint_list:
                    channel = touchpoint["channel"]
                    credit = touchpoint["value"] * 0.5
                    attribution[channel] = attribution.get(channel, 0) + credit
            else:
                # Position-based model: 40% first, 40% last, 20% middle
                total_value = sum(tp["value"] for tp in touchpoint_list)

                # First touchpoint (40%)
                first_channel = touchpoint_list[0]["channel"]
                first_credit = total_value * 0.4
                attribution[first_channel] = (
                    attribution.get(first_channel, 0) + first_credit
                )

                # Last touchpoint (40%)
                last_channel = touchpoint_list[-1]["channel"]
                last_credit = total_value * 0.4
                attribution[last_channel] = (
                    attribution.get(last_channel, 0) + last_credit
                )

                # Middle touchpoints share remaining 20%
                middle_touchpoints = touchpoint_list[1:-1]
                if middle_touchpoints:
                    middle_credit_per_touchpoint = (total_value * 0.2) / len(
                        middle_touchpoints,
                    )
                    for touchpoint in middle_touchpoints:
                        channel = touchpoint["channel"]
                        attribution[channel] = (
                            attribution.get(channel, 0) + middle_credit_per_touchpoint
                        )

        return attribution


# Global analytics engine instance
analytics_engine = AnalyticsEngine()

# Export
__all__ = [
    "AnalyticsEngine",
    "CohortData",
    "FunnelStage",
    "MetricSummary",
    "PredictiveMetrics",
    "analytics_engine",
]
