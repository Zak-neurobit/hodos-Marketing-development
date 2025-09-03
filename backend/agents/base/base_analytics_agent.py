"""Base Analytics Agent - Foundation for analytics and reporting agents.

This module contains the BaseAnalyticsAgent class which extends
BaseMarketingAgent with analytics-specific functionality like data processing,
reporting, and insights generation.
"""

import statistics
from datetime import UTC, datetime
from typing import Any, Optional, Union

# Optional dependencies with fallbacks
try:
    from loguru import logger
except ImportError:
    import logging

    logger = logging.getLogger(__name__)

try:
    import pandas as pd

    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    pd = None

try:
    import numpy as np

    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False
    np = None

from .base_marketing_agent import BaseMarketingAgent


class BaseAnalyticsAgent(BaseMarketingAgent):
    """Base class for analytics and reporting agents."""

    def __init__(
        self,
        name: str,
        specialty: str,
        tools: list | None = None,
        temperature: float = 0.1,  # Low temperature for consistent analysis
        session: Optional = None,
    ):
        """Initialize the base analytics agent.

        Args:
            name: Agent name
            specialty: Agent specialization description
            tools: List of tools for the agent
            temperature: LLM temperature setting
            session: Database session

        """
        super().__init__(
            name=name,
            specialty=specialty,
            tools=tools,
            temperature=temperature,
            agent_category="analytics",
            session=session,
        )

        # Analytics-specific metrics
        self.analytics_metrics = {
            "reports_generated": 0,
            "insights_provided": 0,
            "data_points_processed": 0,
            "recommendations_made": 0,
            "accuracy_score": 1.0,
            "processing_time_avg": 0.0,
        }

        # Supported analysis types
        self.analysis_types = {
            "performance": "Campaign performance analysis",
            "attribution": "Attribution analysis",
            "audience": "Audience analysis",
            "conversion": "Conversion funnel analysis",
            "trend": "Trend analysis",
            "competitive": "Competitive analysis",
            "roi": "ROI and ROAS analysis",
            "forecast": "Performance forecasting",
        }

        # Standard metrics mapping
        self.standard_metrics = {
            "impressions": "Total ad impressions",
            "clicks": "Total clicks",
            "conversions": "Total conversions",
            "cost": "Total spend",
            "revenue": "Total revenue",
            "ctr": "Click-through rate",
            "cpc": "Cost per click",
            "cpm": "Cost per mille",
            "cpa": "Cost per acquisition",
            "roas": "Return on ad spend",
            "roi": "Return on investment",
        }

        logger.info(f"Analytics agent {name} initialized")

    def calculate_basic_metrics(
        self, data: dict[str, Union[int, float]]
    ) -> dict[str, float]:
        """Calculate basic marketing metrics from raw data.

        Args:
            data: Dictionary containing raw metrics data

        Returns:
            Dictionary of calculated metrics

        """
        try:
            metrics = {}

            impressions = data.get("impressions", 0)
            clicks = data.get("clicks", 0)
            conversions = data.get("conversions", 0)
            cost = data.get("cost", 0.0)
            revenue = data.get("revenue", 0.0)

            # CTR calculation
            if impressions > 0:
                metrics["ctr"] = round((clicks / impressions) * 100, 2)
            else:
                metrics["ctr"] = 0.0

            # CPC calculation
            if clicks > 0:
                metrics["cpc"] = round(cost / clicks, 2)
            else:
                metrics["cpc"] = 0.0

            # CPM calculation
            if impressions > 0:
                metrics["cpm"] = round((cost / impressions) * 1000, 2)
            else:
                metrics["cpm"] = 0.0

            # CPA calculation
            if conversions > 0:
                metrics["cpa"] = round(cost / conversions, 2)
            else:
                metrics["cpa"] = 0.0

            # ROAS calculation
            if cost > 0:
                metrics["roas"] = round(revenue / cost, 2)
            else:
                metrics["roas"] = 0.0

            # ROI calculation
            if cost > 0:
                metrics["roi"] = round(((revenue - cost) / cost) * 100, 2)
            else:
                metrics["roi"] = 0.0

            # Conversion rate
            if clicks > 0:
                metrics["conversion_rate"] = round((conversions / clicks) * 100, 2)
            else:
                metrics["conversion_rate"] = 0.0

            self.update_metrics("data_points_processed", len(data))
            return metrics

        except Exception as e:
            logger.error(f"Error calculating basic metrics: {e}")
            return {}

    def analyze_performance_trends(
        self,
        time_series_data: list[dict[str, Any]],
        metric: str = "conversions",
        period_days: int = 7,
    ) -> dict[str, Any]:
        """Analyze performance trends over time.

        Args:
            time_series_data: List of data points with dates
            metric: Metric to analyze
            period_days: Period for trend analysis

        Returns:
            Trend analysis results

        """
        try:
            if not time_series_data or len(time_series_data) < 2:
                return {"trend": "insufficient_data", "confidence": 0.0}

            # Extract metric values
            values = []
            dates = []

            for data_point in time_series_data:
                if metric in data_point and "date" in data_point:
                    values.append(float(data_point[metric]))
                    dates.append(data_point["date"])

            if len(values) < 2:
                return {"trend": "insufficient_data", "confidence": 0.0}

            # Calculate trend direction
            recent_values = values[-period_days:]
            earlier_values = (
                values[:-period_days]
                if len(values) > period_days
                else values[: len(values) // 2]
            )

            if not earlier_values:
                return {"trend": "insufficient_data", "confidence": 0.0}

            recent_avg = statistics.mean(recent_values)
            earlier_avg = statistics.mean(earlier_values)

            # Determine trend direction and strength
            change_percent = (
                ((recent_avg - earlier_avg) / earlier_avg) * 100
                if earlier_avg != 0
                else 0
            )

            if change_percent > 10:
                trend = "increasing"
                strength = "strong" if change_percent > 25 else "moderate"
            elif change_percent < -10:
                trend = "decreasing"
                strength = "strong" if change_percent < -25 else "moderate"
            else:
                trend = "stable"
                strength = "weak"

            # Calculate confidence based on data consistency
            variance = statistics.variance(values) if len(values) > 1 else 0
            confidence = max(
                0.1,
                min(1.0, 1 - (variance / (statistics.mean(values) + 1))),
            )

            return {
                "trend": trend,
                "strength": strength,
                "change_percent": round(change_percent, 2),
                "confidence": round(confidence, 2),
                "recent_average": round(recent_avg, 2),
                "earlier_average": round(earlier_avg, 2),
                "data_points": len(values),
                "analysis_period_days": period_days,
            }

        except Exception as e:
            logger.error(f"Error analyzing performance trends: {e}")
            return {"trend": "error", "confidence": 0.0, "error": str(e)}

    def generate_insights(
        self,
        performance_data: dict[str, Any],
        benchmark_data: Optional[dict[str, Any]] = None,
        context: str = "campaign",
    ) -> list[dict[str, Any]]:
        """Generate actionable insights from performance data.

        Args:
            performance_data: Current performance metrics
            benchmark_data: Benchmark or historical data for comparison
            context: Context for insights (campaign, account, industry)

        Returns:
            List of insights with recommendations

        """
        try:
            insights = []

            # Get current metrics
            current_metrics = self.calculate_basic_metrics(performance_data)

            # CTR Analysis
            ctr = current_metrics.get("ctr", 0)
            if ctr < 1.0:
                insights.append(
                    {
                        "type": "opportunity",
                        "metric": "ctr",
                        "title": "Low Click-Through Rate",
                        "description": f"CTR of {ctr}% is below recommended minimum of 1%",
                        "recommendations": [
                            "Improve ad copy relevance and compelling headlines",
                            "Test different call-to-action phrases",
                            "Review audience targeting for better match",
                            "Consider ad creative refresh",
                        ],
                        "priority": "high" if ctr < 0.5 else "medium",
                        "impact_potential": "medium",
                    },
                )
            elif ctr > 3.0:
                insights.append(
                    {
                        "type": "success",
                        "metric": "ctr",
                        "title": "Excellent Click-Through Rate",
                        "description": f"CTR of {ctr}% is performing very well",
                        "recommendations": [
                            "Scale successful ad creative to similar audiences",
                            "Use high-performing elements in other campaigns",
                            "Document what's working for future campaigns",
                        ],
                        "priority": "low",
                        "impact_potential": "high",
                    },
                )

            # CPA Analysis
            cpa = current_metrics.get("cpa", 0)
            if cpa > 0:
                if benchmark_data and "target_cpa" in benchmark_data:
                    target_cpa = benchmark_data["target_cpa"]
                    if cpa > target_cpa * 1.2:  # 20% above target
                        insights.append(
                            {
                                "type": "issue",
                                "metric": "cpa",
                                "title": "Cost Per Acquisition Too High",
                                "description": f"CPA of ${cpa} is "
                                f"{((cpa / target_cpa - 1) * 100):.1f}% above "
                                f"target of ${target_cpa}",
                                "recommendations": [
                                    "Review and optimize targeting to improve conversion rates",
                                    "Test lower-cost keywords or audiences",
                                    "Improve landing page conversion rate",
                                    "Consider bidding strategy adjustments",
                                ],
                                "priority": "high",
                                "impact_potential": "high",
                            },
                        )

            # ROAS Analysis
            roas = current_metrics.get("roas", 0)
            if roas > 0:
                if roas < 2.0:
                    insights.append(
                        {
                            "type": "opportunity",
                            "metric": "roas",
                            "title": "Return on Ad Spend Below Target",
                            "description": f"ROAS of {roas}x is below "
                            "recommended minimum of 2x",
                            "recommendations": [
                                "Focus budget on highest-converting segments",
                                "Improve product margins or pricing strategy",
                                "Optimize conversion funnel to reduce drop-offs",
                                "Test value-based bidding strategies",
                            ],
                            "priority": "high",
                            "impact_potential": "high",
                        },
                    )
                elif roas > 4.0:
                    insights.append(
                        {
                            "type": "success",
                            "metric": "roas",
                            "title": "Strong Return on Ad Spend",
                            "description": f"ROAS of {roas}x indicates efficient spending",
                            "recommendations": [
                                "Consider increasing budget to scale successful campaigns",
                                "Expand to similar audiences or keywords",
                                "Test higher bids to capture more volume",
                            ],
                            "priority": "medium",
                            "impact_potential": "high",
                        },
                    )

            # Conversion Rate Analysis
            conversion_rate = current_metrics.get("conversion_rate", 0)
            if conversion_rate > 0 and conversion_rate < 2.0:
                insights.append(
                    {
                        "type": "opportunity",
                        "metric": "conversion_rate",
                        "title": "Low Conversion Rate",
                        "description": f"Conversion rate of {conversion_rate}% "
                        "suggests landing page optimization opportunity",
                        "recommendations": [
                            "A/B test landing page elements (headlines, CTAs, forms)",
                            "Improve page load speed",
                            "Ensure message match between ad and landing page",
                            "Simplify conversion process",
                        ],
                        "priority": "medium",
                        "impact_potential": "high",
                    },
                )

            self.update_metrics("insights_provided", len(insights))
            return insights

        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            return []

    def create_performance_report(
        self,
        data: dict[str, Any],
        date_range: dict[str, str],
        report_type: str = "summary",
    ) -> dict[str, Any]:
        """Create structured performance report.

        Args:
            data: Performance data
            date_range: Date range for report
            report_type: Type of report (summary, detailed, executive)

        Returns:
            Structured performance report

        """
        try:
            # Calculate metrics
            calculated_metrics = self.calculate_basic_metrics(data)

            # Generate insights
            insights = self.generate_insights(data)

            report = {
                "report_type": report_type,
                "date_range": date_range,
                "generated_at": datetime.now(UTC).isoformat(),
                "summary": {
                    "total_impressions": data.get("impressions", 0),
                    "total_clicks": data.get("clicks", 0),
                    "total_conversions": data.get("conversions", 0),
                    "total_cost": data.get("cost", 0.0),
                    "total_revenue": data.get("revenue", 0.0),
                },
                "calculated_metrics": calculated_metrics,
                "insights": insights,
                "recommendations": self._extract_recommendations(insights),
                "performance_grade": self._calculate_performance_grade(
                    calculated_metrics,
                ),
            }

            # Add report-type specific sections
            if report_type == "detailed":
                report["detailed_breakdown"] = self._create_detailed_breakdown(data)

            elif report_type == "executive":
                report["executive_summary"] = self._create_executive_summary(
                    calculated_metrics,
                    insights,
                )

            self.update_metrics("reports_generated")
            return self.create_success_response(report)

        except Exception as e:
            return self.handle_error(e, "create_performance_report")

    def _extract_recommendations(self, insights: list[dict[str, Any]]) -> list[str]:
        """Extract actionable recommendations from insights.

        Args:
            insights: List of insights

        Returns:
            List of prioritized recommendations

        """
        recommendations = []

        # Sort insights by priority and impact
        priority_order = {"high": 1, "medium": 2, "low": 3}
        sorted_insights = sorted(
            insights,
            key=lambda x: (
                priority_order.get(x.get("priority", "low"), 3),
                x.get("impact_potential", "") != "high",
            ),
        )

        for insight in sorted_insights[:5]:  # Top 5 recommendations
            if "recommendations" in insight:
                recommendations.extend(
                    insight["recommendations"][:2],
                )  # Top 2 per insight

        return list(
            dict.fromkeys(recommendations),
        )  # Remove duplicates while preserving order

    def _calculate_performance_grade(self, metrics: dict[str, float]) -> str:
        """Calculate overall performance grade.

        Args:
            metrics: Calculated metrics

        Returns:
            Performance grade (A-F)

        """
        score = 0
        total_weight = 0

        # CTR scoring (0-25 points)
        ctr = metrics.get("ctr", 0)
        if ctr >= 3.0:
            score += 25
        elif ctr >= 2.0:
            score += 20
        elif ctr >= 1.0:
            score += 15
        elif ctr >= 0.5:
            score += 10
        total_weight += 25

        # ROAS scoring (0-35 points)
        roas = metrics.get("roas", 0)
        if roas >= 4.0:
            score += 35
        elif roas >= 3.0:
            score += 30
        elif roas >= 2.0:
            score += 20
        elif roas >= 1.0:
            score += 10
        total_weight += 35

        # Conversion rate scoring (0-25 points)
        conv_rate = metrics.get("conversion_rate", 0)
        if conv_rate >= 5.0:
            score += 25
        elif conv_rate >= 3.0:
            score += 20
        elif conv_rate >= 2.0:
            score += 15
        elif conv_rate >= 1.0:
            score += 10
        total_weight += 25

        # CPC efficiency scoring (0-15 points)
        cpc = metrics.get("cpc", 0)
        if cpc > 0 and cpc <= 1.0:
            score += 15
        elif cpc <= 2.0:
            score += 12
        elif cpc <= 3.0:
            score += 8
        elif cpc <= 5.0:
            score += 5
        total_weight += 15

        # Calculate percentage
        percentage = (score / total_weight) * 100 if total_weight > 0 else 0

        # Assign letter grade
        if percentage >= 90:
            return "A"
        elif percentage >= 80:
            return "B"
        elif percentage >= 70:
            return "C"
        elif percentage >= 60:
            return "D"
        else:
            return "F"

    def _create_detailed_breakdown(self, data: dict[str, Any]) -> dict[str, Any]:
        """Create detailed performance breakdown.

        Args:
            data: Raw performance data

        Returns:
            Detailed breakdown data

        """
        return {
            "traffic_analysis": {
                "impression_quality": "high"
                if data.get("impressions", 0) > 10000
                else "low",
                "click_quality": "high" if data.get("clicks", 0) > 100 else "low",
            },
            "conversion_analysis": {
                "funnel_efficiency": "good"
                if data.get("conversions", 0) / max(data.get("clicks", 1), 1) > 0.02
                else "needs_improvement",
                "revenue_efficiency": "good"
                if data.get("revenue", 0) / max(data.get("cost", 1), 1) > 2.0
                else "needs_improvement",
            },
            "cost_analysis": {
                "spend_distribution": "balanced",
                "efficiency_rating": "high"
                if data.get("cost", 0) / max(data.get("conversions", 1), 1) < 50
                else "low",
            },
        }

    def _create_executive_summary(
        self,
        metrics: dict[str, float],
        insights: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Create executive summary.

        Args:
            metrics: Calculated metrics
            insights: Generated insights

        Returns:
            Executive summary

        """
        high_priority_issues = [
            i
            for i in insights
            if i.get("priority") == "high" and i.get("type") in ["issue", "opportunity"]
        ]
        successes = [i for i in insights if i.get("type") == "success"]

        return {
            "key_highlights": [
                f"ROAS: {metrics.get('roas', 0)}x",
                f"CTR: {metrics.get('ctr', 0)}%",
                f"Conversion Rate: {metrics.get('conversion_rate', 0)}%",
            ],
            "critical_issues": len(high_priority_issues),
            "success_areas": len(successes),
            "immediate_actions_needed": min(3, len(high_priority_issues)),
            "overall_health": "good"
            if metrics.get("roas", 0) > 2.0
            else "needs_attention",
        }

    def get_analytics_metrics(self) -> dict[str, Any]:
        """Get analytics-specific metrics.

        Returns:
            Analytics metrics dictionary

        """
        return {
            **self.get_performance_summary(),
            "analytics_metrics": dict(self.analytics_metrics),
            "analysis_types_supported": list(self.analysis_types.keys()),
            "standard_metrics": list(self.standard_metrics.keys()),
        }
