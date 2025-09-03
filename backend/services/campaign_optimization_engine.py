"""Campaign Optimization Engine for HODOS Law Firm Platform.

Real-time campaign performance monitoring, automatic budget reallocation,
A/B testing automation, and cross-platform optimization.
"""

import logging
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.law_firm import PracticeArea
from models.predictive_analytics import (
    CampaignOptimizationPrediction,
    OptimizationStrategy,
    PredictionStatus,
)

logger = logging.getLogger(__name__)


class CampaignOptimizationEngine:
    """Real-time campaign optimization and performance monitoring."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.google_ads = GoogleAdsService()
        self.facebook_ads = FacebookAdsService()
        self.linkedin_ads = LinkedInAdsService()
        self.optimization_models = {}

    async def monitor_and_optimize_campaigns(self, firm_id: UUID) -> dict[str, Any]:
        """Monitor all campaigns and optimize performance in real-time."""
        try:
            logger.info(f"Starting campaign optimization for firm {firm_id}")

            # Get all active campaigns
            active_campaigns = await self._get_active_campaigns(firm_id)

            optimization_results = {}

            for campaign in active_campaigns:
                try:
                    # Monitor performance
                    performance_data = await self._monitor_campaign_performance(
                        campaign,
                    )

                    # Check if optimization is needed
                    optimization_needed = await self._evaluate_optimization_triggers(
                        campaign,
                        performance_data,
                    )

                    if optimization_needed:
                        # Execute optimization
                        result = await self._optimize_campaign(
                            campaign,
                            performance_data,
                        )
                        optimization_results[str(campaign.id)] = result

                        # Log optimization action
                        await self._log_optimization_action(campaign, result)

                except Exception as e:
                    logger.error(f"Error optimizing campaign {campaign.id}: {e}")
                    continue

            # Generate cross-platform optimizations
            cross_platform_results = await self._optimize_cross_platform_allocation(
                firm_id,
                active_campaigns,
            )

            return {
                "firm_id": firm_id,
                "campaigns_monitored": len(active_campaigns),
                "campaigns_optimized": len(optimization_results),
                "optimization_results": optimization_results,
                "cross_platform_optimizations": cross_platform_results,
                "next_optimization_check": datetime.utcnow() + timedelta(hours=1),
            }

        except Exception as e:
            logger.error(f"Error in campaign optimization engine: {e}")
            raise

    async def _get_active_campaigns(self, firm_id: UUID) -> list:
        """Get all active campaigns for optimization monitoring."""
        result = await self.db.execute(
            """
            SELECT c.*, f.practice_areas, f.marketing_budget
            FROM legal_campaigns c
            JOIN law_firms f ON c.firm_id = f.id
            WHERE c.firm_id = :firm_id
            AND c.status = 'active'
            AND c.start_date <= CURRENT_DATE
            AND (c.end_date IS NULL OR c.end_date >= CURRENT_DATE)
            ORDER BY c.total_budget DESC
            """,
            {"firm_id": firm_id},
        )

        campaigns = result.fetchall()
        return campaigns

    async def _monitor_campaign_performance(self, campaign) -> dict[str, Any]:
        """Monitor real-time campaign performance across all platforms."""
        performance_data = {
            "campaign_id": campaign.id,
            "current_metrics": {},
            "historical_trends": {},
            "platform_breakdown": {},
        }

        # Google Ads performance
        if campaign.google_ads_campaign_id:
            google_performance = await self._get_google_ads_performance(campaign)
            performance_data["platform_breakdown"]["google_ads"] = google_performance

        # Facebook Ads performance
        if campaign.facebook_campaign_id:
            facebook_performance = await self._get_facebook_ads_performance(campaign)
            performance_data["platform_breakdown"]["facebook_ads"] = (
                facebook_performance
            )

        # LinkedIn Ads performance
        if campaign.platform_data and "linkedin_campaign_id" in campaign.platform_data:
            linkedin_performance = await self._get_linkedin_ads_performance(campaign)
            performance_data["platform_breakdown"]["linkedin_ads"] = (
                linkedin_performance
            )

        # Calculate aggregated metrics
        performance_data["current_metrics"] = await self._calculate_aggregate_metrics(
            performance_data["platform_breakdown"],
        )

        # Get historical trends
        performance_data["historical_trends"] = await self._get_performance_trends(
            campaign.id,
        )

        return performance_data

    async def _get_google_ads_performance(self, campaign) -> dict[str, Any]:
        """Get Google Ads performance data."""
        try:
            # This would integrate with Google Ads API
            # Placeholder implementation
            return {
                "impressions": 5000,
                "clicks": 250,
                "conversions": 12,
                "cost": 1200.00,
                "ctr": 5.0,
                "cpc": 4.80,
                "conversion_rate": 4.8,
                "cost_per_conversion": 100.00,
                "quality_score": 7.5,
            }
        except Exception as e:
            logger.error(f"Error getting Google Ads performance: {e}")
            return {}

    async def _get_facebook_ads_performance(self, campaign) -> dict[str, Any]:
        """Get Facebook Ads performance data."""
        try:
            # This would integrate with Facebook Marketing API
            # Placeholder implementation
            return {
                "impressions": 8000,
                "clicks": 320,
                "conversions": 18,
                "cost": 960.00,
                "ctr": 4.0,
                "cpc": 3.00,
                "conversion_rate": 5.6,
                "cost_per_conversion": 53.33,
                "relevance_score": 8.2,
            }
        except Exception as e:
            logger.error(f"Error getting Facebook Ads performance: {e}")
            return {}

    async def _get_linkedin_ads_performance(self, campaign) -> dict[str, Any]:
        """Get LinkedIn Ads performance data."""
        try:
            # This would integrate with LinkedIn Marketing API
            # Placeholder implementation
            return {
                "impressions": 2500,
                "clicks": 125,
                "conversions": 8,
                "cost": 750.00,
                "ctr": 5.0,
                "cpc": 6.00,
                "conversion_rate": 6.4,
                "cost_per_conversion": 93.75,
            }
        except Exception as e:
            logger.error(f"Error getting LinkedIn Ads performance: {e}")
            return {}

    async def _calculate_aggregate_metrics(
        self,
        platform_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Calculate aggregated performance metrics across all platforms."""
        total_impressions = 0
        total_clicks = 0
        total_conversions = 0
        total_cost = 0.0

        for _platform, data in platform_data.items():
            total_impressions += data.get("impressions", 0)
            total_clicks += data.get("clicks", 0)
            total_conversions += data.get("conversions", 0)
            total_cost += data.get("cost", 0.0)

        # Calculate aggregate rates
        ctr = (total_clicks / total_impressions * 100) if total_impressions > 0 else 0
        cpc = total_cost / total_clicks if total_clicks > 0 else 0
        conversion_rate = (
            (total_conversions / total_clicks * 100) if total_clicks > 0 else 0
        )
        cost_per_conversion = (
            total_cost / total_conversions if total_conversions > 0 else 0
        )

        return {
            "total_impressions": total_impressions,
            "total_clicks": total_clicks,
            "total_conversions": total_conversions,
            "total_cost": total_cost,
            "aggregate_ctr": ctr,
            "aggregate_cpc": cpc,
            "aggregate_conversion_rate": conversion_rate,
            "aggregate_cost_per_conversion": cost_per_conversion,
        }

    async def _get_performance_trends(self, campaign_id: UUID) -> dict[str, Any]:
        """Get historical performance trends for the campaign."""
        # Get performance data from the last 30 days
        result = await self.db.execute(
            """
            SELECT
                DATE(created_at) as date,
                AVG(predicted_cost_per_lead) as avg_cpl,
                AVG(predicted_roi) as avg_roi,
                SUM(predicted_leads) as total_leads
            FROM campaign_optimization_predictions
            WHERE campaign_id = :campaign_id
            AND created_at >= NOW() - INTERVAL '30 days'
            GROUP BY DATE(created_at)
            ORDER BY date
            """,
            {"campaign_id": campaign_id},
        )

        trend_data = result.fetchall()

        if not trend_data:
            return {"trend": "insufficient_data"}

        # Calculate trends
        recent_avg_cpl = sum(row.avg_cpl or 0 for row in trend_data[-7:]) / min(
            7,
            len(trend_data),
        )
        historical_avg_cpl = sum(row.avg_cpl or 0 for row in trend_data) / len(
            trend_data
        )

        recent_avg_roi = sum(row.avg_roi or 0 for row in trend_data[-7:]) / min(
            7,
            len(trend_data),
        )
        historical_avg_roi = sum(row.avg_roi or 0 for row in trend_data) / len(
            trend_data
        )

        return {
            "trend_period_days": len(trend_data),
            "cpl_trend": "improving"
            if recent_avg_cpl < historical_avg_cpl
            else "declining",
            "roi_trend": "improving"
            if recent_avg_roi > historical_avg_roi
            else "declining",
            "recent_avg_cpl": recent_avg_cpl,
            "historical_avg_cpl": historical_avg_cpl,
            "recent_avg_roi": recent_avg_roi,
            "historical_avg_roi": historical_avg_roi,
        }

    async def _evaluate_optimization_triggers(
        self,
        campaign,
        performance_data: dict[str, Any],
    ) -> bool:
        """Determine if campaign needs optimization based on performance triggers."""
        current_metrics = performance_data["current_metrics"]
        trends = performance_data["historical_trends"]

        # Define optimization triggers
        triggers = [
            # High cost per conversion
            current_metrics.get("aggregate_cost_per_conversion", 0) > 150,
            # Low conversion rate
            current_metrics.get("aggregate_conversion_rate", 0) < 2.0,
            # Declining ROI trend
            trends.get("roi_trend") == "declining",
            # High cost per click with low conversion
            current_metrics.get("aggregate_cpc", 0) > 8.0
            and current_metrics.get("aggregate_conversion_rate", 0) < 3.0,
            # Budget over-spending
            current_metrics.get("total_cost", 0)
            > float(campaign.daily_budget or 0) * 1.2,
        ]

        # Trigger optimization if any condition is met
        return any(triggers)

    async def _optimize_campaign(
        self,
        campaign,
        performance_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute campaign optimization based on performance analysis."""
        optimization_actions = []

        current_metrics = performance_data["current_metrics"]
        platform_data = performance_data["platform_breakdown"]

        # Budget reallocation optimization
        budget_changes = await self._optimize_budget_allocation(
            campaign,
            platform_data,
            current_metrics,
        )
        optimization_actions.extend(budget_changes)

        # Bid optimization
        bid_changes = await self._optimize_bidding_strategy(
            campaign,
            platform_data,
            current_metrics,
        )
        optimization_actions.extend(bid_changes)

        # Targeting optimization
        targeting_changes = await self._optimize_targeting(
            campaign,
            platform_data,
            current_metrics,
        )
        optimization_actions.extend(targeting_changes)

        # Creative optimization
        creative_changes = await self._optimize_creative_elements(
            campaign,
            platform_data,
            current_metrics,
        )
        optimization_actions.extend(creative_changes)

        # Execute the optimizations
        execution_results = []
        for action in optimization_actions:
            try:
                result = await self._execute_optimization_action(action)
                execution_results.append(result)
            except Exception as e:
                logger.error(f"Error executing optimization action: {e}")
                continue

        return {
            "campaign_id": campaign.id,
            "optimization_actions": optimization_actions,
            "execution_results": execution_results,
            "optimization_timestamp": datetime.utcnow(),
            "expected_impact": await self._calculate_expected_impact(
                optimization_actions,
            ),
        }

    async def _optimize_budget_allocation(
        self,
        campaign,
        platform_data: dict[str, Any],
        current_metrics: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Optimize budget allocation across platforms."""
        actions = []

        # Calculate platform performance scores
        platform_scores = {}
        for platform, data in platform_data.items():
            if data:
                # Score based on conversion rate and cost efficiency
                conversion_rate = data.get("conversion_rate", 0)
                cost_per_conversion = data.get("cost_per_conversion", 999)

                # Higher score for better performance
                score = (conversion_rate / 100) * (100 / max(cost_per_conversion, 1))
                platform_scores[platform] = score

        if not platform_scores:
            return actions

        # Reallocate budget based on performance
        total_score = sum(platform_scores.values())
        current_daily_budget = float(campaign.daily_budget or 100)

        for platform, score in platform_scores.items():
            recommended_allocation = (score / total_score) * current_daily_budget
            current_allocation = current_daily_budget / len(
                platform_scores,
            )  # Equal allocation

            if (
                abs(recommended_allocation - current_allocation) > 10
            ):  # Significant change
                actions.append(
                    {
                        "type": "budget_reallocation",
                        "platform": platform,
                        "current_budget": current_allocation,
                        "recommended_budget": recommended_allocation,
                        "change_percentage": (
                            (recommended_allocation - current_allocation)
                            / current_allocation
                        )
                        * 100,
                    },
                )

        return actions

    async def _optimize_bidding_strategy(
        self,
        campaign,
        platform_data: dict[str, Any],
        current_metrics: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Optimize bidding strategies across platforms."""
        actions = []

        target_cpc = 5.00  # Target cost per click
        target_conversion_rate = 4.0  # Target conversion rate %

        for platform, data in platform_data.items():
            if not data:
                continue

            current_cpc = data.get("cpc", 0)
            current_conversion_rate = data.get("conversion_rate", 0)

            # Adjust bids based on performance
            if (
                current_cpc > target_cpc
                and current_conversion_rate < target_conversion_rate
            ):
                # High CPC, low conversion - reduce bids
                bid_adjustment = -15  # Reduce by 15%
            elif (
                current_cpc < target_cpc
                and current_conversion_rate > target_conversion_rate
            ):
                # Low CPC, high conversion - increase bids to get more volume
                bid_adjustment = 20  # Increase by 20%
            elif current_conversion_rate < target_conversion_rate / 2:
                # Very low conversion rate - significant bid reduction
                bid_adjustment = -25
            else:
                continue  # No significant change needed

            actions.append(
                {
                    "type": "bid_adjustment",
                    "platform": platform,
                    "current_cpc": current_cpc,
                    "bid_adjustment_percentage": bid_adjustment,
                    "reason": f"CPC: ${current_cpc:.2f}, Conv Rate: {current_conversion_rate:.1f}%",
                },
            )

        return actions

    async def _optimize_targeting(
        self,
        campaign,
        platform_data: dict[str, Any],
        current_metrics: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Optimize targeting parameters based on performance."""
        actions = []

        # Analyze performance by targeting criteria
        # This would analyze demographics, interests, locations, etc.

        # Example optimizations based on practice area
        practice_areas = campaign.practice_areas or []

        for practice_area in practice_areas:
            if practice_area == PracticeArea.PERSONAL_INJURY:
                # Personal injury specific optimizations
                actions.append(
                    {
                        "type": "targeting_optimization",
                        "platform": "google_ads",
                        "optimization": "expand_injury_related_keywords",
                        "details": {
                            "add_keywords": [
                                "car accident lawyer",
                                "slip and fall attorney",
                            ],
                            "exclude_keywords": ["divorce", "criminal"],
                            "demographic_focus": "adults_25_65",
                        },
                    },
                )
            elif practice_area == PracticeArea.FAMILY_LAW:
                actions.append(
                    {
                        "type": "targeting_optimization",
                        "platform": "facebook_ads",
                        "optimization": "family_law_interest_targeting",
                        "details": {
                            "interests": ["family law", "divorce", "child custody"],
                            "life_events": ["recently_divorced", "new_parent"],
                            "exclude_interests": ["criminal law", "personal injury"],
                        },
                    },
                )

        return actions

    async def _optimize_creative_elements(
        self,
        campaign,
        platform_data: dict[str, Any],
        current_metrics: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Optimize creative elements and ad copy."""
        actions = []

        # Analyze creative performance and suggest improvements
        for platform, data in platform_data.items():
            if not data:
                continue

            ctr = data.get("ctr", 0)
            conversion_rate = data.get("conversion_rate", 0)

            if ctr < 3.0:  # Low click-through rate
                actions.append(
                    {
                        "type": "creative_optimization",
                        "platform": platform,
                        "optimization": "improve_ad_copy",
                        "current_ctr": ctr,
                        "recommendations": [
                            "Test urgency-driven headlines",
                            "Add social proof elements",
                            "Include specific practice area benefits",
                            "Test question-based headlines",
                        ],
                    },
                )

            if conversion_rate < 3.0:  # Low conversion rate
                actions.append(
                    {
                        "type": "creative_optimization",
                        "platform": platform,
                        "optimization": "improve_landing_page",
                        "current_conversion_rate": conversion_rate,
                        "recommendations": [
                            "Simplify contact forms",
                            "Add client testimonials",
                            "Improve page load speed",
                            "Test different call-to-action buttons",
                        ],
                    },
                )

        return actions

    async def _execute_optimization_action(
        self,
        action: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute a specific optimization action."""
        try:
            action_type = action["type"]
            action.get("platform")

            if action_type == "budget_reallocation":
                return await self._execute_budget_change(action)
            elif action_type == "bid_adjustment":
                return await self._execute_bid_adjustment(action)
            elif action_type == "targeting_optimization":
                return await self._execute_targeting_change(action)
            elif action_type == "creative_optimization":
                return await self._execute_creative_change(action)
            else:
                return {"status": "unsupported_action", "action": action}

        except Exception as e:
            logger.error(f"Error executing optimization action: {e}")
            return {"status": "error", "error": str(e), "action": action}

    async def _execute_budget_change(self, action: dict[str, Any]) -> dict[str, Any]:
        """Execute budget reallocation."""
        # This would call the appropriate platform API
        # Placeholder implementation
        return {
            "status": "executed",
            "action": "budget_reallocation",
            "platform": action["platform"],
            "old_budget": action["current_budget"],
            "new_budget": action["recommended_budget"],
            "execution_time": datetime.utcnow(),
        }

    async def _execute_bid_adjustment(self, action: dict[str, Any]) -> dict[str, Any]:
        """Execute bid adjustment."""
        # This would call the appropriate platform API
        # Placeholder implementation
        return {
            "status": "executed",
            "action": "bid_adjustment",
            "platform": action["platform"],
            "adjustment_percentage": action["bid_adjustment_percentage"],
            "execution_time": datetime.utcnow(),
        }

    async def _execute_targeting_change(self, action: dict[str, Any]) -> dict[str, Any]:
        """Execute targeting optimization."""
        # This would call the appropriate platform API
        # Placeholder implementation
        return {
            "status": "executed",
            "action": "targeting_optimization",
            "platform": action["platform"],
            "optimization_details": action["details"],
            "execution_time": datetime.utcnow(),
        }

    async def _execute_creative_change(self, action: dict[str, Any]) -> dict[str, Any]:
        """Execute creative optimization."""
        # This would initiate A/B tests or creative updates
        # Placeholder implementation
        return {
            "status": "ab_test_initiated",
            "action": "creative_optimization",
            "platform": action["platform"],
            "recommendations": action["recommendations"],
            "execution_time": datetime.utcnow(),
        }

    async def _optimize_cross_platform_allocation(
        self,
        firm_id: UUID,
        campaigns: list,
    ) -> dict[str, Any]:
        """Optimize budget allocation across all platforms and campaigns."""
        try:
            # Get firm's total marketing budget
            firm_result = await self.db.execute(
                "SELECT marketing_budget FROM law_firms WHERE id = :firm_id",
                {"firm_id": firm_id},
            )

            firm = firm_result.fetchone()
            if not firm or not firm.marketing_budget:
                return {"status": "no_budget_data"}

            total_budget = float(firm.marketing_budget)

            # Calculate performance scores for all campaigns
            campaign_scores = {}
            for campaign in campaigns:
                performance = await self._monitor_campaign_performance(campaign)
                metrics = performance["current_metrics"]

                # Calculate ROI-based score
                total_cost = metrics.get("total_cost", 1)
                total_conversions = metrics.get("total_conversions", 0)

                if total_cost > 0:
                    # Estimate revenue per conversion (this would be practice area specific)
                    avg_case_value = await self._estimate_avg_case_value(
                        campaign.practice_areas,
                    )
                    estimated_revenue = (
                        total_conversions * avg_case_value * 0.4
                    )  # Assume 40% fee
                    roi = (
                        (estimated_revenue - total_cost) / total_cost
                        if total_cost > 0
                        else 0
                    )
                    campaign_scores[str(campaign.id)] = max(roi, 0)
                else:
                    campaign_scores[str(campaign.id)] = 0

            # Reallocate budget based on ROI scores
            total_score = sum(campaign_scores.values())
            if total_score > 0:
                budget_recommendations = {}
                for campaign_id, score in campaign_scores.items():
                    recommended_allocation = (
                        (score / total_score) * total_budget * 0.3
                    )  # 30% of total budget for campaigns
                    budget_recommendations[campaign_id] = recommended_allocation

                return {
                    "status": "optimization_completed",
                    "total_marketing_budget": total_budget,
                    "campaign_roi_scores": campaign_scores,
                    "recommended_allocations": budget_recommendations,
                    "optimization_basis": "roi_weighted_allocation",
                }
            else:
                return {"status": "insufficient_performance_data"}

        except Exception as e:
            logger.error(f"Error in cross-platform optimization: {e}")
            return {"status": "error", "error": str(e)}

    async def _estimate_avg_case_value(self, practice_areas: list) -> float:
        """Estimate average case value based on practice areas."""
        # Industry averages by practice area
        practice_area_values = {
            PracticeArea.PERSONAL_INJURY: 50000,
            PracticeArea.MEDICAL_MALPRACTICE: 100000,
            PracticeArea.CLASS_ACTION: 200000,
            PracticeArea.FAMILY_LAW: 15000,
            PracticeArea.CRIMINAL_DEFENSE: 10000,
            PracticeArea.ESTATE_PLANNING: 5000,
            PracticeArea.CORPORATE: 25000,
            PracticeArea.REAL_ESTATE: 8000,
        }

        if not practice_areas:
            return 25000  # Default average

        total_value = sum(
            practice_area_values.get(area, 25000) for area in practice_areas
        )
        return total_value / len(practice_areas)

    async def _calculate_expected_impact(
        self,
        optimization_actions: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Calculate expected impact of optimization actions."""
        expected_improvements = {
            "cost_reduction_percentage": 0,
            "conversion_rate_improvement": 0,
            "roi_improvement_percentage": 0,
        }

        for action in optimization_actions:
            if action["type"] == "budget_reallocation":
                # Budget optimization typically improves ROI by 10-20%
                expected_improvements["roi_improvement_percentage"] += 15
            elif action["type"] == "bid_adjustment":
                # Bid adjustments can reduce costs by 5-15%
                if action.get("bid_adjustment_percentage", 0) < 0:  # Reducing bids
                    expected_improvements["cost_reduction_percentage"] += (
                        abs(action["bid_adjustment_percentage"]) * 0.5
                    )
            elif action["type"] == "targeting_optimization":
                # Targeting improvements typically boost conversion rates by 10-25%
                expected_improvements["conversion_rate_improvement"] += 20
            elif action["type"] == "creative_optimization":
                # Creative improvements can boost CTR and conversions by 15-30%
                expected_improvements["conversion_rate_improvement"] += 25

        return expected_improvements

    async def _log_optimization_action(
        self,
        campaign,
        optimization_result: dict[str, Any],
    ) -> None:
        """Log optimization actions for tracking and analysis."""
        try:
            # Store optimization prediction record
            prediction = CampaignOptimizationPrediction(
                firm_id=campaign.firm_id,
                campaign_id=campaign.id,
                model_version="1.0",
                optimization_strategy=OptimizationStrategy.MAXIMIZE_ROI,
                predicted_roi=optimization_result.get("expected_impact", {}).get(
                    "roi_improvement_percentage",
                    0,
                )
                / 100,
                recommended_targeting_changes={
                    "actions": optimization_result["optimization_actions"],
                },
                status=PredictionStatus.COMPLETED,
            )

            self.db.add(prediction)
            await self.db.commit()

            logger.info(f"Logged optimization for campaign {campaign.id}")

        except Exception as e:
            logger.error(f"Error logging optimization action: {e}")

    async def generate_optimization_report(
        self,
        firm_id: UUID,
        days: int = 30,
    ) -> dict[str, Any]:
        """Generate comprehensive optimization performance report."""
        try:
            # Get optimization history
            result = await self.db.execute(
                """
                SELECT
                    c.name as campaign_name,
                    c.practice_areas,
                    cop.predicted_roi,
                    cop.actual_roi,
                    cop.recommended_daily_budget,
                    cop.prediction_accuracy,
                    cop.created_at
                FROM campaign_optimization_predictions cop
                JOIN legal_campaigns c ON cop.campaign_id = c.id
                WHERE c.firm_id = :firm_id
                AND cop.created_at >= NOW() - INTERVAL ':days days'
                ORDER BY cop.created_at DESC
                """,
                {"firm_id": firm_id, "days": days},
            )

            optimizations = result.fetchall()

            if not optimizations:
                return {"status": "no_optimization_data", "period_days": days}

            # Calculate summary metrics
            total_optimizations = len(optimizations)
            avg_accuracy = (
                sum(opt.prediction_accuracy or 0 for opt in optimizations)
                / total_optimizations
            )
            avg_roi_improvement = (
                sum(opt.actual_roi or 0 for opt in optimizations) / total_optimizations
            )

            # Group by practice area
            practice_area_performance = {}
            for opt in optimizations:
                for practice_area in opt.practice_areas or []:
                    if practice_area not in practice_area_performance:
                        practice_area_performance[practice_area] = []
                    practice_area_performance[practice_area].append(
                        {
                            "predicted_roi": opt.predicted_roi,
                            "actual_roi": opt.actual_roi,
                            "accuracy": opt.prediction_accuracy,
                        },
                    )

            return {
                "firm_id": firm_id,
                "report_period_days": days,
                "summary": {
                    "total_optimizations": total_optimizations,
                    "average_prediction_accuracy": avg_accuracy,
                    "average_roi_improvement": avg_roi_improvement,
                },
                "practice_area_performance": practice_area_performance,
                "recent_optimizations": [
                    {
                        "campaign_name": opt.campaign_name,
                        "predicted_roi": opt.predicted_roi,
                        "actual_roi": opt.actual_roi,
                        "accuracy": opt.prediction_accuracy,
                        "date": opt.created_at,
                    }
                    for opt in optimizations[:10]  # Last 10 optimizations
                ],
                "generated_at": datetime.utcnow(),
            }

        except Exception as e:
            logger.error(f"Error generating optimization report: {e}")
            raise
