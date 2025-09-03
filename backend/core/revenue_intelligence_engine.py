"""Revenue Intelligence Engine for HODOS Law Firm Platform.

Real-time revenue tracking and forecasting system that provides:
- Real-time revenue tracking and forecasting
- Profit margin analysis by practice area
- Marketing attribution from campaign to case settlement
- Growth opportunity identification and prioritization
- Competitive intelligence and market analysis
- Cash flow predictions and billing optimization

This engine turns data into actionable revenue insights for law firm PNCs.
"""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any, Optional

import numpy as np

try:
    from sqlalchemy.ext.asyncio import AsyncSession
except ImportError:
    # Fallback for testing
    class AsyncSession:
        pass


try:
    from core.ai_analytics_engine import ai_analytics_engine
    from core.cache import cache
    from core.config import settings
    from core.ghl_crm_integration_hub import ghl_crm_hub
    from models.law_firm import LawFirm, Matter, MatterStatus, PracticeArea
    from models.predictive_analytics import MarketingROIPrediction
except ImportError:
    # Fallback for testing
    class cache:
        @staticmethod
        async def get_or_set(key, func, ttl=300):
            return await func()

    class settings:
        pass


logger = logging.getLogger(__name__)


class RevenueMetricType(str, Enum):
    """Types of revenue metrics tracked."""

    GROSS_REVENUE = "gross_revenue"
    NET_REVENUE = "net_revenue"
    PROFIT_MARGIN = "profit_margin"
    CASH_FLOW = "cash_flow"
    BILLING_RATE = "billing_rate"
    COLLECTION_RATE = "collection_rate"
    CASE_VALUE = "case_value"
    CLIENT_LTV = "client_ltv"


class ForecastAccuracy(str, Enum):
    """Forecast accuracy levels."""

    EXCELLENT = "excellent"  # >95%
    GOOD = "good"  # 85-95%
    FAIR = "fair"  # 70-85%
    POOR = "poor"  # <70%


class GrowthTrend(str, Enum):
    """Growth trend directions."""

    ACCELERATING = "accelerating"
    GROWING = "growing"
    STABLE = "stable"
    DECLINING = "declining"
    VOLATILE = "volatile"


@dataclass
class RevenueSnapshot:
    """Real-time revenue snapshot."""

    timestamp: datetime
    firm_id: str
    gross_revenue: float
    net_revenue: float
    profit_margin: float
    active_cases: int
    settled_cases: int
    pending_settlements: float
    monthly_recurring_revenue: float
    average_case_value: float
    cash_flow: float
    outstanding_receivables: float


@dataclass
class RevenueForecast:
    """Revenue forecast with confidence intervals."""

    period: str
    forecast_date: datetime
    predicted_revenue: float
    confidence_interval_low: float
    confidence_interval_high: float
    accuracy_score: float
    growth_rate: float
    trend: GrowthTrend
    key_drivers: list[str]
    risk_factors: list[str]


@dataclass
class ProfitabilityAnalysis:
    """Practice area profitability analysis."""

    practice_area: str
    gross_revenue: float
    direct_costs: float
    marketing_costs: float
    overhead_allocation: float
    net_profit: float
    profit_margin: float
    roi_percentage: float
    case_count: int
    average_case_value: float
    time_to_resolution_days: int
    resource_utilization: float


@dataclass
class MarketingAttribution:
    """Marketing attribution to revenue."""

    channel: str
    campaign_id: str | None
    leads_generated: int
    conversions: int
    conversion_rate: float
    revenue_attributed: float
    cost_per_acquisition: float
    roi_percentage: float
    lifetime_value: float
    attribution_confidence: float


@dataclass
class GrowthOpportunity:
    """Identified growth opportunity."""

    opportunity_id: str
    title: str
    description: str
    practice_area: str
    potential_revenue: float
    investment_required: float
    roi_estimate: float
    timeline_months: int
    confidence_score: float
    priority: str
    action_items: list[str]


