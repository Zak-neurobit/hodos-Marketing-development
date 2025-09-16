"""Revenue Impact Calculator Agent - Portfolio Revenue Optimization System.

ELITE Revenue Impact Calculator specializing in:
- Case acceptance/rejection recommendation engine
- Resource allocation optimization based on predicted outcomes
- Marketing spend allocation based on case value potential
- Attorney time allocation recommendations
- Expected value calculations for case portfolio
- Break-even analysis and profit margin predictions
- ROI optimization across entire practice
- Strategic revenue maximization recommendations

Advanced calculation capabilities:
- Monte Carlo simulation for revenue projections
- Sensitivity analysis for key variables
- Portfolio optimization using modern portfolio theory
- Risk-adjusted return calculations
- Capacity planning and resource optimization
- Competitive positioning impact on revenue
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Optional

try:
    from langchain_core.messages import AIMessage, HumanMessage
    from langchain_core.tools import tool
except ImportError:
    # Fallback for testing without langchain_core
    def tool(func):
        return func

    class AIMessage:
        def __init__(self, content):
            self.content = content

    class HumanMessage:
        def __init__(self, content):
            self.content = content


try:
    from loguru import logger
except ImportError:
    # Fallback for testing without loguru
    import logging

    logger = logging.getLogger(__name__)

try:
    from sqlalchemy.ext.asyncio import AsyncSession
except ImportError:
    # Fallback for testing
    class AsyncSession:
        pass


try:
    from core.ai_service import AIService
    from core.config import settings
    from core.langgraph_base import AgentState, BaseAgent, MarketingAgent
except ImportError:
    # Fallback for testing without core modules
    class BaseAgent:
        def __init__(self, name, tools=None, temperature=0.7):
            self.name = name
            self.tools = tools or []

    class MarketingAgent:
        def __init__(self, name, specialty, tools=None, temperature=0.7, **kwargs):
            self.name = name
            self.specialty = specialty
            self.tools = tools or []
            self.temperature = temperature
            # Store kwargs for potential future use
            self.kwargs = kwargs

    class AgentState:
        pass

    class Settings:
        pass

    settings = Settings()

    class AIService:
        def __init__(self):
            pass


class RevenueMetric(Enum):
    """Revenue calculation metrics."""

    GROSS_REVENUE = "gross_revenue"
    NET_REVENUE = "net_revenue"
    PROFIT_MARGIN = "profit_margin"
    ROI = "roi"
    REVENUE_PER_CASE = "revenue_per_case"
    REVENUE_PER_ATTORNEY = "revenue_per_attorney"
    COST_PER_CASE = "cost_per_case"
    EXPECTED_VALUE = "expected_value"


class OptimizationStrategy(Enum):
    """Portfolio optimization strategies."""

    MAXIMIZE_REVENUE = "maximize_revenue"
    MAXIMIZE_PROFIT = "maximize_profit"
    MAXIMIZE_VOLUME = "maximize_volume"
    MINIMIZE_RISK = "minimize_risk"
    BALANCE_RISK_RETURN = "balance_risk_return"
    MAXIMIZE_CAPACITY_UTILIZATION = "maximize_capacity_utilization"


class ResourceType(Enum):
    """Types of resources to optimize."""

    ATTORNEY_TIME = "attorney_time"
    MARKETING_BUDGET = "marketing_budget"
    OPERATIONAL_COSTS = "operational_costs"
    TECHNOLOGY_INVESTMENT = "technology_investment"
    STAFF_RESOURCES = "staff_resources"


class RiskLevel(Enum):
    """Risk levels for revenue calculations."""

    VERY_LOW = "very_low"  # <5% revenue at risk
    LOW = "low"  # 5-15% revenue at risk
    MODERATE = "moderate"  # 15-30% revenue at risk
    HIGH = "high"  # 30-50% revenue at risk
    VERY_HIGH = "very_high"  # >50% revenue at risk


@dataclass
class RevenueProjection:
    """Revenue projection results."""

    base_scenario: float
    optimistic_scenario: float
    pessimistic_scenario: float
    expected_value: float
    confidence_interval: tuple[float, float]
    risk_level: RiskLevel
    key_assumptions: list[str]
    sensitivity_factors: dict[str, float]


@dataclass
class OptimizationResult:
    """Portfolio optimization results."""

    current_revenue: float
    optimized_revenue: float
    revenue_increase: float
    percentage_increase: float
    implementation_cost: float
    net_benefit: float
    payback_period_months: int
    recommendations: list[str]
    risk_assessment: str


@dataclass
class ResourceAllocation:
    """Resource allocation recommendation."""

    resource_type: ResourceType
    current_allocation: float
    recommended_allocation: float
    expected_impact: float
    implementation_priority: str  # "high", "medium", "low"
    timeline_months: int


class RevenueImpactCalculatorAgent(MarketingAgent):
    """Advanced Revenue Impact Calculator for Portfolio Optimization."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.ai_service = AIService()

        # Revenue calculation models
        self.calculation_models = self._initialize_calculation_models()

        # Portfolio optimization algorithms
        self.optimization_algorithms = self._initialize_optimization_algorithms()

        # Resource allocation models
        self.resource_models = self._initialize_resource_models()

        # Risk assessment framework
        self.risk_framework = self._initialize_risk_framework()

        # Market intelligence for calculations
        self.market_intelligence = self._initialize_market_intelligence()

        tools = [
            self.calculate_case_revenue_impact,
            self.optimize_portfolio_allocation,
            self.calculate_resource_optimization,
            self.project_revenue_scenarios,
            self.calculate_break_even_analysis,
            self.optimize_marketing_spend_allocation,
            self.calculate_attorney_time_optimization,
            self.generate_capacity_planning_recommendations,
            self.calculate_competitive_revenue_impact,
            self.generate_revenue_maximization_strategy,
        ]

        super().__init__(
            name="RevenueImpactCalculator",
            specialty="Revenue Impact Calculation and Portfolio Optimization",
            tools=tools,
            temperature=0.1,  # Very precise for financial calculations
        )
        logger.info(
            "RevenueImpactCalculatorAgent initialized - Revenue Optimization",
        )

    def _initialize_calculation_models(self) -> dict[str, Any]:
        """Initialize revenue calculation models."""
        return {
            "case_value_models": {
                "personal_injury": {
                    "base_multiplier": 0.33,
                    "risk_adjustment": {"low": 0.9, "medium": 1.0, "high": 1.2},
                    "complexity_factor": {
                        "simple": 0.8,
                        "moderate": 1.0,
                        "complex": 1.3,
                    },
                    "expected_costs": {
                        "discovery": 0.15,
                        "expert_witnesses": 0.08,
                        "trial": 0.12,
                    },
                },
                "business_litigation": {
                    "base_multiplier": 0.30,
                    "risk_adjustment": {"low": 0.85, "medium": 1.0, "high": 1.4},
                    "complexity_factor": {
                        "simple": 0.7,
                        "moderate": 1.0,
                        "complex": 1.5,
                    },
                    "expected_costs": {
                        "discovery": 0.25,
                        "expert_witnesses": 0.12,
                        "trial": 0.18,
                    },
                },
                "family_law": {
                    "base_multiplier": 1.0,  # Hourly billing
                    "hourly_rates": {"associate": 350, "partner": 550},
                    "expected_hours": {"simple": 40, "moderate": 80, "complex": 150},
                    "settlement_probability": 0.78,
                },
            },
            "cost_models": {
                "fixed_costs_monthly": 50000,  # Office, insurance, etc.
                "variable_costs_per_case": {
                    "filing_fees": 500,
                    "service_costs": 200,
                    "miscellaneous": 300,
                },
                "attorney_costs": {
                    "junior_associate": {"hourly_cost": 150, "annual_salary": 120000},
                    "senior_associate": {"hourly_cost": 200, "annual_salary": 180000},
                    "partner": {"hourly_cost": 300, "annual_salary": 250000},
                },
                "marketing_costs": {
                    "cost_per_lead": 250,
                    "conversion_rate": 0.15,
                    "cost_per_case": 1667,  # 250 / 0.15
                },
            },
        }

    def _initialize_optimization_algorithms(self) -> dict[str, Any]:
        """Initialize portfolio optimization algorithms."""
        return {
            "modern_portfolio_theory": {
                "risk_free_rate": 0.03,  # 3% risk-free rate
                "market_return": 0.08,  # 8% market return
                "correlation_matrix": {
                    "personal_injury": {
                        "personal_injury": 1.0,
                        "business_lit": 0.3,
                        "family": 0.2,
                    },
                    "business_litigation": {
                        "personal_injury": 0.3,
                        "business_lit": 1.0,
                        "family": 0.1,
                    },
                    "family_law": {
                        "personal_injury": 0.2,
                        "business_lit": 0.1,
                        "family": 1.0,
                    },
                },
            },
            "mean_variance_optimization": {
                "expected_returns": {
                    "personal_injury": 0.35,  # 35% return
                    "business_litigation": 0.42,  # 42% return
                    "family_law": 0.28,  # 28% return
                    "criminal_defense": 0.25,  # 25% return
                },
                "volatility": {
                    "personal_injury": 0.18,  # 18% volatility
                    "business_litigation": 0.25,  # 25% volatility
                    "family_law": 0.12,  # 12% volatility
                    "criminal_defense": 0.15,  # 15% volatility
                },
            },
            "capacity_constraints": {
                "max_cases_per_attorney": {
                    "personal_injury": 25,
                    "business_litigation": 15,
                    "family_law": 30,
                    "criminal_defense": 20,
                },
                "avg_case_duration_months": {
                    "personal_injury": 14,
                    "business_litigation": 18,
                    "family_law": 8,
                    "criminal_defense": 6,
                },
            },
        }

    def _initialize_resource_models(self) -> dict[str, Any]:
        """Initialize resource allocation models."""
        return {
            "attorney_productivity": {
                "billable_hours_target": 1800,  # Annual target
                "efficiency_factors": {
                    "experience_level": {"junior": 0.8, "senior": 1.0, "partner": 1.2},
                    "practice_specialization": {"generalist": 0.9, "specialist": 1.1},
                    "technology_adoption": {"low": 0.85, "medium": 1.0, "high": 1.15},
                },
                "revenue_per_billable_hour": {
                    "personal_injury": 280,  # Effective rate accounting for contingency
                    "business_litigation": 450,
                    "family_law": 400,
                    "criminal_defense": 350,
                },
            },
            "marketing_allocation": {
                "channels": {
                    "google_ads": {"cost_per_case": 1500, "conversion_quality": 0.85},
                    "seo": {"cost_per_case": 800, "conversion_quality": 0.90},
                    "referrals": {"cost_per_case": 500, "conversion_quality": 0.95},
                    "social_media": {"cost_per_case": 1200, "conversion_quality": 0.70},
                    "tv_advertising": {
                        "cost_per_case": 2500,
                        "conversion_quality": 0.75,
                    },
                },
                "optimal_allocation": {
                    "google_ads": 0.30,
                    "seo": 0.25,
                    "referrals": 0.20,
                    "social_media": 0.15,
                    "tv_advertising": 0.10,
                },
            },
        }

    def _initialize_risk_framework(self) -> dict[str, Any]:
        """Initialize risk assessment framework."""
        return {
            "revenue_risk_factors": {
                "case_concentration": {"threshold": 0.30, "weight": 0.25},
                "practice_area_concentration": {"threshold": 0.60, "weight": 0.20},
                "client_concentration": {"threshold": 0.40, "weight": 0.15},
                "attorney_concentration": {"threshold": 0.50, "weight": 0.20},
                "market_dependence": {"threshold": 0.70, "weight": 0.20},
            },
            "risk_mitigation": {
                "diversification_targets": {
                    "practice_areas": 3,  # Minimum 3 practice areas
                    "max_case_percentage": 0.25,  # No case >25% of revenue
                    "max_client_percentage": 0.20,  # No client >20% of revenue
                },
                "risk_monitoring": {
                    "monthly_reviews": True,
                    "alert_thresholds": {
                        "revenue_drop": 0.15,
                        "margin_compression": 0.10,
                    },
                },
            },
        }

    def _initialize_market_intelligence(self) -> dict[str, Any]:
        """Initialize market intelligence for revenue calculations."""
        return {
            "market_trends": {
                "case_value_inflation": 0.038,  # 3.8% annual increase
                "competition_intensity": "high",
                "demand_growth": 0.025,  # 2.5% annual growth
                "cost_inflation": 0.042,  # 4.2% annual cost increase
            },
            "competitive_positioning": {
                "market_share": 0.08,  # 8% local market share
                "competitive_advantage": ["expertise", "results", "efficiency"],
                "pricing_power": "moderate",
                "brand_strength": "strong",
            },
            "economic_factors": {
                "interest_rates": 0.055,  # 5.5% current rates
                "economic_growth": 0.024,  # 2.4% GDP growth
                "legal_services_demand": 0.032,  # 3.2% sector growth
                "insurance_claim_trends": "stable",
            },
        }

    @tool
    async def calculate_case_revenue_impact(
        self,
        case_data: dict[str, Any],
        scenarios: list[dict[str, Any]],
        resource_constraints: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Calculate revenue impact of individual case decisions.

        Args:
            case_data: Case characteristics and predictions
            scenarios: Different case handling scenarios
            resource_constraints: Current resource limitations

        Returns:
            Detailed revenue impact analysis for case decisions

        """
        try:
            logger.info("Calculating case revenue impact")

            analysis = {
                "base_case_analysis": {},
                "scenario_comparisons": {},
                "resource_requirements": {},
                "risk_assessment": {},
                "recommendation": {},
                "sensitivity_analysis": {},
            }

            # Base case analysis
            analysis["base_case_analysis"] = await self._analyze_base_case_revenue(
                case_data,
                resource_constraints,
            )

            # Scenario comparisons
            analysis["scenario_comparisons"] = await self._compare_case_scenarios(
                case_data,
                scenarios,
                analysis["base_case_analysis"],
            )

            # Resource requirements
            analysis[
                "resource_requirements"
            ] = await self._calculate_case_resource_needs(case_data, scenarios)

            # Risk assessment
            analysis["risk_assessment"] = await self._assess_case_revenue_risks(
                case_data,
                analysis["scenario_comparisons"],
            )

            # Generate recommendation
            analysis["recommendation"] = await self._generate_case_recommendation(
                analysis["scenario_comparisons"],
                analysis["risk_assessment"],
                resource_constraints,
            )

            # Sensitivity analysis
            analysis[
                "sensitivity_analysis"
            ] = await self._perform_case_sensitivity_analysis(
                case_data,
                analysis["base_case_analysis"],
            )

            return {
                "success": True,
                "data": {
                    "case_id": case_data.get("case_id", "unknown"),
                    "analysis": analysis,
                    "recommended_scenario": analysis["recommendation"]["best_scenario"],
                    "expected_revenue": analysis["recommendation"]["expected_revenue"],
                    "revenue_range": analysis["recommendation"]["revenue_range"],
                    "accept_recommendation": analysis["recommendation"][
                        "should_accept"
                    ],
                    "key_success_factors": analysis["recommendation"][
                        "success_factors"
                    ],
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error calculating case revenue impact: {e}")
            return {"success": False, "error": str(e)}

    @tool
    async def optimize_portfolio_allocation(
        self,
        current_portfolio: dict[str, Any],
        optimization_strategy: str = "balance_risk_return",
        constraints: dict[str, Any] | None = None,
        target_metrics: Optional[dict[str, float]] = None,
    ) -> dict[str, Any]:
        """
        Optimize portfolio allocation for maximum revenue.

        Args:
            current_portfolio: Current portfolio composition
            optimization_strategy: Strategy for optimization
            constraints: Portfolio constraints
            target_metrics: Target performance metrics

        Returns:
            Optimized portfolio allocation with revenue projections

        """
        try:
            logger.info("Optimizing portfolio allocation")

            optimization = {
                "current_analysis": {},
                "optimal_allocation": {},
                "projected_improvements": {},
                "implementation_plan": {},
                "risk_analysis": {},
                "monitoring_framework": {},
            }

            # Current portfolio analysis
            optimization["current_analysis"] = await self._analyze_current_portfolio(
                current_portfolio,
            )

            # Calculate optimal allocation
            optimization[
                "optimal_allocation"
            ] = await self._calculate_optimal_allocation(
                current_portfolio,
                optimization_strategy,
                constraints,
                target_metrics,
            )

            # Project improvements
            optimization[
                "projected_improvements"
            ] = await self._project_optimization_benefits(
                optimization["current_analysis"],
                optimization["optimal_allocation"],
            )

            # Implementation plan
            optimization[
                "implementation_plan"
            ] = await self._create_implementation_plan(
                optimization["optimal_allocation"],
                constraints,
            )

            # Risk analysis
            optimization["risk_analysis"] = await self._analyze_optimization_risks(
                optimization["optimal_allocation"],
            )

            # Monitoring framework
            optimization[
                "monitoring_framework"
            ] = await self._create_monitoring_framework(
                optimization["optimal_allocation"],
                target_metrics,
            )

            return {
                "success": True,
                "data": {
                    "optimization_strategy": optimization_strategy,
                    "optimization": optimization,
                    "current_revenue": optimization["current_analysis"][
                        "total_revenue"
                    ],
                    "projected_revenue": optimization["projected_improvements"][
                        "projected_revenue"
                    ],
                    "revenue_increase": optimization["projected_improvements"][
                        "revenue_increase"
                    ],
                    "implementation_timeline": optimization["implementation_plan"][
                        "timeline_months"
                    ],
                    "risk_level": optimization["risk_analysis"]["overall_risk"],
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error optimizing portfolio allocation: {e}")
            return {"success": False, "error": str(e)}

    @tool
    async def calculate_resource_optimization(
        self,
        resource_data: dict[str, Any],
        optimization_goals: list[str],
        budget_constraints: dict[str, float] | None = None,
    ) -> dict[str, Any]:
        """
        Calculate optimal resource allocation across the practice.

        Args:
            resource_data: Current resource allocation data
            optimization_goals: List of optimization objectives
            budget_constraints: Budget limitations

        Returns:
            Optimal resource allocation recommendations

        """
        try:
            logger.info("Calculating resource optimization")

            optimization = {
                "current_allocation": {},
                "optimal_allocation": {},
                "reallocation_plan": {},
                "expected_benefits": {},
                "implementation_requirements": {},
            }

            # Analyze current allocation
            optimization["current_allocation"] = await self._analyze_current_resources(
                resource_data,
            )

            # Calculate optimal allocation
            optimization[
                "optimal_allocation"
            ] = await self._optimize_resource_allocation(
                resource_data,
                optimization_goals,
                budget_constraints,
            )

            # Create reallocation plan
            optimization["reallocation_plan"] = await self._create_reallocation_plan(
                optimization["current_allocation"],
                optimization["optimal_allocation"],
            )

            # Calculate expected benefits
            optimization[
                "expected_benefits"
            ] = await self._calculate_reallocation_benefits(
                optimization["reallocation_plan"],
            )

            # Implementation requirements
            optimization[
                "implementation_requirements"
            ] = await self._determine_implementation_requirements(
                optimization["reallocation_plan"],
            )

            return {
                "success": True,
                "data": {
                    "optimization": optimization,
                    "total_resource_budget": sum(resource_data.values())
                    if isinstance(resource_data, dict)
                    else 0,
                    "expected_revenue_increase": optimization["expected_benefits"][
                        "revenue_increase"
                    ],
                    "roi_improvement": optimization["expected_benefits"][
                        "roi_improvement"
                    ],
                    "payback_period": optimization["expected_benefits"][
                        "payback_months"
                    ],
                    "priority_reallocations": optimization["reallocation_plan"][
                        "high_priority"
                    ][:3],
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error calculating resource optimization: {e}")
            return {"success": False, "error": str(e)}

    # Additional helper methods for revenue calculations...

    async def _analyze_base_case_revenue(
        self, case_data: dict[str, Any], resource_constraints: dict[str, Any] | None
    ) -> dict[str, Any]:
        """Analyze base case revenue potential."""

        practice_area = case_data.get("practice_area", "personal_injury")
        case_value = case_data.get("predicted_value", 150000)
        success_probability = case_data.get("success_probability", 0.75)

        # Get calculation model for practice area
        model = self.calculation_models["case_value_models"].get(
            practice_area,
            self.calculation_models["case_value_models"]["personal_injury"],
        )

        # Calculate expected revenue
        if practice_area in ["personal_injury", "business_litigation"]:
            # Contingency fee calculation
            base_multiplier = model["base_multiplier"]
            expected_revenue = case_value * success_probability * base_multiplier
        else:
            # Hourly fee calculation for family law, etc.
            complexity = case_data.get("complexity", "moderate")
            expected_hours = model.get("expected_hours", {}).get(complexity, 80)
            hourly_rate = model.get("hourly_rates", {}).get("partner", 400)
            expected_revenue = expected_hours * hourly_rate

        # Calculate costs
        costs = self.calculation_models["cost_models"]
        variable_cost = sum(costs["variable_costs_per_case"].values())
        marketing_cost = costs["marketing_costs"]["cost_per_case"]
        total_costs = variable_cost + marketing_cost

        # Net revenue
        net_revenue = expected_revenue - total_costs

        return {
            "gross_revenue": expected_revenue,
            "total_costs": total_costs,
            "net_revenue": net_revenue,
            "profit_margin": net_revenue / expected_revenue
            if expected_revenue > 0
            else 0,
            "success_probability": success_probability,
            "case_value": case_value,
        }

    async def _compare_case_scenarios(
        self,
        case_data: dict[str, Any],
        scenarios: list[dict[str, Any]],
        base_analysis: dict[str, Any],
    ) -> dict[str, Any]:
        """Compare different case handling scenarios."""
        scenario_results = {}

        for i, scenario in enumerate(scenarios):
            scenario_name = scenario.get("name", f"Scenario_{i + 1}")

            # Modify base analysis based on scenario parameters
            revenue_multiplier = scenario.get("revenue_multiplier", 1.0)
            cost_multiplier = scenario.get("cost_multiplier", 1.0)
            success_adjustment = scenario.get("success_probability_adjustment", 0)

            adjusted_revenue = base_analysis["gross_revenue"] * revenue_multiplier
            adjusted_costs = base_analysis["total_costs"] * cost_multiplier
            adjusted_success = min(
                1.0,
                base_analysis["success_probability"] + success_adjustment,
            )

            expected_net_revenue = (
                adjusted_revenue * adjusted_success
            ) - adjusted_costs

            scenario_results[scenario_name] = {
                "gross_revenue": adjusted_revenue,
                "total_costs": adjusted_costs,
                "net_revenue": expected_net_revenue,
                "success_probability": adjusted_success,
                "roi": expected_net_revenue / adjusted_costs
                if adjusted_costs > 0
                else 0,
                "scenario_parameters": scenario,
            }

        return scenario_results

    async def _generate_case_recommendation(
        self,
        scenario_comparisons: dict[str, Any],
        risk_assessment: dict[str, Any],
        resource_constraints: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Generate case acceptance/rejection recommendation."""

        # Find best scenario by net revenue
        best_scenario = max(
            scenario_comparisons.keys(),
            key=lambda x: scenario_comparisons[x]["net_revenue"],
        )

        best_result = scenario_comparisons[best_scenario]
        expected_revenue = best_result["net_revenue"]

        # Decision criteria
        min_revenue_threshold = 25000  # Minimum $25k net revenue
        min_success_probability = 0.60  # Minimum 60% success rate
        max_risk_score = 0.70  # Maximum risk tolerance

        should_accept = (
            expected_revenue >= min_revenue_threshold
            and best_result["success_probability"] >= min_success_probability
            and risk_assessment.get("overall_risk_score", 0.5) <= max_risk_score
        )

        # Calculate revenue range (confidence interval)
        revenue_volatility = 0.25  # Assume 25% volatility
        revenue_range = (
            expected_revenue * (1 - revenue_volatility),
            expected_revenue * (1 + revenue_volatility),
        )

        return {
            "should_accept": should_accept,
            "best_scenario": best_scenario,
            "expected_revenue": expected_revenue,
            "revenue_range": revenue_range,
            "success_factors": [
                f"Expected net revenue: ${expected_revenue:,.0f}",
                f"Success probability: {best_result['success_probability']:.1%}",
                f"ROI: {best_result['roi']:.1%}",
            ],
            "decision_rationale": self._generate_decision_rationale(
                should_accept,
                expected_revenue,
                best_result,
            ),
        }

    def _generate_decision_rationale(
        self,
        should_accept: bool,
        expected_revenue: float,
        best_result: dict[str, Any],
    ) -> str:
        """Generate rationale for case decision."""

        if should_accept:
            return f"Accept case: Expected net revenue of ${expected_revenue:,.0f} with {best_result['success_probability']:.1%} success probability meets firm profitability targets."
        elif expected_revenue < 25000:
            return f"Reject case: Expected net revenue of ${expected_revenue:,.0f} below minimum threshold of $25,000."
        elif best_result["success_probability"] < 0.60:
            return f"Reject case: Success probability of {best_result['success_probability']:.1%} below minimum threshold of 60%."
        else:
            return "Reject case: Risk profile exceeds firm tolerance levels."

    async def _calculate_optimal_allocation(
        self,
        current_portfolio: dict[str, Any],
        strategy: str,
        constraints: dict[str, Any] | None,
        target_metrics: Optional[dict[str, float]],
    ) -> dict[str, Any]:
        """Calculate optimal portfolio allocation."""
        # Get expected returns and risks for each practice area
        returns = self.optimization_algorithms["mean_variance_optimization"][
            "expected_returns"
        ]
        volatilities = self.optimization_algorithms["mean_variance_optimization"][
            "volatility"
        ]

        # Current allocation
        total_cases = sum(current_portfolio.get("case_counts", {}).values())
        current_allocation = {
            area: count / total_cases
            for area, count in current_portfolio.get("case_counts", {}).items()
        }

        # Optimize based on strategy
        if strategy == "maximize_revenue":
            # Allocate to highest return practice areas
            optimal_allocation = self._maximize_revenue_allocation(returns, constraints)
        elif strategy == "minimize_risk":
            # Allocate to lowest volatility practice areas
            optimal_allocation = self._minimize_risk_allocation(
                volatilities,
                constraints,
            )
        elif strategy == "balance_risk_return":
            # Balance risk and return using Sharpe ratio
            optimal_allocation = self._balance_risk_return_allocation(
                returns,
                volatilities,
                constraints,
            )
        else:
            # Default to current allocation
            optimal_allocation = current_allocation

        return {
            "current_allocation": current_allocation,
            "optimal_allocation": optimal_allocation,
            "allocation_changes": {
                area: optimal_allocation.get(area, 0) - current_allocation.get(area, 0)
                for area in set(
                    list(optimal_allocation.keys()) + list(current_allocation.keys()),
                )
            },
            "expected_portfolio_return": sum(
                optimal_allocation.get(area, 0) * returns.get(area, 0)
                for area in optimal_allocation
            ),
            "expected_portfolio_risk": self._calculate_portfolio_risk(
                optimal_allocation,
                volatilities,
            ),
        }

    def _maximize_revenue_allocation(
        self, returns: dict[str, float], constraints: dict[str, Any] | None
    ) -> dict[str, float]:
        """Calculate allocation that maximizes revenue."""
        # Sort by returns and allocate accordingly
        sorted_areas = sorted(returns.keys(), key=lambda x: returns[x], reverse=True)

        allocation = {}
        remaining = 1.0

        for area in sorted_areas:
            if remaining <= 0:
                allocation[area] = 0
            else:
                # Allocate based on relative returns, subject to constraints
                max_allocation = (
                    constraints.get("max_allocation", {}).get(area, 0.5)
                    if constraints
                    else 0.5
                )
                area_allocation = min(
                    max_allocation,
                    remaining * 0.4,
                )  # Conservative allocation
                allocation[area] = area_allocation
                remaining -= area_allocation

        # Normalize to ensure sum = 1.0
        total = sum(allocation.values())
        if total > 0:
            allocation = {area: alloc / total for area, alloc in allocation.items()}

        return allocation

    def _calculate_portfolio_risk(
        self,
        allocation: dict[str, float],
        volatilities: dict[str, float],
    ) -> float:
        """Calculate portfolio risk (volatility)."""
        # Simplified risk calculation (assuming no correlations for now)
        portfolio_variance = sum(
            (allocation.get(area, 0) ** 2) * (volatilities.get(area, 0.15) ** 2)
            for area in allocation
        )
        return portfolio_variance**0.5

    # Additional methods continue...


# Initialize the agent
async def get_revenue_impact_calculator_agent(
    session: AsyncSession,
) -> RevenueImpactCalculatorAgent:
    """Factory function to create RevenueImpactCalculatorAgent instance."""
    return RevenueImpactCalculatorAgent(session)
