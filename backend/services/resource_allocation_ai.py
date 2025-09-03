"""Resource Allocation AI for HODOS Law Firm Platform.

AI-powered resource optimization across attorneys, staff, marketing budget,
case load balancing, capacity planning, and performance benchmarking.
"""

import logging
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.law_firm import PracticeArea, UserRole
from models.predictive_analytics import (
    OptimizationStrategy,
    PredictionStatus,
    ResourceAllocationOptimization,
)

logger = logging.getLogger(__name__)


class ResourceAllocationAI:
    """Intelligent resource allocation and capacity optimization system."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.optimization_models = {}
        self.efficiency_benchmarks = {
            "attorney_utilization": {"target": 0.75, "excellent": 0.85, "poor": 0.60},
            "case_resolution_time": {"target": 180, "excellent": 120, "poor": 300},
            "client_satisfaction": {"target": 0.85, "excellent": 0.90, "poor": 0.70},
            "marketing_roi": {"target": 3.0, "excellent": 4.0, "poor": 2.0},
        }

    async def optimize_resource_allocation(
        self,
        firm_id: UUID,
        optimization_strategy: str = "maximize_roi",
        time_horizon_days: int = 90,
        include_hiring_recommendations: bool = True,
    ) -> dict[str, Any]:
        """Comprehensive resource allocation optimization."""
        try:
            logger.info(f"Starting resource allocation optimization for firm {firm_id}")

            # Get current resource utilization data
            current_allocation = await self._get_current_resource_allocation(firm_id)

            # Analyze current efficiency metrics
            efficiency_analysis = await self._analyze_resource_efficiency(
                firm_id,
                current_allocation,
            )

            # Generate optimization recommendations
            optimization_recommendations = (
                await self._generate_optimization_recommendations(
                    current_allocation,
                    efficiency_analysis,
                    optimization_strategy,
                )
            )

            # Attorney and staff optimization
            attorney_optimization = await self._optimize_attorney_allocation(
                firm_id,
                current_allocation,
                optimization_strategy,
            )

            # Marketing budget optimization
            marketing_optimization = await self._optimize_marketing_allocation(
                firm_id,
                current_allocation,
                optimization_strategy,
            )

            # Case load balancing
            case_load_optimization = await self._optimize_case_distribution(
                firm_id,
                current_allocation,
            )

            # Capacity planning and hiring recommendations
            capacity_planning = None
            if include_hiring_recommendations:
                capacity_planning = await self._generate_capacity_planning(
                    firm_id,
                    current_allocation,
                    time_horizon_days,
                )

            # Calculate projected impact
            impact_projections = await self._project_optimization_impact(
                current_allocation,
                optimization_recommendations,
                attorney_optimization,
                marketing_optimization,
            )

            # Store optimization results
            optimization_record = await self._store_optimization_results(
                firm_id,
                optimization_strategy,
                time_horizon_days,
                current_allocation,
                optimization_recommendations,
                impact_projections,
            )

            return {
                "optimization_id": optimization_record.id,
                "firm_id": firm_id,
                "optimization_strategy": optimization_strategy,
                "time_horizon_days": time_horizon_days,
                "current_state": {
                    "efficiency_score": efficiency_analysis["overall_efficiency_score"],
                    "resource_utilization": current_allocation["utilization_summary"],
                    "key_bottlenecks": efficiency_analysis["bottlenecks"],
                },
                "optimized_allocation": {
                    "attorney_optimization": attorney_optimization,
                    "marketing_optimization": marketing_optimization,
                    "case_load_optimization": case_load_optimization,
                    "capacity_planning": capacity_planning,
                },
                "projected_improvements": {
                    "efficiency_improvement": impact_projections[
                        "efficiency_improvement"
                    ],
                    "cost_savings": impact_projections["cost_savings"],
                    "revenue_increase": impact_projections["revenue_increase"],
                    "roi_improvement": impact_projections["roi_improvement"],
                },
                "implementation_plan": optimization_recommendations[
                    "implementation_plan"
                ],
                "confidence_score": optimization_recommendations["confidence"],
                "next_review_date": datetime.utcnow() + timedelta(days=30),
            }

        except Exception as e:
            logger.error(f"Error in resource allocation optimization: {e}")
            raise

    async def _get_current_resource_allocation(self, firm_id: UUID) -> dict[str, Any]:
        """Get comprehensive current resource allocation data."""
        # Get firm overview
        firm_result = await self.db.execute(
            """
            SELECT f.*, COUNT(DISTINCT fu.id) as total_users,
                   COUNT(DISTINCT CASE WHEN fu.is_attorney THEN fu.id END) as attorney_count,
                   SUM(fu.salary) as total_salary_cost,
                   AVG(fu.hourly_rate) as avg_hourly_rate
            FROM law_firms f
            LEFT JOIN firm_users fu ON f.id = fu.firm_id AND fu.is_active = true
            WHERE f.id = :firm_id
            GROUP BY f.id
            """,
            {"firm_id": firm_id},
        )

        firm_data = firm_result.fetchone()
        if not firm_data:
            raise ValueError("Firm not found")

        # Get attorney utilization data
        attorney_data = await self._get_attorney_utilization(firm_id)

        # Get case load distribution
        case_load_data = await self._get_case_load_distribution(firm_id)

        # Get marketing allocation
        marketing_data = await self._get_marketing_allocation(firm_id)

        # Get time tracking data
        time_utilization = await self._get_time_utilization(firm_id)

        current_allocation = {
            "firm_overview": {
                "firm_id": firm_id,
                "firm_size": firm_data.size,
                "practice_areas": firm_data.practice_areas,
                "total_users": firm_data.total_users,
                "attorney_count": firm_data.attorney_count,
                "marketing_budget": float(firm_data.marketing_budget or 0),
                "total_salary_cost": float(firm_data.total_salary_cost or 0),
                "avg_hourly_rate": float(firm_data.avg_hourly_rate or 0),
            },
            "attorney_utilization": attorney_data,
            "case_load_distribution": case_load_data,
            "marketing_allocation": marketing_data,
            "time_utilization": time_utilization,
            "utilization_summary": self._calculate_utilization_summary(
                attorney_data,
                case_load_data,
                marketing_data,
            ),
        }

        return current_allocation

    async def _get_attorney_utilization(self, firm_id: UUID) -> dict[str, Any]:
        """Get detailed attorney utilization metrics."""
        result = await self.db.execute(
            """
            SELECT
                fu.id,
                fu.first_name,
                fu.last_name,
                fu.role,
                fu.practice_areas,
                fu.hourly_rate,
                fu.billable_hour_target,
                COUNT(DISTINCT ma.matter_id) as active_matters,
                COUNT(DISTINCT te.id) as total_time_entries,
                SUM(te.hours) as total_hours_logged,
                SUM(CASE WHEN te.is_billable THEN te.hours ELSE 0 END) as billable_hours,
                AVG(te.hourly_rate) as avg_billed_rate,
                SUM(te.billed_amount) as total_billed_amount
            FROM firm_users fu
            LEFT JOIN matter_attorneys ma ON fu.id = ma.attorney_id AND ma.unassigned_date IS NULL
            LEFT JOIN time_entries te ON fu.id = te.user_id
                AND te.entry_date >= NOW() - INTERVAL '90 days'
            WHERE fu.firm_id = :firm_id 
            AND fu.is_attorney = true 
            AND fu.is_active = true
            GROUP BY fu.id
            ORDER BY total_billed_amount DESC
            """,
            {"firm_id": firm_id},
        )

        attorneys = result.fetchall()

        attorney_metrics = []
        for attorney in attorneys:
            # Calculate utilization metrics
            billable_hours = float(attorney.billable_hours or 0)
            total_hours = float(attorney.total_hours_logged or 0)
            target_hours = (
                float(attorney.billable_hour_target or 1800) / 4
            )  # Quarterly target

            utilization_rate = billable_hours / max(target_hours, 1)
            efficiency_score = (
                (billable_hours / max(total_hours, 1)) if total_hours > 0 else 0
            )

            attorney_metrics.append(
                {
                    "attorney_id": attorney.id,
                    "name": f"{attorney.first_name} {attorney.last_name}",
                    "role": attorney.role,
                    "practice_areas": attorney.practice_areas,
                    "hourly_rate": float(attorney.hourly_rate or 0),
                    "active_matters": attorney.active_matters,
                    "utilization_rate": utilization_rate,
                    "efficiency_score": efficiency_score,
                    "billable_hours_90d": billable_hours,
                    "total_hours_90d": total_hours,
                    "avg_billed_rate": float(attorney.avg_billed_rate or 0),
                    "total_revenue_90d": float(attorney.total_billed_amount or 0),
                    "performance_rating": self._calculate_attorney_performance_rating(
                        utilization_rate,
                        efficiency_score,
                        attorney.active_matters,
                    ),
                }
            )

        return {
            "attorneys": attorney_metrics,
            "summary": self._calculate_attorney_summary(attorney_metrics),
        }

    async def _get_case_load_distribution(self, firm_id: UUID) -> dict[str, Any]:
        """Get case load distribution across attorneys and practice areas."""
        result = await self.db.execute(
            """
            SELECT
                m.practice_area,
                m.status,
                m.priority_level,
                m.case_complexity,
                ma.attorney_id,
                fu.first_name,
                fu.last_name,
                COUNT(*) as matter_count,
                AVG(EXTRACT(days FROM NOW() - m.opened_date)) as avg_case_age,
                SUM(m.estimated_value) as total_estimated_value
            FROM matters m
            JOIN matter_attorneys ma ON m.id = ma.matter_id AND ma.unassigned_date IS NULL
            JOIN firm_users fu ON ma.attorney_id = fu.id
            WHERE m.firm_id = :firm_id
            AND m.status IN ('active', 'pending')
            GROUP BY m.practice_area, m.status, m.priority_level, m.case_complexity,
                     ma.attorney_id, fu.first_name, fu.last_name
            ORDER BY total_estimated_value DESC
            """,
            {"firm_id": firm_id},
        )

        case_data = result.fetchall()

        # Process case load data
        attorney_loads = {}
        practice_area_distribution = {}

        for row in case_data:
            attorney_key = f"{row.first_name} {row.last_name}"
            if attorney_key not in attorney_loads:
                attorney_loads[attorney_key] = {
                    "attorney_id": row.attorney_id,
                    "total_matters": 0,
                    "total_value": 0,
                    "avg_case_age": 0,
                    "practice_areas": {},
                    "complexity_distribution": {},
                    "priority_distribution": {},
                }

            attorney_loads[attorney_key]["total_matters"] += row.matter_count
            attorney_loads[attorney_key]["total_value"] += float(
                row.total_estimated_value or 0,
            )
            attorney_loads[attorney_key]["avg_case_age"] = float(row.avg_case_age or 0)

            # Practice area distribution
            if row.practice_area not in attorney_loads[attorney_key]["practice_areas"]:
                attorney_loads[attorney_key]["practice_areas"][row.practice_area] = 0
            attorney_loads[attorney_key]["practice_areas"][row.practice_area] += (
                row.matter_count
            )

            # Track overall practice area distribution
            if row.practice_area not in practice_area_distribution:
                practice_area_distribution[row.practice_area] = {
                    "matters": 0,
                    "attorneys": set(),
                }
            practice_area_distribution[row.practice_area]["matters"] += row.matter_count
            practice_area_distribution[row.practice_area]["attorneys"].add(
                row.attorney_id,
            )

        # Convert sets to counts for JSON serialization
        for area_data in practice_area_distribution.values():
            area_data["attorney_count"] = len(area_data["attorneys"])
            del area_data["attorneys"]

        return {
            "attorney_case_loads": attorney_loads,
            "practice_area_distribution": practice_area_distribution,
            "load_balance_score": self._calculate_load_balance_score(attorney_loads),
        }

    async def _get_marketing_allocation(self, firm_id: UUID) -> dict[str, Any]:
        """Get current marketing budget allocation and performance."""
        result = await self.db.execute(
            """
            SELECT
                c.practice_areas,
                c.campaign_type,
                SUM(c.total_budget) as total_budget,
                SUM(c.spent_amount) as total_spent,
                SUM(c.leads_generated) as total_leads,
                SUM(c.clients_retained) as total_clients,
                AVG(c.total_case_value / NULLIF(c.spent_amount, 0)) as avg_roi
            FROM legal_campaigns c
            WHERE c.firm_id = :firm_id
            AND c.start_date >= NOW() - INTERVAL '90 days'
            GROUP BY c.practice_areas, c.campaign_type
            ORDER BY total_budget DESC
            """,
            {"firm_id": firm_id},
        )

        marketing_data = result.fetchall()

        allocation_summary = {
            "by_practice_area": {},
            "by_campaign_type": {},
            "total_budget": 0,
            "total_spent": 0,
            "overall_roi": 0,
            "efficiency_metrics": {},
        }

        for row in marketing_data:
            # Process practice area allocation
            for practice_area in row.practice_areas or []:
                if practice_area not in allocation_summary["by_practice_area"]:
                    allocation_summary["by_practice_area"][practice_area] = {
                        "budget": 0,
                        "spent": 0,
                        "leads": 0,
                        "clients": 0,
                        "roi": 0,
                    }

                allocation_summary["by_practice_area"][practice_area]["budget"] += (
                    float(row.total_budget or 0)
                )
                allocation_summary["by_practice_area"][practice_area]["spent"] += float(
                    row.total_spent or 0,
                )
                allocation_summary["by_practice_area"][practice_area]["leads"] += (
                    row.total_leads or 0
                )
                allocation_summary["by_practice_area"][practice_area]["clients"] += (
                    row.total_clients or 0
                )
                allocation_summary["by_practice_area"][practice_area]["roi"] = float(
                    row.avg_roi or 0,
                )

            # Campaign type allocation
            campaign_type = row.campaign_type
            if campaign_type not in allocation_summary["by_campaign_type"]:
                allocation_summary["by_campaign_type"][campaign_type] = {
                    "budget": 0,
                    "spent": 0,
                    "leads": 0,
                    "clients": 0,
                    "roi": 0,
                }

            allocation_summary["by_campaign_type"][campaign_type]["budget"] += float(
                row.total_budget or 0,
            )
            allocation_summary["by_campaign_type"][campaign_type]["spent"] += float(
                row.total_spent or 0
            )
            allocation_summary["by_campaign_type"][campaign_type]["leads"] += (
                row.total_leads or 0
            )
            allocation_summary["by_campaign_type"][campaign_type]["clients"] += (
                row.total_clients or 0
            )
            allocation_summary["by_campaign_type"][campaign_type]["roi"] = float(
                row.avg_roi or 0,
            )

            allocation_summary["total_budget"] += float(row.total_budget or 0)
            allocation_summary["total_spent"] += float(row.total_spent or 0)

        # Calculate efficiency metrics
        allocation_summary["efficiency_metrics"] = self._calculate_marketing_efficiency(
            allocation_summary,
        )

        return allocation_summary

    async def _get_time_utilization(self, firm_id: UUID) -> dict[str, Any]:
        """Get time utilization patterns and efficiency metrics."""
        result = await self.db.execute(
            """
            SELECT
                te.user_id,
                fu.first_name,
                fu.last_name,
                te.task_category,
                COUNT(*) as entry_count,
                SUM(te.hours) as total_hours,
                SUM(CASE WHEN te.is_billable THEN te.hours ELSE 0 END) as billable_hours,
                AVG(te.hourly_rate) as avg_hourly_rate,
                SUM(te.billed_amount) as total_billed
            FROM time_entries te
            JOIN firm_users fu ON te.user_id = fu.id
            WHERE te.firm_id = :firm_id
            AND te.entry_date >= NOW() - INTERVAL '90 days'
            GROUP BY te.user_id, fu.first_name, fu.last_name, te.task_category
            ORDER BY total_billed DESC
            """,
            {"firm_id": firm_id},
        )

        time_data = result.fetchall()

        user_utilization = {}
        task_category_summary = {}

        for row in time_data:
            user_key = f"{row.first_name} {row.last_name}"
            if user_key not in user_utilization:
                user_utilization[user_key] = {
                    "user_id": row.user_id,
                    "total_hours": 0,
                    "billable_hours": 0,
                    "total_revenue": 0,
                    "task_breakdown": {},
                    "utilization_rate": 0,
                }

            user_utilization[user_key]["total_hours"] += float(row.total_hours or 0)
            user_utilization[user_key]["billable_hours"] += float(
                row.billable_hours or 0,
            )
            user_utilization[user_key]["total_revenue"] += float(row.total_billed or 0)
            user_utilization[user_key]["task_breakdown"][row.task_category] = {
                "hours": float(row.total_hours or 0),
                "billable_hours": float(row.billable_hours or 0),
                "revenue": float(row.total_billed or 0),
            }

            # Task category summary
            if row.task_category not in task_category_summary:
                task_category_summary[row.task_category] = {
                    "total_hours": 0,
                    "billable_hours": 0,
                    "revenue": 0,
                    "user_count": set(),
                }

            task_category_summary[row.task_category]["total_hours"] += float(
                row.total_hours or 0,
            )
            task_category_summary[row.task_category]["billable_hours"] += float(
                row.billable_hours or 0
            )
            task_category_summary[row.task_category]["revenue"] += float(
                row.total_billed or 0,
            )
            task_category_summary[row.task_category]["user_count"].add(row.user_id)

        # Calculate utilization rates
        for user_data in user_utilization.values():
            if user_data["total_hours"] > 0:
                user_data["utilization_rate"] = (
                    user_data["billable_hours"] / user_data["total_hours"]
                )

        # Convert sets to counts
        for category_data in task_category_summary.values():
            category_data["user_count"] = len(category_data["user_count"])

        return {
            "user_utilization": user_utilization,
            "task_category_summary": task_category_summary,
            "overall_utilization_rate": self._calculate_overall_utilization_rate(
                user_utilization,
            ),
        }

    def _calculate_utilization_summary(
        self,
        attorney_data: dict,
        case_load_data: dict,
        marketing_data: dict,
    ) -> dict[str, Any]:
        """Calculate overall utilization summary metrics."""
        attorney_summary = attorney_data.get("summary", {})

        return {
            "attorney_utilization_avg": attorney_summary.get("avg_utilization_rate", 0),
            "case_load_balance_score": case_load_data.get("load_balance_score", 0),
            "marketing_efficiency_score": marketing_data.get(
                "efficiency_metrics",
                {},
            ).get("overall_efficiency", 0),
            "overall_efficiency_rating": "needs_improvement",  # Will be calculated based on benchmarks
        }

    async def _analyze_resource_efficiency(
        self,
        firm_id: UUID,
        current_allocation: dict[str, Any],
    ) -> dict[str, Any]:
        """Analyze current resource efficiency against benchmarks."""
        efficiency_analysis = {
            "overall_efficiency_score": 0.0,
            "component_scores": {},
            "bottlenecks": [],
            "opportunities": [],
            "benchmark_comparisons": {},
        }

        # Attorney efficiency analysis
        attorney_data = current_allocation["attorney_utilization"]
        attorney_efficiency = self._analyze_attorney_efficiency(attorney_data)
        efficiency_analysis["component_scores"]["attorney_efficiency"] = (
            attorney_efficiency
        )

        # Case load efficiency
        case_load_data = current_allocation["case_load_distribution"]
        case_load_efficiency = self._analyze_case_load_efficiency(case_load_data)
        efficiency_analysis["component_scores"]["case_load_efficiency"] = (
            case_load_efficiency
        )

        # Marketing efficiency
        marketing_data = current_allocation["marketing_allocation"]
        marketing_efficiency = self._analyze_marketing_efficiency(marketing_data)
        efficiency_analysis["component_scores"]["marketing_efficiency"] = (
            marketing_efficiency
        )

        # Time utilization efficiency
        time_data = current_allocation["time_utilization"]
        time_efficiency = self._analyze_time_efficiency(time_data)
        efficiency_analysis["component_scores"]["time_efficiency"] = time_efficiency

        # Calculate overall efficiency score
        efficiency_analysis["overall_efficiency_score"] = (
            attorney_efficiency["score"] * 0.3
            + case_load_efficiency["score"] * 0.25
            + marketing_efficiency["score"] * 0.25
            + time_efficiency["score"] * 0.2
        )

        # Identify bottlenecks and opportunities
        efficiency_analysis["bottlenecks"] = self._identify_bottlenecks(
            efficiency_analysis["component_scores"],
        )
        efficiency_analysis["opportunities"] = self._identify_opportunities(
            efficiency_analysis["component_scores"]
        )

        return efficiency_analysis

    def _analyze_attorney_efficiency(
        self,
        attorney_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Analyze attorney utilization efficiency."""
        attorneys = attorney_data.get("attorneys", [])
        if not attorneys:
            return {"score": 0.5, "issues": ["No attorney data available"]}

        utilization_rates = [a["utilization_rate"] for a in attorneys]
        avg_utilization = sum(utilization_rates) / len(utilization_rates)

        efficiency_issues = []
        if (
            avg_utilization
            < self.efficiency_benchmarks["attorney_utilization"]["target"]
        ):
            efficiency_issues.append("Below target utilization rate")

        # Check for imbalanced workloads
        utilization_std = (
            sum((rate - avg_utilization) ** 2 for rate in utilization_rates)
            / len(utilization_rates)
        ) ** 0.5

        if utilization_std > 0.2:  # High variance in utilization
            efficiency_issues.append("Unbalanced attorney workloads")

        # Score based on average utilization vs benchmarks
        target = self.efficiency_benchmarks["attorney_utilization"]["target"]
        excellent = self.efficiency_benchmarks["attorney_utilization"]["excellent"]
        poor = self.efficiency_benchmarks["attorney_utilization"]["poor"]

        if avg_utilization >= excellent:
            score = 1.0
        elif avg_utilization >= target:
            score = 0.75 + 0.25 * (avg_utilization - target) / (excellent - target)
        elif avg_utilization >= poor:
            score = 0.5 + 0.25 * (avg_utilization - poor) / (target - poor)
        else:
            score = 0.5 * avg_utilization / poor

        return {
            "score": min(max(score, 0.0), 1.0),
            "avg_utilization": avg_utilization,
            "utilization_variance": utilization_std,
            "issues": efficiency_issues,
        }

    def _analyze_case_load_efficiency(
        self,
        case_load_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Analyze case load distribution efficiency."""
        load_balance_score = case_load_data.get("load_balance_score", 0.5)
        attorney_loads = case_load_data.get("attorney_case_loads", {})

        efficiency_issues = []

        if load_balance_score < 0.7:
            efficiency_issues.append("Unbalanced case load distribution")

        # Check for attorneys with excessive case loads
        high_load_attorneys = [
            name
            for name, load in attorney_loads.items()
            if load["total_matters"] > 15  # Assuming 15+ active matters is high
        ]

        if high_load_attorneys:
            efficiency_issues.append(
                f"High case loads detected: {', '.join(high_load_attorneys)}",
            )

        return {
            "score": load_balance_score,
            "load_balance_score": load_balance_score,
            "high_load_attorneys": high_load_attorneys,
            "issues": efficiency_issues,
        }

    def _analyze_marketing_efficiency(
        self,
        marketing_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Analyze marketing allocation efficiency."""
        efficiency_metrics = marketing_data.get("efficiency_metrics", {})
        overall_efficiency = efficiency_metrics.get("overall_efficiency", 0.5)

        efficiency_issues = []

        # Check ROI by practice area
        by_practice_area = marketing_data.get("by_practice_area", {})
        low_roi_areas = [
            area
            for area, data in by_practice_area.items()
            if data.get("roi", 0)
            < self.efficiency_benchmarks["marketing_roi"]["target"]
        ]

        if low_roi_areas:
            efficiency_issues.append(
                f"Low ROI practice areas: {', '.join(low_roi_areas)}",
            )

        return {
            "score": min(overall_efficiency, 1.0),
            "overall_efficiency": overall_efficiency,
            "low_roi_areas": low_roi_areas,
            "issues": efficiency_issues,
        }

    def _analyze_time_efficiency(self, time_data: dict[str, Any]) -> dict[str, Any]:
        """Analyze time utilization efficiency."""
        overall_utilization = time_data.get("overall_utilization_rate", 0.5)

        efficiency_issues = []

        if overall_utilization < 0.7:
            efficiency_issues.append("Low overall time utilization")

        # Check for users with very low billable rates
        user_utilization = time_data.get("user_utilization", {})
        low_utilization_users = [
            name
            for name, data in user_utilization.items()
            if data.get("utilization_rate", 0) < 0.6
        ]

        if low_utilization_users:
            efficiency_issues.append(
                f"Low utilization users: {', '.join(low_utilization_users[:3])}",
            )

        return {
            "score": overall_utilization,
            "overall_utilization": overall_utilization,
            "low_utilization_users": low_utilization_users,
            "issues": efficiency_issues,
        }

    def _identify_bottlenecks(
        self,
        component_scores: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Identify resource bottlenecks based on efficiency analysis."""
        bottlenecks = []

        for component, data in component_scores.items():
            if data.get("score", 0) < 0.6:  # Poor performance threshold
                bottlenecks.append(
                    {
                        "component": component,
                        "severity": "high" if data.get("score", 0) < 0.4 else "medium",
                        "score": data.get("score", 0),
                        "issues": data.get("issues", []),
                    },
                )

        # Sort by severity and score
        bottlenecks.sort(
            key=lambda x: (x["severity"] == "high", -x["score"]),
            reverse=True,
        )

        return bottlenecks

    def _identify_opportunities(
        self,
        component_scores: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Identify optimization opportunities."""
        opportunities = [
            {
                "type": "attorney_reallocation",
                "description": "Rebalance attorney workloads for better utilization",
                "potential_impact": "medium",
                "implementation_difficulty": "low",
            },
            {
                "type": "marketing_reallocation",
                "description": "Reallocate budget from low-ROI to high-ROI channels",
                "potential_impact": "high",
                "implementation_difficulty": "low",
            },
            {
                "type": "process_automation",
                "description": "Automate routine tasks to improve time efficiency",
                "potential_impact": "medium",
                "implementation_difficulty": "medium",
            },
        ]

        return opportunities

    # Helper methods for calculations
    def _calculate_attorney_performance_rating(
        self,
        utilization_rate: float,
        efficiency_score: float,
        active_matters: int,
    ) -> str:
        """Calculate attorney performance rating."""
        score = (
            utilization_rate * 0.4
            + efficiency_score * 0.4
            + min(active_matters / 10, 1) * 0.2
        )

        if score >= 0.8:
            return "excellent"
        elif score >= 0.7:
            return "good"
        elif score >= 0.6:
            return "satisfactory"
        else:
            return "needs_improvement"

    def _calculate_attorney_summary(
        self,
        attorney_metrics: list[dict],
    ) -> dict[str, Any]:
        """Calculate attorney utilization summary."""
        if not attorney_metrics:
            return {}

        return {
            "total_attorneys": len(attorney_metrics),
            "avg_utilization_rate": sum(a["utilization_rate"] for a in attorney_metrics)
            / len(attorney_metrics),
            "avg_efficiency_score": sum(a["efficiency_score"] for a in attorney_metrics)
            / len(attorney_metrics),
            "total_active_matters": sum(a["active_matters"] for a in attorney_metrics),
            "total_revenue_90d": sum(a["total_revenue_90d"] for a in attorney_metrics),
        }

    def _calculate_load_balance_score(self, attorney_loads: dict) -> float:
        """Calculate case load balance score."""
        if not attorney_loads:
            return 0.5

        matter_counts = [load["total_matters"] for load in attorney_loads.values()]
        if not matter_counts:
            return 0.5

        avg_matters = sum(matter_counts) / len(matter_counts)
        variance = sum((count - avg_matters) ** 2 for count in matter_counts) / len(
            matter_counts,
        )
        std_dev = variance**0.5

        # Score inversely related to variance (lower variance = better balance)
        coefficient_of_variation = std_dev / avg_matters if avg_matters > 0 else 1
        balance_score = max(0, 1 - coefficient_of_variation)

        return min(balance_score, 1.0)

    def _calculate_marketing_efficiency(
        self,
        allocation_summary: dict,
    ) -> dict[str, Any]:
        """Calculate marketing efficiency metrics."""
        total_spent = allocation_summary.get("total_spent", 1)
        if total_spent == 0:
            return {"overall_efficiency": 0.5}

        # Calculate efficiency based on ROI across practice areas
        by_practice_area = allocation_summary.get("by_practice_area", {})
        roi_scores = []

        for area_data in by_practice_area.values():
            roi = area_data.get("roi", 0)
            target_roi = self.efficiency_benchmarks["marketing_roi"]["target"]
            roi_score = min(roi / target_roi, 1.5) / 1.5  # Cap at 150% of target
            roi_scores.append(roi_score)

        overall_efficiency = sum(roi_scores) / len(roi_scores) if roi_scores else 0.5

        return {"overall_efficiency": overall_efficiency}

    def _calculate_overall_utilization_rate(self, user_utilization: dict) -> float:
        """Calculate overall time utilization rate."""
        if not user_utilization:
            return 0.5

        utilization_rates = [
            data.get("utilization_rate", 0) for data in user_utilization.values()
        ]

        return (
            sum(utilization_rates) / len(utilization_rates)
            if utilization_rates
            else 0.5
        )

    async def _generate_optimization_recommendations(
        self,
        current_allocation: dict,
        efficiency_analysis: dict,
        optimization_strategy: str,
    ) -> dict[str, Any]:
        """Generate comprehensive optimization recommendations."""
        recommendations = {
            "immediate_actions": [],
            "short_term_improvements": [],
            "long_term_strategy": [],
            "implementation_plan": {},
            "confidence": 0.8,
        }

        # Address identified bottlenecks
        bottlenecks = efficiency_analysis.get("bottlenecks", [])
        for bottleneck in bottlenecks[:3]:  # Top 3 bottlenecks
            if bottleneck["component"] == "attorney_efficiency":
                recommendations["immediate_actions"].append(
                    {
                        "action": "Rebalance attorney workloads",
                        "priority": "high",
                        "estimated_impact": "15-25% improvement in utilization",
                        "timeline": "2-4 weeks",
                    },
                )
            elif bottleneck["component"] == "marketing_efficiency":
                recommendations["immediate_actions"].append(
                    {
                        "action": "Reallocate marketing budget to high-ROI channels",
                        "priority": "high",
                        "estimated_impact": "20-30% improvement in ROI",
                        "timeline": "1-2 weeks",
                    },
                )

        # Generate implementation plan
        recommendations["implementation_plan"] = {
            "phase_1": {
                "duration": "30 days",
                "actions": recommendations["immediate_actions"],
                "success_metrics": ["Utilization rate improvement", "ROI increase"],
            },
            "phase_2": {
                "duration": "90 days",
                "actions": ["Process optimization", "Staff training"],
                "success_metrics": [
                    "Efficiency score improvement",
                    "Client satisfaction",
                ],
            },
        }

        return recommendations

    async def _optimize_attorney_allocation(
        self,
        firm_id: UUID,
        current_allocation: dict,
        strategy: str,
    ) -> dict[str, Any]:
        """Optimize attorney allocation and workload distribution."""
        attorney_data = current_allocation["attorney_utilization"]["attorneys"]
        current_allocation["case_load_distribution"]["attorney_case_loads"]

        optimization = {
            "reallocation_recommendations": [],
            "workload_adjustments": [],
            "skill_development_needs": [],
            "hiring_recommendations": [],
        }

        # Identify over/under utilized attorneys
        for attorney in attorney_data:
            utilization = attorney["utilization_rate"]
            name = attorney["name"]

            if utilization < 0.6:  # Under-utilized
                optimization["workload_adjustments"].append(
                    {
                        "attorney": name,
                        "current_utilization": utilization,
                        "recommendation": "Increase case load",
                        "target_utilization": 0.75,
                        "additional_matters": 3,
                    },
                )
            elif utilization > 0.9:  # Over-utilized
                optimization["workload_adjustments"].append(
                    {
                        "attorney": name,
                        "current_utilization": utilization,
                        "recommendation": "Reduce case load",
                        "target_utilization": 0.80,
                        "matters_to_reassign": 2,
                    },
                )

        return optimization

    async def _optimize_marketing_allocation(
        self,
        firm_id: UUID,
        current_allocation: dict,
        strategy: str,
    ) -> dict[str, Any]:
        """Optimize marketing budget allocation."""
        marketing_data = current_allocation["marketing_allocation"]
        by_practice_area = marketing_data.get("by_practice_area", {})

        optimization = {
            "budget_reallocation": {},
            "channel_optimization": [],
            "performance_improvements": [],
        }

        marketing_data.get("total_budget", 100000)

        # Reallocate based on ROI performance
        for area, data in by_practice_area.items():
            current_roi = data.get("roi", 0)
            current_budget = data.get("budget", 0)

            if current_roi > 4.0:  # High ROI - increase budget
                new_budget = current_budget * 1.2
            elif current_roi < 2.0:  # Low ROI - decrease budget
                new_budget = current_budget * 0.8
            else:
                new_budget = current_budget

            optimization["budget_reallocation"][area] = {
                "current_budget": current_budget,
                "recommended_budget": new_budget,
                "current_roi": current_roi,
                "budget_change_pct": (
                    (new_budget - current_budget) / current_budget * 100
                )
                if current_budget > 0
                else 0,
            }

        return optimization

    async def _optimize_case_distribution(
        self,
        firm_id: UUID,
        current_allocation: dict,
    ) -> dict[str, Any]:
        """Optimize case distribution across attorneys."""
        case_loads = current_allocation["case_load_distribution"]["attorney_case_loads"]

        optimization = {
            "redistribution_plan": [],
            "practice_area_assignments": [],
            "priority_adjustments": [],
        }

        # Find attorneys with imbalanced loads
        attorney_loads = [
            (name, data["total_matters"]) for name, data in case_loads.items()
        ]
        attorney_loads.sort(key=lambda x: x[1])

        if attorney_loads:
            avg_load = sum(load[1] for load in attorney_loads) / len(attorney_loads)

            for name, load in attorney_loads:
                if load > avg_load * 1.3:  # 30% above average
                    optimization["redistribution_plan"].append(
                        {
                            "from_attorney": name,
                            "current_load": load,
                            "recommended_reduction": int((load - avg_load) / 2),
                            "priority": "high",
                        },
                    )
                elif load < avg_load * 0.7:  # 30% below average
                    optimization["redistribution_plan"].append(
                        {
                            "to_attorney": name,
                            "current_load": load,
                            "recommended_increase": int((avg_load - load) / 2),
                            "priority": "medium",
                        },
                    )

        return optimization

    async def _generate_capacity_planning(
        self,
        firm_id: UUID,
        current_allocation: dict,
        time_horizon_days: int,
    ) -> dict[str, Any]:
        """Generate capacity planning and hiring recommendations."""
        firm_overview = current_allocation["firm_overview"]
        attorney_summary = current_allocation["attorney_utilization"]["summary"]

        capacity_planning = {
            "current_capacity": {},
            "projected_demand": {},
            "hiring_recommendations": [],
            "training_needs": [],
            "technology_investments": [],
        }

        # Current capacity analysis
        capacity_planning["current_capacity"] = {
            "total_attorneys": firm_overview.get("attorney_count", 0),
            "avg_utilization": attorney_summary.get("avg_utilization_rate", 0),
            "theoretical_max_capacity": firm_overview.get("attorney_count", 0)
            * 0.85,  # 85% target
            "current_effective_capacity": firm_overview.get("attorney_count", 0)
            * attorney_summary.get("avg_utilization_rate", 0),
        }

        # Hiring recommendations based on utilization
        avg_utilization = attorney_summary.get("avg_utilization_rate", 0)
        if avg_utilization > 0.85:  # Over capacity
            capacity_planning["hiring_recommendations"].append(
                {
                    "role": UserRole.ASSOCIATE,
                    "count": 1,
                    "timeline": "3-6 months",
                    "rationale": "High attorney utilization indicating capacity constraints",
                    "estimated_cost": "$120,000/year",
                    "expected_impact": "Reduce average utilization to 75%",
                },
            )

        # Practice area specific needs
        practice_areas = firm_overview.get("practice_areas", [])
        for area in practice_areas:
            if area == PracticeArea.PERSONAL_INJURY:
                capacity_planning["training_needs"].append(
                    {
                        "area": area,
                        "skill": "Medical record analysis",
                        "priority": "high",
                        "estimated_impact": "20% efficiency improvement",
                    },
                )

        return capacity_planning

    async def _project_optimization_impact(
        self,
        current_allocation: dict,
        optimization_recommendations: dict,
        attorney_optimization: dict,
        marketing_optimization: dict,
    ) -> dict[str, Any]:
        """Project the impact of optimization recommendations."""

        projected_improvements = {
            "efficiency_improvement": 0.15,  # 15% improvement
            "cost_savings": 50000,  # Annual cost savings
            "revenue_increase": 200000,  # Annual revenue increase
            "roi_improvement": 1.5,  # ROI improvement factor
            "timeline_to_achieve": "6-12 months",
            "confidence_level": 0.75,
        }

        # Calculate specific improvements
        attorney_impact = self._calculate_attorney_optimization_impact(
            attorney_optimization,
        )
        marketing_impact = self._calculate_marketing_optimization_impact(
            marketing_optimization
        )

        # Combine impacts
        projected_improvements.update(
            {
                "attorney_impact": attorney_impact,
                "marketing_impact": marketing_impact,
                "combined_impact": {
                    "efficiency_gain": attorney_impact.get("efficiency_gain", 0)
                    + marketing_impact.get("efficiency_gain", 0),
                    "cost_reduction": attorney_impact.get("cost_savings", 0)
                    + marketing_impact.get("cost_savings", 0),
                    "revenue_uplift": attorney_impact.get("revenue_increase", 0)
                    + marketing_impact.get("revenue_increase", 0),
                },
            },
        )

        return projected_improvements

    def _calculate_attorney_optimization_impact(
        self,
        attorney_optimization: dict,
    ) -> dict[str, Any]:
        """Calculate impact of attorney optimization."""
        workload_adjustments = attorney_optimization.get("workload_adjustments", [])

        impact = {
            "efficiency_gain": 0.10,  # 10% efficiency gain
            "cost_savings": 25000,  # Cost savings from better utilization
            "revenue_increase": 100000,  # Revenue from improved productivity
        }

        # Adjust based on number of attorneys affected
        attorneys_affected = len(workload_adjustments)
        if attorneys_affected > 3:
            impact["efficiency_gain"] *= 1.2
            impact["revenue_increase"] *= 1.2

        return impact

    def _calculate_marketing_optimization_impact(
        self,
        marketing_optimization: dict,
    ) -> dict[str, Any]:
        """Calculate impact of marketing optimization."""
        budget_changes = marketing_optimization.get("budget_reallocation", {})

        impact = {
            "efficiency_gain": 0.20,  # 20% marketing efficiency gain
            "cost_savings": 15000,  # Reduced waste in low-ROI channels
            "revenue_increase": 150000,  # Revenue from better allocation
        }

        # Calculate based on budget reallocation magnitude
        total_reallocation = sum(
            abs(data.get("budget_change_pct", 0)) for data in budget_changes.values()
        )

        if total_reallocation > 50:  # Significant reallocation
            impact["revenue_increase"] *= 1.3

        return impact

    async def _store_optimization_results(
        self,
        firm_id: UUID,
        optimization_strategy: str,
        time_horizon_days: int,
        current_allocation: dict,
        optimization_recommendations: dict,
        impact_projections: dict,
    ) -> ResourceAllocationOptimization:
        """Store optimization results in database."""
        optimization = ResourceAllocationOptimization(
            firm_id=firm_id,
            optimization_period_start=datetime.utcnow().date(),
            optimization_period_end=(
                datetime.utcnow() + timedelta(days=time_horizon_days)
            ).date(),
            optimization_strategy=OptimizationStrategy(optimization_strategy),
            attorney_utilization_current=current_allocation.get(
                "attorney_utilization",
                {},
            ),
            attorney_utilization_optimal=optimization_recommendations.get(
                "attorney_optimization", {}
            ),
            current_marketing_allocation=current_allocation.get(
                "marketing_allocation",
                {},
            ),
            optimal_marketing_allocation=optimization_recommendations.get(
                "marketing_optimization", {}
            ),
            current_efficiency_score=current_allocation.get(
                "utilization_summary",
                {},
            ).get("overall_efficiency_rating", 65.0),
            predicted_efficiency_improvement=impact_projections.get(
                "efficiency_improvement", 0.0
            ),
            cost_savings_estimate=impact_projections.get("cost_savings", 0),
            roi_improvement_estimate=impact_projections.get("roi_improvement", 0.0),
            implementation_timeline=optimization_recommendations.get(
                "implementation_plan",
                {},
            ),
            model_version="1.0",
            confidence_score=optimization_recommendations.get("confidence", 0.8),
            status=PredictionStatus.COMPLETED,
        )

        self.db.add(optimization)
        await self.db.commit()
        await self.db.refresh(optimization)

        return optimization

    async def generate_resource_optimization_report(
        self,
        firm_id: UUID,
        days: int = 30,
    ) -> dict[str, Any]:
        """Generate comprehensive resource optimization report."""
        try:
            # Get recent optimization data
            result = await self.db.execute(
                """
                SELECT * FROM resource_allocation_optimizations
                WHERE firm_id = :firm_id
                AND created_at >= NOW() - INTERVAL ':days days'
                ORDER BY created_at DESC
                LIMIT 1
                """,
                {"firm_id": firm_id, "days": days},
            )

            optimization = result.fetchone()
            if not optimization:
                return {
                    "status": "no_recent_optimization",
                    "recommendation": "Run resource optimization first",
                }

            # Generate comprehensive report
            report = {
                "firm_id": firm_id,
                "optimization_id": optimization.id,
                "report_period_days": days,
                "executive_summary": {
                    "current_efficiency_score": optimization.current_efficiency_score,
                    "projected_improvement": optimization.predicted_efficiency_improvement,
                    "estimated_cost_savings": optimization.cost_savings_estimate,
                    "optimization_strategy": optimization.optimization_strategy,
                    "confidence_score": optimization.confidence_score,
                },
                "detailed_recommendations": {
                    "attorney_optimization": optimization.attorney_utilization_optimal,
                    "marketing_optimization": optimization.optimal_marketing_allocation,
                    "implementation_plan": optimization.implementation_timeline,
                },
                "performance_tracking": {
                    "actual_improvements": optimization.actual_efficiency_improvement,
                    "actual_cost_savings": optimization.actual_cost_savings,
                    "optimization_success_score": optimization.optimization_success_score,
                },
                "generated_at": datetime.utcnow(),
                "next_optimization_due": datetime.utcnow() + timedelta(days=30),
            }

            return report

        except Exception as e:
            logger.error(f"Error generating resource optimization report: {e}")
            raise