class RevenueIntelligenceEngine:
    """Core revenue intelligence and forecasting engine."""

    def __init__(self):
        """Initialize the revenue intelligence engine."""
        self.cache_ttl = 1800  # 30 minutes cache
        self.forecast_models = {}
        self.real_time_metrics = {}
        self.alert_thresholds = {
            "revenue_drop_percentage": 15.0,
            "cash_flow_negative_days": 30,
            "collection_rate_minimum": 85.0,
            "profit_margin_minimum": 25.0,
        }

    async def get_real_time_revenue_snapshot(
        self,
        firm_id: str,
        db: AsyncSession,
    ) -> RevenueSnapshot:
        """Get current real-time revenue snapshot."""
        cache_key = f"revenue_snapshot:{firm_id}"

        async def compute_snapshot():
            # Get current month data
            current_month_start = datetime.now(UTC).replace(
                day=1,
                hour=0,
                minute=0,
                second=0,
            )
            current_month_end = datetime.now(UTC)

            # Calculate gross revenue (settlements + fees)
            gross_revenue = await self._calculate_gross_revenue(
                firm_id,
                current_month_start,
                current_month_end,
                db,
            )

            # Calculate net revenue (after expenses)
            net_revenue = await self._calculate_net_revenue(
                firm_id,
                current_month_start,
                current_month_end,
                db,
            )

            # Get case statistics
            active_cases = await self._count_active_cases(firm_id, db)
            settled_cases = await self._count_settled_cases_month(
                firm_id,
                current_month_start,
                current_month_end,
                db,
            )

            # Calculate pending settlements value
            pending_settlements = await self._calculate_pending_settlements_value(
                firm_id,
                db,
            )

            # Calculate cash flow
            cash_flow = await self._calculate_current_cash_flow(firm_id, db)

            # Calculate receivables
            outstanding_receivables = await self._calculate_outstanding_receivables(
                firm_id,
                db,
            )

            # Calculate averages
            average_case_value = gross_revenue / max(settled_cases, 1)
            profit_margin = (
                ((net_revenue / gross_revenue) * 100) if gross_revenue > 0 else 0
            )
            monthly_recurring_revenue = await self._calculate_mrr(firm_id, db)

            return RevenueSnapshot(
                timestamp=datetime.now(UTC),
                firm_id=firm_id,
                gross_revenue=round(gross_revenue, 2),
                net_revenue=round(net_revenue, 2),
                profit_margin=round(profit_margin, 2),
                active_cases=active_cases,
                settled_cases=settled_cases,
                pending_settlements=round(pending_settlements, 2),
                monthly_recurring_revenue=round(monthly_recurring_revenue, 2),
                average_case_value=round(average_case_value, 2),
                cash_flow=round(cash_flow, 2),
                outstanding_receivables=round(outstanding_receivables, 2),
            )

        return await cache.get_or_set(
            cache_key,
            compute_snapshot,
            ttl=300,
        )  # 5 min cache

    async def generate_revenue_forecast(
        self,
        firm_id: str,
        forecast_months: int,
        db: AsyncSession,
        include_scenarios: bool = True,
    ) -> list[RevenueForecast]:
        """Generate comprehensive revenue forecast."""
        cache_key = f"revenue_forecast:{firm_id}:{forecast_months}"

        async def compute_forecast():
            forecasts = []

            # Get historical revenue data for model training
            historical_data = await self._get_historical_revenue_data(
                firm_id,
                24,
                db,
            )  # 2 years

            if len(historical_data) < 6:  # Need minimum 6 months
                return self._generate_basic_forecast(firm_id, forecast_months, db)

            # Train forecasting model
            forecast_model = await self._train_revenue_forecast_model(
                historical_data,
                firm_id,
            )

            # Generate monthly forecasts
            for month_offset in range(1, forecast_months + 1):
                forecast_date = datetime.now(UTC) + timedelta(days=30 * month_offset)

                # Base prediction
                base_prediction = await self._predict_monthly_revenue(
                    forecast_model,
                    month_offset,
                    historical_data,
                )

                # Adjust for known factors
                adjusted_prediction = await self._adjust_forecast_for_factors(
                    base_prediction,
                    firm_id,
                    forecast_date,
                    db,
                )

                # Calculate confidence intervals
                confidence_low, confidence_high = self._calculate_confidence_intervals(
                    adjusted_prediction,
                    month_offset,
                )

                # Determine trend
                trend = self._analyze_growth_trend(historical_data, adjusted_prediction)

                # Calculate accuracy score based on historical performance
                accuracy_score = await self._calculate_forecast_accuracy(
                    forecast_model,
                    firm_id,
                )

                # Identify key drivers and risks
                key_drivers = await self._identify_forecast_drivers(
                    firm_id,
                    forecast_date,
                    db,
                )
                risk_factors = await self._identify_forecast_risks(
                    firm_id, forecast_date, db
                )

                forecast = RevenueForecast(
                    period=f"{forecast_date.strftime('%Y-%m')}",
                    forecast_date=datetime.now(UTC),
                    predicted_revenue=round(adjusted_prediction, 2),
                    confidence_interval_low=round(confidence_low, 2),
                    confidence_interval_high=round(confidence_high, 2),
                    accuracy_score=accuracy_score,
                    growth_rate=self._calculate_growth_rate(
                        adjusted_prediction,
                        historical_data[-1]["revenue"],
                    ),
                    trend=trend,
                    key_drivers=key_drivers,
                    risk_factors=risk_factors,
                )

                forecasts.append(forecast)

            return forecasts

        return await cache.get_or_set(cache_key, compute_forecast, ttl=self.cache_ttl)

    async def analyze_profitability_by_practice_area(
        self,
        firm_id: str,
        period_months: int,
        db: AsyncSession,
    ) -> list[ProfitabilityAnalysis]:
        """Analyze profitability by practice area."""
        cache_key = f"profitability_analysis:{firm_id}:{period_months}"

        async def compute_profitability():
            end_date = datetime.now(UTC)
            start_date = end_date - timedelta(days=30 * period_months)

            # Get all practice areas for the firm
            practice_areas = await self._get_firm_practice_areas(firm_id, db)

            profitability_analyses = []

            for practice_area in practice_areas:
                # Calculate revenue for this practice area
                gross_revenue = await self._calculate_practice_area_revenue(
                    firm_id,
                    practice_area,
                    start_date,
                    end_date,
                    db,
                )

                # Calculate direct costs
                direct_costs = await self._calculate_practice_area_direct_costs(
                    firm_id,
                    practice_area,
                    start_date,
                    end_date,
                    db,
                )

                # Calculate marketing costs
                marketing_costs = await self._calculate_practice_area_marketing_costs(
                    firm_id,
                    practice_area,
                    start_date,
                    end_date,
                    db,
                )

                # Allocate overhead
                overhead_allocation = await self._allocate_overhead_costs(
                    firm_id,
                    practice_area,
                    gross_revenue,
                    db,
                )

                # Calculate net profit
                net_profit = (
                    gross_revenue - direct_costs - marketing_costs - overhead_allocation
                )

                # Get case statistics
                case_count = await self._count_practice_area_cases(
                    firm_id,
                    practice_area,
                    start_date,
                    end_date,
                    db,
                )

                # Calculate metrics
                profit_margin = (
                    (net_profit / gross_revenue * 100) if gross_revenue > 0 else 0
                )
                roi_percentage = (
                    (net_profit / (marketing_costs + direct_costs) * 100)
                    if (marketing_costs + direct_costs) > 0
                    else 0
                )
                average_case_value = gross_revenue / max(case_count, 1)

                # Calculate time to resolution
                avg_resolution_days = await self._calculate_average_resolution_time(
                    firm_id,
                    practice_area,
                    start_date,
                    end_date,
                    db,
                )

                # Calculate resource utilization
                resource_utilization = await self._calculate_resource_utilization(
                    firm_id,
                    practice_area,
                    start_date,
                    end_date,
                    db,
                )

                analysis = ProfitabilityAnalysis(
                    practice_area=practice_area,
                    gross_revenue=round(gross_revenue, 2),
                    direct_costs=round(direct_costs, 2),
                    marketing_costs=round(marketing_costs, 2),
                    overhead_allocation=round(overhead_allocation, 2),
                    net_profit=round(net_profit, 2),
                    profit_margin=round(profit_margin, 2),
                    roi_percentage=round(roi_percentage, 2),
                    case_count=case_count,
                    average_case_value=round(average_case_value, 2),
                    time_to_resolution_days=avg_resolution_days,
                    resource_utilization=round(resource_utilization, 2),
                )

                profitability_analyses.append(analysis)

            # Sort by profit margin descending
            return sorted(
                profitability_analyses,
                key=lambda x: x.profit_margin,
                reverse=True,
            )

        return await cache.get_or_set(
            cache_key,
            compute_profitability,
            ttl=self.cache_ttl,
        )

    async def track_marketing_attribution_to_revenue(
        self,
        firm_id: str,
        period_months: int,
        db: AsyncSession,
    ) -> list[MarketingAttribution]:
        """Track marketing attribution from campaign to settlement."""
        cache_key = f"marketing_attribution:{firm_id}:{period_months}"

        async def compute_attribution():
            end_date = datetime.now(UTC)
            start_date = end_date - timedelta(days=30 * period_months)

            # Get settled cases with original marketing source
            settled_cases = await self._get_settled_cases_with_marketing_source(
                firm_id,
                start_date,
                end_date,
                db,
            )

            # Group by marketing channel
            channel_data = {}
            for case in settled_cases:
                channel = case.get("marketing_source", "unknown")
                if channel not in channel_data:
                    channel_data[channel] = {
                        "leads": 0,
                        "conversions": 0,
                        "revenue": 0,
                        "costs": 0,
                        "campaign_ids": set(),
                    }

                channel_data[channel]["conversions"] += 1
                channel_data[channel]["revenue"] += case.get("settlement_amount", 0)
                if case.get("campaign_id"):
                    channel_data[channel]["campaign_ids"].add(case.get("campaign_id"))

            # Get lead counts and costs for each channel
            attributions = []
            for channel, data in channel_data.items():
                # Get total leads for this channel
                total_leads = await self._get_channel_leads_count(
                    firm_id,
                    channel,
                    start_date,
                    end_date,
                    db,
                )

                # Get marketing costs
                marketing_costs = await self._get_channel_marketing_costs(
                    firm_id,
                    channel,
                    start_date,
                    end_date,
                    db,
                )

                # Calculate metrics
                conversion_rate = (
                    (data["conversions"] / total_leads * 100) if total_leads > 0 else 0
                )
                cost_per_acquisition = (
                    (marketing_costs / data["conversions"])
                    if data["conversions"] > 0
                    else 0
                )
                roi_percentage = (
                    ((data["revenue"] - marketing_costs) / marketing_costs * 100)
                    if marketing_costs > 0
                    else 0
                )

                # Calculate lifetime value
                lifetime_value = await self._calculate_channel_ltv(
                    firm_id,
                    channel,
                    start_date,
                    end_date,
                    db,
                )

                # Determine attribution confidence
                attribution_confidence = self._calculate_attribution_confidence(
                    data["conversions"],
                    total_leads,
                )

                attribution = MarketingAttribution(
                    channel=channel,
                    campaign_id=(
                        next(iter(data["campaign_ids"]))
                        if len(data["campaign_ids"]) == 1
                        else None
                    ),
                    leads_generated=total_leads,
                    conversions=data["conversions"],
                    conversion_rate=round(conversion_rate, 2),
                    revenue_attributed=round(data["revenue"], 2),
                    cost_per_acquisition=round(cost_per_acquisition, 2),
                    roi_percentage=round(roi_percentage, 2),
                    lifetime_value=round(lifetime_value, 2),
                    attribution_confidence=round(attribution_confidence, 2),
                )

                attributions.append(attribution)

            # Sort by revenue attributed descending
            return sorted(
                attributions,
                key=lambda x: x.revenue_attributed,
                reverse=True,
            )

        return await cache.get_or_set(
            cache_key,
            compute_attribution,
            ttl=self.cache_ttl,
        )

    async def identify_growth_opportunities(
        self,
        firm_id: str,
        db: AsyncSession,
    ) -> list[GrowthOpportunity]:
        """Identify and prioritize growth opportunities."""
        cache_key = f"growth_opportunities:{firm_id}"

        async def compute_opportunities():
            opportunities = []

            # Analyze underperforming practice areas
            profitability_data = await self.analyze_profitability_by_practice_area(
                firm_id,
                12,
                db,
            )

            for analysis in profitability_data:
                if analysis.roi_percentage < 200:  # Less than 200% ROI
                    opportunity = GrowthOpportunity(
                        opportunity_id=f"practice_area_optimization_{analysis.practice_area}",
                        title=f"Optimize {analysis.practice_area.replace('_', ' ').title()} Practice",
                        description=f"Improve ROI from {analysis.roi_percentage}% to 250%+",
                        practice_area=analysis.practice_area,
                        potential_revenue=analysis.gross_revenue * 0.5,  # 50% increase
                        investment_required=analysis.marketing_costs
                        * 0.3,  # 30% increase
                        roi_estimate=250.0,
                        timeline_months=6,
                        confidence_score=0.75,
                        priority="high" if analysis.roi_percentage < 100 else "medium",
                        action_items=[
                            "Optimize marketing spend allocation",
                            "Improve case selection criteria",
                            "Enhance settlement negotiation strategies",
                            "Implement process improvements",
                        ],
                    )
                    opportunities.append(opportunity)

            # Analyze marketing channel opportunities
            attribution_data = await self.track_marketing_attribution_to_revenue(
                firm_id,
                12,
                db,
            )

            high_roi_channels = [
                attr for attr in attribution_data if attr.roi_percentage > 300
            ]
            for attr in high_roi_channels[:3]:  # Top 3 performing channels
                opportunity = GrowthOpportunity(
                    opportunity_id=f"scale_channel_{attr.channel}",
                    title=f"Scale {attr.channel.replace('_', ' ').title()} Marketing",
                    description=f"Increase budget for high-ROI channel ({attr.roi_percentage}% ROI)",
                    practice_area="all",
                    potential_revenue=attr.revenue_attributed * 2,  # Double revenue
                    investment_required=attr.cost_per_acquisition
                    * attr.leads_generated,  # Double investment
                    roi_estimate=attr.roi_percentage * 0.8,  # Slightly lower at scale
                    timeline_months=3,
                    confidence_score=0.85,
                    priority="high",
                    action_items=[
                        f"Increase {attr.channel} budget by 100%",
                        "Monitor performance closely",
                        "Optimize targeting and messaging",
                        "Scale successful creative assets",
                    ],
                )
                opportunities.append(opportunity)

            # Analyze geographic expansion opportunities
            geo_opportunities = await self._analyze_geographic_opportunities(
                firm_id,
                db,
            )
            opportunities.extend(geo_opportunities)

            # Analyze service expansion opportunities
            service_opportunities = await self._analyze_service_expansion_opportunities(
                firm_id,
                db,
            )
            opportunities.extend(service_opportunities)

            # Sort by potential revenue and priority
            def opportunity_score(opp):
                priority_weights = {"high": 3, "medium": 2, "low": 1}
                return (
                    opp.potential_revenue
                    * opp.confidence_score
                    * priority_weights.get(opp.priority, 1)
                )

            return sorted(opportunities, key=opportunity_score, reverse=True)

        return await cache.get_or_set(
            cache_key,
            compute_opportunities,
            ttl=self.cache_ttl * 2,
        )

    async def generate_financial_dashboard_metrics(
        self,
        firm_id: str,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Generate comprehensive financial dashboard metrics."""
        # Get real-time snapshot
        snapshot = await self.get_real_time_revenue_snapshot(firm_id, db)

        # Get forecast
        forecasts = await self.generate_revenue_forecast(firm_id, 6, db)

        # Get profitability analysis
        profitability = await self.analyze_profitability_by_practice_area(
            firm_id,
            12,
            db,
        )

        # Get marketing attribution
        attribution = await self.track_marketing_attribution_to_revenue(firm_id, 12, db)

        # Get growth opportunities
        opportunities = await self.identify_growth_opportunities(firm_id, db)

        # Calculate year-over-year growth
        yoy_growth = await self._calculate_yoy_growth(firm_id, db)

        # Calculate key performance indicators
        kpis = await self._calculate_key_performance_indicators(firm_id, db)

        # Generate alerts
        alerts = await self._generate_financial_alerts(firm_id, snapshot, db)

        return {
            "snapshot": snapshot,
            "forecasts": forecasts[:6],  # Next 6 months
            "profitability_by_practice": profitability,
            "marketing_attribution": attribution[:10],  # Top 10 channels
            "growth_opportunities": opportunities[:5],  # Top 5 opportunities
            "year_over_year_growth": yoy_growth,
            "key_performance_indicators": kpis,
            "alerts": alerts,
            "generated_at": datetime.now(UTC).isoformat(),
        }

    # Helper methods (implementation details)
    async def _calculate_gross_revenue(
        self,
        firm_id: str,
        start_date: datetime,
        end_date: datetime,
        db: AsyncSession,
    ) -> float:
        """Calculate gross revenue for period."""
        # This would query settled matters and sum settlement amounts
        # Mock implementation for now
        return 125000.0

    async def _calculate_net_revenue(
        self,
        firm_id: str,
        start_date: datetime,
        end_date: datetime,
        db: AsyncSession,
    ) -> float:
        """Calculate net revenue after expenses."""
        gross = await self._calculate_gross_revenue(firm_id, start_date, end_date, db)
        return gross * 0.65  # 65% net margin

    async def _count_active_cases(self, firm_id: str, db: AsyncSession) -> int:
        """Count active cases."""
        return 45  # Mock data

    async def _calculate_pending_settlements_value(
        self,
        firm_id: str,
        db: AsyncSession,
    ) -> float:
        """Calculate value of pending settlements."""
        return 350000.0  # Mock data

    async def _calculate_current_cash_flow(
        self,
        firm_id: str,
        db: AsyncSession,
    ) -> float:
        """Calculate current cash flow."""
        return 75000.0  # Mock data

    async def _calculate_mrr(self, firm_id: str, db: AsyncSession) -> float:
        """Calculate monthly recurring revenue."""
        return 25000.0  # Mock data

    async def _get_historical_revenue_data(
        self,
        firm_id: str,
        months: int,
        db: AsyncSession,
    ) -> list[dict[str, Any]]:
        """Get historical revenue data for forecasting."""
        # Mock historical data
        data = []
        base_revenue = 100000
        for i in range(months):
            month_date = datetime.now(UTC) - timedelta(days=30 * i)
            revenue = base_revenue * (
                1 + 0.05 * i + np.random.normal(0, 0.1)
            )  # Growing trend with noise
            data.append({"date": month_date, "revenue": max(revenue, 0)})
        return list(reversed(data))

    def _calculate_confidence_intervals(
        self,
        prediction: float,
        month_offset: int,
    ) -> tuple[float, float]:
        """Calculate confidence intervals for forecast."""
        # Confidence decreases with time
        uncertainty = 0.1 + (month_offset * 0.05)  # 10% base + 5% per month
        margin = prediction * uncertainty
        return prediction - margin, prediction + margin

    def _analyze_growth_trend(
        self,
        historical_data: list[dict[str, Any]],
        current_prediction: float,
    ) -> GrowthTrend:
        """Analyze growth trend from historical data."""
        if len(historical_data) < 3:
            return GrowthTrend.STABLE

        recent_revenues = [d["revenue"] for d in historical_data[-3:]]
        growth_rates = []
        for i in range(1, len(recent_revenues)):
            if recent_revenues[i - 1] > 0:
                growth_rate = (
                    recent_revenues[i] - recent_revenues[i - 1]
                ) / recent_revenues[i - 1]
                growth_rates.append(growth_rate)

        if not growth_rates:
            return GrowthTrend.STABLE

        avg_growth = sum(growth_rates) / len(growth_rates)
        growth_acceleration = (
            growth_rates[-1] - growth_rates[0] if len(growth_rates) > 1 else 0
        )

        if avg_growth > 0.1:  # >10% growth
            if growth_acceleration > 0.05:  # Accelerating
                return GrowthTrend.ACCELERATING
            else:
                return GrowthTrend.GROWING
        elif avg_growth < -0.1:  # >10% decline
            return GrowthTrend.DECLINING
        else:
            return GrowthTrend.STABLE


# Global revenue intelligence engine instance
revenue_intelligence = RevenueIntelligenceEngine()

# Export main classes and functions
__all__ = [
    "ForecastAccuracy",
    "GrowthOpportunity",
    "GrowthTrend",
    "MarketingAttribution",
    "ProfitabilityAnalysis",
    "RevenueForecast",
    "RevenueIntelligenceEngine",
    "RevenueMetricType",
    "RevenueSnapshot",
    "revenue_intelligence",
]
