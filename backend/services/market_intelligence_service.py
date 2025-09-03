"""Predictive Market Intelligence Service for HODOS Law Firm Platform.

Legal market trend analysis, competitive intelligence, opportunity identification,
and economic indicator integration for strategic decision making.
"""

import logging
from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.law_firm import PracticeArea
from models.predictive_analytics import (
    MarketIntelligencePrediction,
    MarketTrendDirection,
    PredictionStatus,
)

logger = logging.getLogger(__name__)


class MarketIntelligenceService:
    """Advanced market intelligence and competitive analysis for law firms."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.economic_indicators = {}
        self.market_data_sources = {
            "legal_trends": "https://api.example.com/legal-trends",
            "economic_data": "https://api.example.com/economic",
            "competitive_intel": "https://api.example.com/competitors",
        }

    async def analyze_market_intelligence(
        self,
        firm_id: UUID,
        geographic_scope: list[str],
        practice_areas: list[str],
        analysis_depth: str = "comprehensive",
    ) -> dict[str, Any]:
        """Comprehensive market intelligence analysis."""
        try:
            logger.info(f"Starting market intelligence analysis for firm {firm_id}")

            # Collect market data from multiple sources
            market_data = await self._collect_market_data(
                firm_id,
                geographic_scope,
                practice_areas,
            )

            # Analyze market trends and patterns
            trend_analysis = await self._analyze_market_trends(
                market_data,
                geographic_scope,
                practice_areas,
            )

            # Competitive landscape analysis
            competitive_analysis = await self._analyze_competitive_landscape(
                firm_id,
                geographic_scope,
                practice_areas,
            )

            # Economic impact analysis
            economic_analysis = await self._analyze_economic_factors(
                geographic_scope,
                practice_areas,
            )

            # Opportunity identification
            opportunities = await self._identify_market_opportunities(
                firm_id,
                trend_analysis,
                competitive_analysis,
                economic_analysis,
            )

            # Risk assessment
            risks = await self._assess_market_risks(
                trend_analysis,
                competitive_analysis,
                economic_analysis,
            )

            # Strategic recommendations
            recommendations = await self._generate_strategic_recommendations(
                firm_id,
                opportunities,
                risks,
                trend_analysis,
            )

            # Store analysis results
            analysis_record = await self._store_market_analysis(
                firm_id,
                geographic_scope,
                practice_areas,
                trend_analysis,
                competitive_analysis,
                opportunities,
                risks,
                recommendations,
            )

            return {
                "analysis_id": analysis_record.id,
                "firm_id": firm_id,
                "geographic_scope": geographic_scope,
                "practice_areas": practice_areas,
                "market_overview": {
                    "overall_trend": trend_analysis["overall_trend"],
                    "growth_rate": trend_analysis["growth_rate"],
                    "market_size": trend_analysis.get("market_size", 0),
                    "volatility_index": trend_analysis.get("volatility", 0.3),
                },
                "trend_analysis": trend_analysis,
                "competitive_landscape": competitive_analysis,
                "economic_impact": economic_analysis,
                "opportunities": opportunities,
                "risks": risks,
                "strategic_recommendations": recommendations,
                "confidence_score": trend_analysis.get("confidence", 0.8),
                "analysis_timestamp": datetime.utcnow(),
                "next_update_recommended": datetime.utcnow() + timedelta(days=30),
            }

        except Exception as e:
            logger.error(f"Error in market intelligence analysis: {e}")
            raise

    async def _collect_market_data(
        self,
        firm_id: UUID,
        geographic_scope: list[str],
        practice_areas: list[str],
    ) -> dict[str, Any]:
        """Collect comprehensive market data from multiple sources."""
        market_data = {
            "historical_performance": {},
            "industry_benchmarks": {},
            "demographic_trends": {},
            "regulatory_environment": {},
            "technology_trends": {},
        }

        # Get historical performance data from database
        performance_data = await self._get_historical_performance(
            firm_id,
            geographic_scope,
            practice_areas,
        )
        market_data["historical_performance"] = performance_data

        # Industry benchmarks
        benchmarks = await self._get_industry_benchmarks(
            geographic_scope,
            practice_areas,
        )
        market_data["industry_benchmarks"] = benchmarks

        # Demographic and economic trends
        demographics = await self._get_demographic_trends(geographic_scope)
        market_data["demographic_trends"] = demographics

        # Regulatory environment analysis
        regulatory = await self._analyze_regulatory_environment(practice_areas)
        market_data["regulatory_environment"] = regulatory

        # Legal technology trends
        tech_trends = await self._analyze_legal_tech_trends(practice_areas)
        market_data["technology_trends"] = tech_trends

        return market_data

    async def _get_historical_performance(
        self,
        firm_id: UUID,
        geographic_scope: list[str],
        practice_areas: list[str],
    ) -> dict[str, Any]:
        """Get historical performance data for the firm and market."""
        result = await self.db.execute(
            """
            SELECT
                EXTRACT(year FROM c.start_date) as year,
                EXTRACT(month FROM c.start_date) as month,
                c.practice_areas,
                COUNT(*) as campaign_count,
                SUM(c.total_budget) as total_spend,
                SUM(c.leads_generated) as total_leads,
                SUM(c.clients_retained) as total_clients,
                AVG(c.total_case_value / NULLIF(c.spent_amount, 0)) as avg_roi
            FROM legal_campaigns c
            JOIN law_firms f ON c.firm_id = f.id
            WHERE c.firm_id = :firm_id
            AND c.start_date >= NOW() - INTERVAL '2 years'
            AND c.status IN ('completed', 'active')
            GROUP BY EXTRACT(year FROM c.start_date), EXTRACT(month FROM c.start_date), c.practice_areas
            ORDER BY year DESC, month DESC
            """,
            {"firm_id": firm_id},
        )

        performance_data = result.fetchall()

        # Process and structure the data
        monthly_performance = {}
        for row in performance_data:
            month_key = f"{int(row.year)}-{int(row.month):02d}"
            if month_key not in monthly_performance:
                monthly_performance[month_key] = {
                    "total_spend": 0,
                    "total_leads": 0,
                    "total_clients": 0,
                    "campaigns": 0,
                    "roi": [],
                }

            monthly_performance[month_key]["total_spend"] += float(row.total_spend or 0)
            monthly_performance[month_key]["total_leads"] += row.total_leads or 0
            monthly_performance[month_key]["total_clients"] += row.total_clients or 0
            monthly_performance[month_key]["campaigns"] += row.campaign_count
            if row.avg_roi:
                monthly_performance[month_key]["roi"].append(float(row.avg_roi))

        # Calculate trend metrics
        return {
            "monthly_performance": monthly_performance,
            "trend_direction": self._calculate_trend_direction(monthly_performance),
            "growth_rate": self._calculate_growth_rate(monthly_performance),
            "seasonality": self._detect_seasonality(monthly_performance),
        }

    async def _get_industry_benchmarks(
        self,
        geographic_scope: list[str],
        practice_areas: list[str],
    ) -> dict[str, Any]:
        """Get industry benchmarks for comparison."""
        # Industry standard benchmarks (would typically come from external data sources)
        benchmarks = {
            "average_cost_per_lead": {
                PracticeArea.PERSONAL_INJURY: 150,
                PracticeArea.FAMILY_LAW: 80,
                PracticeArea.CRIMINAL_DEFENSE: 120,
                PracticeArea.ESTATE_PLANNING: 60,
                PracticeArea.CORPORATE: 200,
                PracticeArea.REAL_ESTATE: 90,
            },
            "average_conversion_rate": {
                PracticeArea.PERSONAL_INJURY: 0.08,
                PracticeArea.FAMILY_LAW: 0.12,
                PracticeArea.CRIMINAL_DEFENSE: 0.10,
                PracticeArea.ESTATE_PLANNING: 0.15,
                PracticeArea.CORPORATE: 0.06,
                PracticeArea.REAL_ESTATE: 0.11,
            },
            "average_case_value": {
                PracticeArea.PERSONAL_INJURY: 75000,
                PracticeArea.FAMILY_LAW: 12000,
                PracticeArea.CRIMINAL_DEFENSE: 8000,
                PracticeArea.ESTATE_PLANNING: 3500,
                PracticeArea.CORPORATE: 45000,
                PracticeArea.REAL_ESTATE: 5000,
            },
            "market_saturation": {
                "high_saturation": [
                    PracticeArea.PERSONAL_INJURY,
                    PracticeArea.FAMILY_LAW,
                ],
                "medium_saturation": [
                    PracticeArea.CRIMINAL_DEFENSE,
                    PracticeArea.REAL_ESTATE,
                ],
                "low_saturation": [
                    PracticeArea.ESTATE_PLANNING,
                    PracticeArea.CORPORATE,
                ],
            },
        }

        # Adjust benchmarks for geographic scope
        geographic_multipliers = {
            "New York": 1.3,
            "California": 1.25,
            "Texas": 1.1,
            "Florida": 1.05,
            "default": 1.0,
        }

        adjusted_benchmarks = {}
        for area in practice_areas:
            multiplier = geographic_multipliers.get(
                geographic_scope[0] if geographic_scope else "default",
                1.0,
            )

            adjusted_benchmarks[area] = {
                "cost_per_lead": benchmarks["average_cost_per_lead"].get(area, 100)
                * multiplier,
                "conversion_rate": benchmarks["average_conversion_rate"].get(
                    area,
                    0.10,
                ),
                "case_value": benchmarks["average_case_value"].get(area, 25000)
                * multiplier,
            }

        return {
            "benchmarks": adjusted_benchmarks,
            "geographic_adjustments": geographic_multipliers,
            "saturation_analysis": benchmarks["market_saturation"],
        }

    async def _get_demographic_trends(
        self,
        geographic_scope: list[str],
    ) -> dict[str, Any]:
        """Analyze demographic trends affecting legal services demand."""
        # Placeholder for demographic analysis
        # This would integrate with census data, economic indicators, etc.
        demographic_trends = {
            "population_growth": {
                "current_rate": 0.012,  # 1.2% annually
                "projected_5_year": 0.058,  # 5.8% over 5 years
                "age_distribution_shift": "aging_population",
            },
            "economic_indicators": {
                "median_income_growth": 0.03,  # 3% annually
                "unemployment_rate": 0.04,  # 4%
                "business_formation_rate": 0.08,  # 8% increase
                "real_estate_activity": "increasing",
            },
            "legal_service_demand_drivers": {
                "divorce_rate_trend": "stable",
                "business_litigation_trend": "increasing",
                "estate_planning_demand": "high",  # Aging population
                "personal_injury_claims": "stable",
                "criminal_cases": "decreasing",
            },
        }

        return demographic_trends

    async def _analyze_regulatory_environment(
        self,
        practice_areas: list[str],
    ) -> dict[str, Any]:
        """Analyze regulatory changes affecting practice areas."""
        regulatory_analysis = {
            "recent_changes": [],
            "upcoming_legislation": [],
            "compliance_requirements": {},
            "opportunity_impact": {},
        }

        # Practice area specific regulatory analysis
        for area in practice_areas:
            if area == PracticeArea.PERSONAL_INJURY:
                regulatory_analysis["recent_changes"].append(
                    {
                        "area": area,
                        "change": "Tort reform legislation pending",
                        "impact": "potential_reduction_in_settlement_amounts",
                        "timeline": "6_months",
                    },
                )
            elif area == PracticeArea.ESTATE_PLANNING:
                regulatory_analysis["recent_changes"].append(
                    {
                        "area": area,
                        "change": "Estate tax exemption changes",
                        "impact": "increased_demand_for_planning",
                        "timeline": "immediate",
                    },
                )
            elif area == PracticeArea.CORPORATE:
                regulatory_analysis["recent_changes"].append(
                    {
                        "area": area,
                        "change": "New business formation requirements",
                        "impact": "increased_compliance_demand",
                        "timeline": "12_months",
                    },
                )

        return regulatory_analysis

    async def _analyze_legal_tech_trends(
        self,
        practice_areas: list[str],
    ) -> dict[str, Any]:
        """Analyze legal technology trends and their impact."""
        tech_trends = {
            "ai_adoption": {
                "document_review": "high_adoption",
                "legal_research": "medium_adoption",
                "client_intake": "low_adoption",
                "case_prediction": "emerging",
            },
            "practice_management": {
                "cloud_adoption": 0.75,  # 75% of firms
                "mobile_tools": 0.60,
                "client_portals": 0.45,
                "automated_billing": 0.70,
            },
            "competitive_advantages": {
                "early_ai_adoption": "significant_advantage",
                "mobile_optimization": "table_stakes",
                "automation_tools": "competitive_necessity",
                "data_analytics": "emerging_advantage",
            },
        }

        return tech_trends

    async def _analyze_market_trends(
        self,
        market_data: dict[str, Any],
        geographic_scope: list[str],
        practice_areas: list[str],
    ) -> dict[str, Any]:
        """Analyze market trends and predict future directions."""
        historical = market_data["historical_performance"]
        market_data["industry_benchmarks"]

        trend_analysis = {
            "overall_trend": MarketTrendDirection.STABLE,
            "growth_rate": 0.0,
            "confidence": 0.8,
            "trend_drivers": [],
            "practice_area_trends": {},
            "geographic_trends": {},
            "volatility": 0.3,
        }

        # Analyze overall market direction
        growth_rate = historical.get("growth_rate", 0.0)
        if growth_rate > 0.05:
            trend_analysis["overall_trend"] = MarketTrendDirection.INCREASING
        elif growth_rate < -0.05:
            trend_analysis["overall_trend"] = MarketTrendDirection.DECREASING
        else:
            trend_analysis["overall_trend"] = MarketTrendDirection.STABLE

        trend_analysis["growth_rate"] = growth_rate

        # Practice area specific trends
        for area in practice_areas:
            area_trend = self._analyze_practice_area_trend(area, market_data)
            trend_analysis["practice_area_trends"][area] = area_trend

        # Geographic trends
        for location in geographic_scope:
            geo_trend = self._analyze_geographic_trend(location, market_data)
            trend_analysis["geographic_trends"][location] = geo_trend

        # Identify key trend drivers
        trend_analysis["trend_drivers"] = [
            "Economic recovery driving business formation",
            "Aging population increasing estate planning demand",
            "Technology adoption improving efficiency",
            "Regulatory changes creating compliance opportunities",
        ]

        return trend_analysis

    def _analyze_practice_area_trend(
        self,
        practice_area: str,
        market_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Analyze trends for specific practice area."""
        # Simplified trend analysis - would use more sophisticated models in practice
        trend_factors = {
            PracticeArea.PERSONAL_INJURY: {
                "demand_trend": "stable",
                "competition_level": "high",
                "profitability_trend": "decreasing",
                "technology_impact": "medium",
            },
            PracticeArea.ESTATE_PLANNING: {
                "demand_trend": "increasing",
                "competition_level": "medium",
                "profitability_trend": "stable",
                "technology_impact": "low",
            },
            PracticeArea.CORPORATE: {
                "demand_trend": "increasing",
                "competition_level": "high",
                "profitability_trend": "stable",
                "technology_impact": "high",
            },
        }

        return trend_factors.get(
            practice_area,
            {
                "demand_trend": "stable",
                "competition_level": "medium",
                "profitability_trend": "stable",
                "technology_impact": "medium",
            },
        )

    def _analyze_geographic_trend(
        self,
        location: str,
        market_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Analyze trends for specific geographic market."""
        # Geographic trend analysis
        geographic_factors = {
            "market_maturity": "mature",
            "growth_potential": "medium",
            "competitive_density": "high",
            "regulatory_environment": "stable",
            "economic_outlook": "positive",
        }

        # Adjust factors based on location characteristics
        if location in ["Austin", "Nashville", "Denver"]:
            geographic_factors.update(
                {
                    "market_maturity": "growing",
                    "growth_potential": "high",
                    "competitive_density": "medium",
                },
            )
        elif location in ["New York", "Los Angeles", "Chicago"]:
            geographic_factors.update(
                {
                    "market_maturity": "mature",
                    "growth_potential": "low",
                    "competitive_density": "very_high",
                },
            )

        return geographic_factors

    async def _analyze_competitive_landscape(
        self,
        firm_id: UUID,
        geographic_scope: list[str],
        practice_areas: list[str],
    ) -> dict[str, Any]:
        """Analyze competitive landscape and positioning."""
        competitive_analysis = {
            "competitor_density": {},
            "market_share_analysis": {},
            "competitive_strengths": {},
            "competitive_threats": {},
            "differentiation_opportunities": {},
        }

        # Get firm data for comparison
        firm_data = await self._get_firm_competitive_data(firm_id)

        # Analyze competitor density by practice area
        for area in practice_areas:
            density = await self._analyze_competitor_density(area, geographic_scope)
            competitive_analysis["competitor_density"][area] = density

        # Market share analysis
        market_share = await self._estimate_market_share(firm_id, practice_areas)
        competitive_analysis["market_share_analysis"] = market_share

        # Competitive positioning
        positioning = await self._analyze_competitive_positioning(
            firm_data,
            practice_areas,
        )
        competitive_analysis.update(positioning)

        return competitive_analysis

    async def _get_firm_competitive_data(self, firm_id: UUID) -> dict[str, Any]:
        """Get firm data for competitive analysis."""
        result = await self.db.execute(
            """
            SELECT
                f.*,
                COUNT(DISTINCT c.id) as total_campaigns,
                SUM(c.total_budget) as total_marketing_spend,
                AVG(c.total_case_value / NULLIF(c.spent_amount, 0)) as avg_roi,
                COUNT(DISTINCT cl.id) as total_clients
            FROM law_firms f
            LEFT JOIN legal_campaigns c ON f.id = c.firm_id
            LEFT JOIN clients cl ON f.id = cl.firm_id
            WHERE f.id = :firm_id
            GROUP BY f.id
            """,
            {"firm_id": firm_id},
        )

        firm_data = result.fetchone()
        if not firm_data:
            return {}

        return {
            "firm_size": firm_data.size,
            "practice_areas": firm_data.practice_areas,
            "marketing_budget": float(firm_data.marketing_budget or 0),
            "total_campaigns": firm_data.total_campaigns or 0,
            "avg_roi": float(firm_data.avg_roi or 0),
            "total_clients": firm_data.total_clients or 0,
            "years_in_operation": (datetime.utcnow() - firm_data.created_at).days / 365
            if firm_data.created_at
            else 1,
        }

    async def _analyze_competitor_density(
        self,
        practice_area: str,
        geographic_scope: list[str],
    ) -> dict[str, Any]:
        """Analyze competitor density for practice area and geography."""
        # Placeholder for competitor density analysis
        # This would integrate with legal directories, bar associations, etc.
        density_levels = {
            PracticeArea.PERSONAL_INJURY: "very_high",
            PracticeArea.FAMILY_LAW: "high",
            PracticeArea.CRIMINAL_DEFENSE: "high",
            PracticeArea.ESTATE_PLANNING: "medium",
            PracticeArea.CORPORATE: "medium",
            PracticeArea.REAL_ESTATE: "medium",
        }

        return {
            "density_level": density_levels.get(practice_area, "medium"),
            "estimated_competitors": 250,  # Placeholder
            "market_saturation": 0.75,  # 75% saturated
            "barriers_to_entry": "medium",
        }

    async def _estimate_market_share(
        self,
        firm_id: UUID,
        practice_areas: list[str],
    ) -> dict[str, Any]:
        """Estimate firm's market share by practice area."""
        # Simplified market share estimation
        market_share = {
            "overall_share": 0.02,  # 2% of market
            "practice_area_shares": {},
            "share_trend": "growing",
            "competitive_position": "emerging",
        }

        for area in practice_areas:
            market_share["practice_area_shares"][area] = {
                "current_share": 0.015,  # 1.5%
                "potential_share": 0.035,  # 3.5%
                "growth_opportunity": 0.02,  # 2% growth opportunity
            }

        return market_share

    async def _analyze_competitive_positioning(
        self,
        firm_data: dict[str, Any],
        practice_areas: list[str],
    ) -> dict[str, Any]:
        """Analyze firm's competitive positioning."""
        strengths = []
        threats = []
        opportunities = []

        # Analyze strengths based on firm data
        if firm_data.get("avg_roi", 0) > 3.0:
            strengths.append("High ROI performance above industry average")

        if len(practice_areas) > 3:
            strengths.append("Diversified practice areas reducing risk")

        if firm_data.get("marketing_budget", 0) > 100000:
            strengths.append("Strong marketing budget for growth")

        # Identify threats
        threats.extend(
            [
                "High competitor density in primary markets",
                "Regulatory changes affecting practice areas",
                "Economic uncertainty impacting client spending",
            ],
        )

        # Identify opportunities
        opportunities.extend(
            [
                "Digital marketing underutilized by competitors",
                "Niche specialization opportunities",
                "Geographic expansion potential",
                "Technology adoption advantages",
            ],
        )

        return {
            "competitive_strengths": strengths,
            "competitive_threats": threats,
            "differentiation_opportunities": opportunities,
        }

    async def _analyze_economic_factors(
        self,
        geographic_scope: list[str],
        practice_areas: list[str],
    ) -> dict[str, Any]:
        """Analyze economic factors affecting legal services demand."""
        economic_analysis = {
            "current_indicators": {
                "gdp_growth": 0.025,  # 2.5%
                "unemployment_rate": 0.041,  # 4.1%
                "interest_rates": 0.055,  # 5.5%
                "inflation_rate": 0.032,  # 3.2%
            },
            "projected_indicators": {
                "gdp_growth_6_month": 0.028,
                "unemployment_rate_6_month": 0.038,
                "recession_probability": 0.15,  # 15%
            },
            "legal_service_impact": {},
            "economic_sensitivity": {},
        }

        # Analyze impact on different practice areas
        for area in practice_areas:
            economic_analysis["legal_service_impact"][area] = (
                self._assess_economic_impact(area)
            )
            economic_analysis["economic_sensitivity"][area] = (
                self._assess_economic_sensitivity(area)
            )

        return economic_analysis

    def _assess_economic_impact(self, practice_area: str) -> dict[str, Any]:
        """Assess economic impact on specific practice area."""
        impact_factors = {
            PracticeArea.CORPORATE: {
                "economic_sensitivity": "high",
                "recession_impact": "negative",
                "growth_correlation": "positive",
                "counter_cyclical": False,
            },
            PracticeArea.PERSONAL_INJURY: {
                "economic_sensitivity": "medium",
                "recession_impact": "neutral",
                "growth_correlation": "weak",
                "counter_cyclical": False,
            },
            PracticeArea.ESTATE_PLANNING: {
                "economic_sensitivity": "low",
                "recession_impact": "neutral",
                "growth_correlation": "weak",
                "counter_cyclical": True,
            },
            PracticeArea.CRIMINAL_DEFENSE: {
                "economic_sensitivity": "low",
                "recession_impact": "positive",
                "growth_correlation": "negative",
                "counter_cyclical": True,
            },
        }

        return impact_factors.get(
            practice_area,
            {
                "economic_sensitivity": "medium",
                "recession_impact": "neutral",
                "growth_correlation": "weak",
                "counter_cyclical": False,
            },
        )

    def _assess_economic_sensitivity(self, practice_area: str) -> float:
        """Assess economic sensitivity score (0-1, higher = more sensitive)."""
        sensitivity_scores = {
            PracticeArea.CORPORATE: 0.8,
            PracticeArea.REAL_ESTATE: 0.7,
            PracticeArea.BANKRUPTCY: 0.9,
            PracticeArea.PERSONAL_INJURY: 0.4,
            PracticeArea.FAMILY_LAW: 0.5,
            PracticeArea.CRIMINAL_DEFENSE: 0.2,
            PracticeArea.ESTATE_PLANNING: 0.3,
        }

        return sensitivity_scores.get(practice_area, 0.5)

    async def _identify_market_opportunities(
        self,
        firm_id: UUID,
        trend_analysis: dict[str, Any],
        competitive_analysis: dict[str, Any],
        economic_analysis: dict[str, Any],
    ) -> dict[str, Any]:
        """Identify market opportunities based on all analyses."""
        opportunities = {
            "practice_area_opportunities": [],
            "geographic_opportunities": [],
            "technology_opportunities": [],
            "market_timing_opportunities": [],
            "competitive_gaps": [],
        }

        # Practice area opportunities
        for area, trend in trend_analysis["practice_area_trends"].items():
            if (
                trend.get("demand_trend") == "increasing"
                and trend.get("competition_level") != "very_high"
            ):
                opportunities["practice_area_opportunities"].append(
                    {
                        "practice_area": area,
                        "opportunity_type": "growing_demand",
                        "priority": "high",
                        "timeline": "6-12_months",
                        "estimated_roi": 3.5,
                    },
                )

        # Geographic expansion opportunities
        for location, geo_trend in trend_analysis["geographic_trends"].items():
            if (
                geo_trend.get("growth_potential") == "high"
                and geo_trend.get("competitive_density") != "very_high"
            ):
                opportunities["geographic_opportunities"].append(
                    {
                        "location": location,
                        "opportunity_type": "market_expansion",
                        "priority": "medium",
                        "timeline": "12-18_months",
                        "investment_required": "medium",
                    },
                )

        # Technology opportunities
        opportunities["technology_opportunities"].extend(
            [
                {
                    "technology": "AI-powered intake",
                    "opportunity": "First mover advantage in automated client screening",
                    "priority": "high",
                    "timeline": "3-6_months",
                },
                {
                    "technology": "Predictive analytics",
                    "opportunity": "Case outcome prediction for better client selection",
                    "priority": "medium",
                    "timeline": "6-12_months",
                },
            ],
        )

        # Market timing opportunities
        if economic_analysis["current_indicators"]["gdp_growth"] > 0.02:
            opportunities["market_timing_opportunities"].append(
                {
                    "opportunity": "Economic growth driving business legal needs",
                    "timing": "immediate",
                    "recommended_action": "Increase corporate law marketing",
                },
            )

        # Competitive gaps
        opportunities["competitive_gaps"] = competitive_analysis.get(
            "differentiation_opportunities",
            [],
        )

        return opportunities

    async def _assess_market_risks(
        self,
        trend_analysis: dict[str, Any],
        competitive_analysis: dict[str, Any],
        economic_analysis: dict[str, Any],
    ) -> dict[str, Any]:
        """Assess market risks and threats."""
        risks = {
            "economic_risks": [],
            "competitive_risks": [],
            "regulatory_risks": [],
            "technology_risks": [],
            "market_risks": [],
        }

        # Economic risks
        if economic_analysis["projected_indicators"]["recession_probability"] > 0.20:
            risks["economic_risks"].append(
                {
                    "risk": "Economic recession reducing client spending",
                    "probability": "medium",
                    "impact": "high",
                    "mitigation": "Diversify practice areas, focus on recession-resistant areas",
                },
            )

        # Competitive risks
        for area, density in competitive_analysis["competitor_density"].items():
            if density.get("density_level") == "very_high":
                risks["competitive_risks"].append(
                    {
                        "risk": f"Market saturation in {area}",
                        "probability": "high",
                        "impact": "medium",
                        "mitigation": "Niche specialization or geographic expansion",
                    },
                )

        # Technology risks
        risks["technology_risks"].extend(
            [
                {
                    "risk": "Competitors adopting AI faster",
                    "probability": "medium",
                    "impact": "medium",
                    "mitigation": "Accelerate technology adoption",
                },
                {
                    "risk": "Regulatory restrictions on legal AI",
                    "probability": "low",
                    "impact": "high",
                    "mitigation": "Stay informed on regulatory developments",
                },
            ],
        )

        return risks

    async def _generate_strategic_recommendations(
        self,
        firm_id: UUID,
        opportunities: dict[str, Any],
        risks: dict[str, Any],
        trend_analysis: dict[str, Any],
    ) -> dict[str, Any]:
        """Generate strategic recommendations based on analysis."""
        recommendations = {
            "immediate_actions": [],
            "short_term_strategy": [],
            "long_term_strategy": [],
            "investment_priorities": [],
            "risk_mitigation": [],
        }

        # Immediate actions (0-3 months)
        recommendations["immediate_actions"].extend(
            [
                {
                    "action": "Optimize current marketing spend allocation",
                    "rationale": "Based on practice area performance trends",
                    "priority": "high",
                    "estimated_impact": "15% improvement in ROI",
                },
                {
                    "action": "Implement AI-powered lead qualification",
                    "rationale": "Technology gap identified in competitive analysis",
                    "priority": "high",
                    "estimated_impact": "25% improvement in lead quality",
                },
            ],
        )

        # Short-term strategy (3-12 months)
        high_priority_opportunities = [
            opp
            for opp in opportunities["practice_area_opportunities"]
            if opp.get("priority") == "high"
        ]

        for opp in high_priority_opportunities:
            recommendations["short_term_strategy"].append(
                {
                    "strategy": f"Expand marketing in {opp['practice_area']}",
                    "rationale": "High-growth, low-competition opportunity identified",
                    "timeline": opp["timeline"],
                    "expected_roi": opp.get("estimated_roi", 2.5),
                },
            )

        # Long-term strategy (12+ months)
        recommendations["long_term_strategy"].extend(
            [
                {
                    "strategy": "Geographic market expansion",
                    "rationale": "Multiple high-growth markets identified",
                    "timeline": "12-24_months",
                    "investment_required": "significant",
                },
                {
                    "strategy": "Technology platform development",
                    "rationale": "Sustainable competitive advantage through innovation",
                    "timeline": "18-36_months",
                    "investment_required": "high",
                },
            ],
        )

        # Investment priorities
        recommendations["investment_priorities"] = self._prioritize_investments(
            opportunities,
            trend_analysis,
        )

        # Risk mitigation
        high_impact_risks = [
            risk
            for category_risks in risks.values()
            for risk in category_risks
            if risk.get("impact") == "high"
        ]

        recommendations["risk_mitigation"] = [
            {
                "risk": risk["risk"],
                "mitigation_strategy": risk.get("mitigation", "Monitor and assess"),
                "priority": "high" if risk.get("probability") == "high" else "medium",
            }
            for risk in high_impact_risks
        ]

        return recommendations

    def _prioritize_investments(
        self,
        opportunities: dict[str, Any],
        trend_analysis: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Prioritize investment opportunities."""
        investments = [
            {
                "investment": "Marketing automation platform",
                "priority": 1,
                "rationale": "Highest ROI opportunity identified",
                "estimated_cost": "$50,000",
                "expected_return": "$200,000",
                "payback_period": "6_months",
            },
            {
                "investment": "Practice area expansion",
                "priority": 2,
                "rationale": "Multiple high-growth opportunities",
                "estimated_cost": "$100,000",
                "expected_return": "$400,000",
                "payback_period": "12_months",
            },
            {
                "investment": "Geographic expansion",
                "priority": 3,
                "rationale": "Long-term growth strategy",
                "estimated_cost": "$200,000",
                "expected_return": "$600,000",
                "payback_period": "18_months",
            },
        ]

        return investments

    async def _store_market_analysis(
        self,
        firm_id: UUID,
        geographic_scope: list[str],
        practice_areas: list[str],
        trend_analysis: dict[str, Any],
        competitive_analysis: dict[str, Any],
        opportunities: dict[str, Any],
        risks: dict[str, Any],
        recommendations: dict[str, Any],
    ) -> MarketIntelligencePrediction:
        """Store market intelligence analysis in database."""
        prediction = MarketIntelligencePrediction(
            firm_id=firm_id,
            geographic_scope=geographic_scope,
            practice_areas=practice_areas,
            analysis_period_start=date.today() - timedelta(days=730),  # 2 years back
            analysis_period_end=date.today(),
            overall_market_trend=trend_analysis["overall_trend"],
            market_growth_rate=trend_analysis["growth_rate"],
            demand_forecast=trend_analysis["practice_area_trends"],
            competitor_analysis=competitive_analysis,
            competitive_threats=risks["competitive_risks"],
            competitive_opportunities=opportunities["competitive_gaps"],
            high_opportunity_areas=opportunities["practice_area_opportunities"],
            expansion_opportunities=opportunities["geographic_opportunities"],
            economic_factor_analysis=competitive_analysis,  # Store economic analysis
            model_version="1.0",
            confidence_score=trend_analysis["confidence"],
            recommendations_implemented={},
            status=PredictionStatus.COMPLETED,
        )

        self.db.add(prediction)
        await self.db.commit()
        await self.db.refresh(prediction)

        return prediction

    # Helper methods for trend calculation
    def _calculate_trend_direction(self, monthly_data: dict[str, Any]) -> str:
        """Calculate overall trend direction from monthly performance data."""
        if not monthly_data:
            return "stable"

        months = sorted(monthly_data.keys())
        if len(months) < 2:
            return "stable"

        # Compare recent 3 months vs previous 3 months
        recent_months = months[-3:]
        previous_months = months[-6:-3] if len(months) >= 6 else months[:-3]

        recent_avg = sum(
            monthly_data[month]["total_leads"] for month in recent_months
        ) / len(recent_months)
        previous_avg = (
            sum(monthly_data[month]["total_leads"] for month in previous_months)
            / len(previous_months)
            if previous_months
            else recent_avg
        )

        if recent_avg > previous_avg * 1.1:
            return "increasing"
        elif recent_avg < previous_avg * 0.9:
            return "decreasing"
        else:
            return "stable"

    def _calculate_growth_rate(self, monthly_data: dict[str, Any]) -> float:
        """Calculate year-over-year growth rate."""
        if not monthly_data:
            return 0.0

        months = sorted(monthly_data.keys())
        if len(months) < 12:
            return 0.0

        # Compare latest month to same month previous year
        latest_month = months[-1]
        year_ago_month = months[-13] if len(months) >= 13 else months[0]

        current_value = monthly_data[latest_month]["total_leads"]
        previous_value = monthly_data[year_ago_month]["total_leads"]

        if previous_value == 0:
            return 0.0

        return (current_value - previous_value) / previous_value

    def _detect_seasonality(self, monthly_data: dict[str, Any]) -> dict[str, Any]:
        """Detect seasonal patterns in the data."""
        if not monthly_data:
            return {"has_seasonality": False}

        # Simple seasonality detection
        # Group by month across years and look for patterns
        month_averages = {}
        for month_key, data in monthly_data.items():
            month = int(month_key.split("-")[1])
            if month not in month_averages:
                month_averages[month] = []
            month_averages[month].append(data["total_leads"])

        # Calculate coefficient of variation for each month
        month_variations = {}
        for month, values in month_averages.items():
            if len(values) > 1:
                mean_val = sum(values) / len(values)
                variance = sum((x - mean_val) ** 2 for x in values) / len(values)
                std_dev = variance**0.5
                cv = std_dev / mean_val if mean_val > 0 else 0
                month_variations[month] = cv

        # If any month has high variation, consider it seasonal
        has_seasonality = any(cv > 0.3 for cv in month_variations.values())

        return {
            "has_seasonality": has_seasonality,
            "month_variations": month_variations,
            "peak_months": [
                month for month, cv in month_variations.items() if cv > 0.4
            ],
        }

    async def generate_market_report(
        self,
        firm_id: UUID,
        days: int = 90,
    ) -> dict[str, Any]:
        """Generate comprehensive market intelligence report."""
        try:
            # Get recent market analysis
            result = await self.db.execute(
                """
                SELECT * FROM market_intelligence_predictions
                WHERE firm_id = :firm_id
                AND created_at >= NOW() - INTERVAL ':days days'
                ORDER BY created_at DESC
                LIMIT 1
                """,
                {"firm_id": firm_id, "days": days},
            )

            analysis = result.fetchone()
            if not analysis:
                return {
                    "status": "no_recent_analysis",
                    "recommendation": "Run market analysis first",
                }

            # Generate executive summary
            executive_summary = {
                "market_outlook": analysis.overall_market_trend,
                "growth_rate": analysis.market_growth_rate,
                "key_opportunities": len(analysis.high_opportunity_areas or []),
                "risk_level": "medium",  # Would calculate based on risk factors
                "recommended_actions": len(analysis.recommendations_implemented or {}),
            }

            return {
                "firm_id": firm_id,
                "report_period_days": days,
                "executive_summary": executive_summary,
                "detailed_analysis": {
                    "market_trends": analysis.demand_forecast,
                    "competitive_landscape": analysis.competitor_analysis,
                    "opportunities": analysis.high_opportunity_areas,
                    "expansion_markets": analysis.expansion_opportunities,
                },
                "recommendations": {
                    "immediate_priorities": analysis.recommendations_implemented,
                    "investment_areas": analysis.investment_priorities,
                },
                "confidence_score": analysis.confidence_score,
                "generated_at": datetime.utcnow(),
                "next_analysis_due": datetime.utcnow() + timedelta(days=30),
            }

        except Exception as e:
            logger.error(f"Error generating market report: {e}")
            raise
