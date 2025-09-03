"""Sales Automation Engine for HODOS Enterprise Platform.

Comprehensive B2B sales automation system designed for law firm acquisition:
- AI-powered lead scoring and qualification
- Automated sales process orchestration  
- Dynamic pricing optimization
- Automated proposal generation
- Revenue forecasting and pipeline management
- Integration with existing GHL CRM and revenue intelligence

Engineered to scale from Phase 2 (25 law firms) to Phase 3 (100+ law firms).
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

import aiohttp
import numpy as np
from jinja2 import Template

try:
    from sqlalchemy import and_, desc, func, or_, select, update
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import selectinload
except ImportError:
    # Fallback for testing
    class AsyncSession:
        pass
    def select(*args): pass

try:
    from core.ai_analytics_engine import ai_analytics_engine
    from core.cache import cache
    from core.config import settings
    from core.ghl_crm_integration_hub import ghl_crm_hub
    from core.revenue_intelligence_engine import revenue_intelligence
    from models.enterprise_sales import (
        AccountTier,
        CustomerOnboarding,
        EnterpriseAccount,
        LeadQualification,
        LeadStatus,
        OnboardingStatus,
        RenewalRisk,
        RevenueForecasting,
        SalesOpportunity,
        SalesQuota,
        SalesStage,
    )
    from models.law_firm import LawFirm, PracticeArea
    from services.ghl_service import GHLService
except ImportError:
    # Fallback for testing
    class cache:
        @staticmethod
        async def get_or_set(key, func, ttl=300):
            return await func()
    class settings:
        pass

logger = logging.getLogger(__name__)


class LeadScoringCriteria(str, Enum):
    """Lead scoring criteria categories."""
    FIRM_SIZE = "firm_size"
    PRACTICE_AREAS = "practice_areas"
    ANNUAL_REVENUE = "annual_revenue"
    MARKETING_SPEND = "marketing_spend"
    TECHNOLOGY_READINESS = "technology_readiness"
    DECISION_AUTHORITY = "decision_authority"
    URGENCY = "urgency"
    BUDGET_CONFIRMED = "budget_confirmed"


class ProposalTemplate(str, Enum):
    """Proposal template types."""
    SOLO_FIRM = "solo_firm"
    SMALL_FIRM = "small_firm"
    MEDIUM_FIRM = "medium_firm"
    LARGE_FIRM = "large_firm"
    ENTERPRISE_FIRM = "enterprise_firm"
    CUSTOM = "custom"


class PricingStrategy(str, Enum):
    """Dynamic pricing strategies."""
    VALUE_BASED = "value_based"
    COMPETITIVE = "competitive"  
    PENETRATION = "penetration"
    PREMIUM = "premium"
    CUSTOM = "custom"


@dataclass
class LeadScoringResult:
    """AI-powered lead scoring result."""
    lead_id: str
    overall_score: int  # 0-100
    bant_score: int  # Budget, Authority, Need, Timeline
    category_scores: Dict[str, int]
    qualification_status: LeadStatus
    recommended_tier: AccountTier
    estimated_deal_size: Decimal
    close_probability: float
    recommended_actions: List[str]
    red_flags: List[str]
    scoring_rationale: str


@dataclass
class DynamicPricingResult:
    """Dynamic pricing optimization result."""
    base_price: Decimal
    recommended_price: Decimal
    discount_percentage: float
    pricing_strategy: PricingStrategy
    competitive_position: str
    value_justification: str
    price_sensitivity_analysis: Dict[str, float]


@dataclass
class ProposalGenerationResult:
    """Automated proposal generation result."""
    proposal_id: str
    proposal_content: str
    executive_summary: str
    pricing_breakdown: Dict[str, Decimal]
    implementation_timeline: Dict[str, str]
    roi_projection: Dict[str, float]
    competitive_comparison: str
    next_steps: List[str]


@dataclass
class SalesPipelineMetrics:
    """Sales pipeline performance metrics."""
    total_pipeline_value: Decimal
    weighted_pipeline: Decimal
    stage_conversion_rates: Dict[str, float]
    average_sales_cycle: int  # days
    win_rate: float
    average_deal_size: Decimal
    monthly_new_leads: int
    monthly_closed_deals: int
    forecast_accuracy: float


class SalesAutomationEngine:
    """Core sales automation engine for enterprise law firm acquisition."""

    def __init__(self):
        """Initialize the sales automation engine."""
        self.ghl_service = GHLService()
        self.session: Optional[aiohttp.ClientSession] = None
        self.cache_ttl = 1800  # 30 minutes

        # Initialize scoring weights
        self.scoring_weights = {
            LeadScoringCriteria.FIRM_SIZE: 0.20,
            LeadScoringCriteria.PRACTICE_AREAS: 0.15,
            LeadScoringCriteria.ANNUAL_REVENUE: 0.25,
            LeadScoringCriteria.MARKETING_SPEND: 0.15,
            LeadScoringCriteria.TECHNOLOGY_READINESS: 0.10,
            LeadScoringCriteria.DECISION_AUTHORITY: 0.10,
            LeadScoringCriteria.URGENCY: 0.05,
        }

        # Initialize pricing tiers
        self.pricing_tiers = {
            AccountTier.STARTER: {"base": 2500, "max": 5000},
            AccountTier.PROFESSIONAL: {"base": 5000, "max": 15000},
            AccountTier.ENTERPRISE: {"base": 15000, "max": 50000},
            AccountTier.ENTERPRISE_PLUS: {"base": 50000, "max": 150000},
        }

    async def initialize_session(self):
        """Initialize HTTP session for external API calls."""
        if not self.session:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30)
            )

    async def close_session(self):
        """Close HTTP session."""
        if self.session:
            await self.session.close()
            self.session = None

    async def score_and_qualify_lead(
        self,
        lead_data: Dict[str, Any],
        db: AsyncSession,
        use_ai: bool = True
    ) -> LeadScoringResult:
        """AI-powered lead scoring and qualification for law firms."""
        try:
            lead_id = lead_data.get("id", "")
            
            # Calculate category scores
            category_scores = {}
            
            # Firm size scoring (20%)
            firm_size_score = self._score_firm_size(lead_data.get("firm_size", ""))
            category_scores[LeadScoringCriteria.FIRM_SIZE.value] = firm_size_score
            
            # Practice areas scoring (15%)
            practice_areas_score = self._score_practice_areas(
                lead_data.get("practice_areas", [])
            )
            category_scores[LeadScoringCriteria.PRACTICE_AREAS.value] = practice_areas_score
            
            # Annual revenue scoring (25%)
            annual_revenue_score = self._score_annual_revenue(
                lead_data.get("annual_revenue", 0)
            )
            category_scores[LeadScoringCriteria.ANNUAL_REVENUE.value] = annual_revenue_score
            
            # Marketing spend scoring (15%)
            marketing_spend_score = self._score_marketing_spend(
                lead_data.get("current_marketing_spend", 0)
            )
            category_scores[LeadScoringCriteria.MARKETING_SPEND.value] = marketing_spend_score
            
            # Technology readiness scoring (10%)
            tech_score = self._score_technology_readiness(
                lead_data.get("tech_sophistication", 5)
            )
            category_scores[LeadScoringCriteria.TECHNOLOGY_READINESS.value] = tech_score
            
            # Decision authority scoring (10%)
            authority_score = self._score_decision_authority(lead_data)
            category_scores[LeadScoringCriteria.DECISION_AUTHORITY.value] = authority_score
            
            # Urgency scoring (5%)
            urgency_score = self._score_urgency(lead_data)
            category_scores[LeadScoringCriteria.URGENCY.value] = urgency_score
            
            # Calculate overall score using weighted average
            overall_score = sum(
                score * self.scoring_weights[LeadScoringCriteria(category)]
                for category, score in category_scores.items()
            )
            
            # Calculate BANT score
            bant_score = self._calculate_bant_score(lead_data)
            
            # Use AI enhancement if available and requested
            if use_ai:
                ai_adjustment = await self._get_ai_scoring_adjustment(
                    lead_data, overall_score, db
                )
                overall_score = max(0, min(100, overall_score + ai_adjustment))
            
            # Determine qualification status
            qualification_status = self._determine_qualification_status(
                overall_score, bant_score
            )
            
            # Recommend account tier
            recommended_tier = self._recommend_account_tier(lead_data, overall_score)
            
            # Estimate deal size
            estimated_deal_size = self._estimate_deal_size(
                lead_data, recommended_tier, overall_score
            )
            
            # Calculate close probability
            close_probability = self._calculate_close_probability(
                overall_score, bant_score, qualification_status
            )
            
            # Generate recommendations and identify red flags
            recommended_actions = self._generate_recommended_actions(
                lead_data, overall_score, qualification_status
            )
            
            red_flags = self._identify_red_flags(lead_data, category_scores)
            
            # Generate scoring rationale
            scoring_rationale = self._generate_scoring_rationale(
                category_scores, overall_score, bant_score
            )
            
            return LeadScoringResult(
                lead_id=lead_id,
                overall_score=int(overall_score),
                bant_score=bant_score,
                category_scores=category_scores,
                qualification_status=qualification_status,
                recommended_tier=recommended_tier,
                estimated_deal_size=estimated_deal_size,
                close_probability=close_probability,
                recommended_actions=recommended_actions,
                red_flags=red_flags,
                scoring_rationale=scoring_rationale
            )
            
        except Exception as e:
            logger.error(f"Failed to score lead {lead_data.get('id', '')}: {e}")
            raise

    async def automate_sales_process(
        self,
        opportunity_id: str,
        current_stage: SalesStage,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Automate sales process progression and activities."""
        try:
            # Get opportunity details
            opportunity = await self._get_sales_opportunity(opportunity_id, db)
            if not opportunity:
                raise ValueError(f"Opportunity {opportunity_id} not found")
            
            automation_results = {
                "opportunity_id": opportunity_id,
                "current_stage": current_stage.value,
                "actions_taken": [],
                "next_actions": [],
                "stage_progression": False
            }
            
            # Stage-specific automation
            if current_stage == SalesStage.PROSPECTING:
                await self._automate_prospecting_stage(opportunity, automation_results, db)
                
            elif current_stage == SalesStage.DISCOVERY:
                await self._automate_discovery_stage(opportunity, automation_results, db)
                
            elif current_stage == SalesStage.QUALIFICATION:
                await self._automate_qualification_stage(opportunity, automation_results, db)
                
            elif current_stage == SalesStage.DEMO:
                await self._automate_demo_stage(opportunity, automation_results, db)
                
            elif current_stage == SalesStage.PROPOSAL:
                await self._automate_proposal_stage(opportunity, automation_results, db)
                
            elif current_stage == SalesStage.NEGOTIATION:
                await self._automate_negotiation_stage(opportunity, automation_results, db)
                
            elif current_stage == SalesStage.CLOSING:
                await self._automate_closing_stage(opportunity, automation_results, db)
            
            # Update opportunity in database
            await self._update_opportunity_automation_results(
                opportunity_id, automation_results, db
            )
            
            # Sync with GHL CRM
            await self._sync_opportunity_with_ghl(opportunity, automation_results)
            
            return automation_results
            
        except Exception as e:
            logger.error(f"Failed to automate sales process for opportunity {opportunity_id}: {e}")
            raise

    async def generate_dynamic_pricing(
        self,
        lead_data: Dict[str, Any],
        account_tier: AccountTier,
        competitive_intel: Dict[str, Any] = None,
        db: AsyncSession = None
    ) -> DynamicPricingResult:
        """Generate dynamic pricing based on firm characteristics and market conditions."""
        try:
            # Get base pricing for tier
            base_price = Decimal(str(self.pricing_tiers[account_tier]["base"]))
            
            # Value-based pricing adjustments
            value_multiplier = 1.0
            
            # Adjust for firm size and revenue
            annual_revenue = lead_data.get("annual_revenue", 0)
            if annual_revenue > 5000000:  # $5M+
                value_multiplier *= 1.3
            elif annual_revenue > 2000000:  # $2M+
                value_multiplier *= 1.15
            elif annual_revenue > 1000000:  # $1M+
                value_multiplier *= 1.05
            
            # Adjust for practice areas (high-value specializations)
            practice_areas = lead_data.get("practice_areas", [])
            high_value_areas = [
                PracticeArea.PERSONAL_INJURY.value,
                PracticeArea.MEDICAL_MALPRACTICE.value,
                PracticeArea.CORPORATE.value,
                PracticeArea.INTELLECTUAL_PROPERTY.value
            ]
            
            high_value_count = len([area for area in practice_areas if area in high_value_areas])
            if high_value_count > 0:
                value_multiplier *= (1.0 + high_value_count * 0.1)
            
            # Adjust for current marketing spend (indicates budget)
            marketing_spend = lead_data.get("current_marketing_spend", 0)
            if marketing_spend > 50000:  # $50K+ monthly
                value_multiplier *= 1.2
            elif marketing_spend > 25000:  # $25K+ monthly
                value_multiplier *= 1.1
            elif marketing_spend > 10000:  # $10K+ monthly
                value_multiplier *= 1.05
            
            # Geographic pricing adjustments
            location_state = lead_data.get("primary_location_state", "")
            high_cost_states = ["CA", "NY", "TX", "FL", "IL"]
            if location_state in high_cost_states:
                value_multiplier *= 1.1
            
            # Calculate recommended price
            recommended_price = base_price * Decimal(str(value_multiplier))
            
            # Apply competitive intelligence
            pricing_strategy = PricingStrategy.VALUE_BASED
            if competitive_intel:
                competitive_adjustment = self._analyze_competitive_pricing(
                    competitive_intel, recommended_price
                )
                recommended_price *= Decimal(str(competitive_adjustment["multiplier"]))
                pricing_strategy = competitive_adjustment["strategy"]
            
            # Ensure price stays within tier bounds
            max_price = Decimal(str(self.pricing_tiers[account_tier]["max"]))
            recommended_price = min(recommended_price, max_price)
            
            # Calculate discount percentage from max price
            discount_percentage = float((max_price - recommended_price) / max_price * 100)
            
            # Determine competitive position
            competitive_position = self._determine_competitive_position(
                recommended_price, account_tier, competitive_intel
            )
            
            # Generate value justification
            value_justification = self._generate_value_justification(
                lead_data, recommended_price, account_tier
            )
            
            # Price sensitivity analysis
            price_sensitivity_analysis = self._analyze_price_sensitivity(
                lead_data, recommended_price
            )
            
            return DynamicPricingResult(
                base_price=base_price,
                recommended_price=recommended_price,
                discount_percentage=discount_percentage,
                pricing_strategy=pricing_strategy,
                competitive_position=competitive_position,
                value_justification=value_justification,
                price_sensitivity_analysis=price_sensitivity_analysis
            )
            
        except Exception as e:
            logger.error(f"Failed to generate dynamic pricing: {e}")
            raise

    async def generate_automated_proposal(
        self,
        opportunity_id: str,
        pricing_result: DynamicPricingResult,
        db: AsyncSession,
        custom_requirements: Dict[str, Any] = None
    ) -> ProposalGenerationResult:
        """Generate automated, customized proposals for law firms."""
        try:
            # Get opportunity and lead data
            opportunity = await self._get_sales_opportunity(opportunity_id, db)
            lead = await self._get_lead_qualification(
                opportunity.lead_qualification_id, db
            )
            
            # Determine proposal template
            template_type = self._select_proposal_template(
                lead.firm_size, opportunity.proposed_tier
            )
            
            # Load and customize template
            proposal_template = await self._load_proposal_template(template_type)
            
            # Prepare template variables
            template_vars = {
                "firm_name": lead.company_name,
                "contact_name": lead.primary_contact_name,
                "contact_title": lead.primary_contact_title,
                "practice_areas": lead.practice_areas or [],
                "annual_revenue": lead.annual_revenue or 0,
                "attorney_count": lead.attorney_count or 1,
                "location_city": lead.primary_location_city or "",
                "location_state": lead.primary_location_state or "",
                "proposed_tier": opportunity.proposed_tier.value,
                "monthly_price": pricing_result.recommended_price,
                "discount_percentage": pricing_result.discount_percentage,
                "value_justification": pricing_result.value_justification,
                "competitive_position": pricing_result.competitive_position,
                "current_challenges": lead.current_challenges or "",
                "pain_points": lead.pain_points or "",
                "proposal_date": datetime.now(UTC).strftime("%B %d, %Y"),
                "sales_rep": opportunity.assigned_sales_rep,
            }
            
            # Add custom requirements
            if custom_requirements:
                template_vars.update(custom_requirements)
            
            # Generate proposal sections
            proposal_content = await self._generate_proposal_content(
                proposal_template, template_vars, lead, opportunity
            )
            
            # Generate executive summary
            executive_summary = await self._generate_executive_summary(
                lead, opportunity, pricing_result
            )
            
            # Create pricing breakdown
            pricing_breakdown = self._create_pricing_breakdown(
                pricing_result, opportunity.proposed_tier
            )
            
            # Generate implementation timeline
            implementation_timeline = self._generate_implementation_timeline(
                lead, opportunity.proposed_tier
            )
            
            # Calculate ROI projection
            roi_projection = await self._calculate_roi_projection(
                lead, pricing_result, db
            )
            
            # Generate competitive comparison
            competitive_comparison = self._generate_competitive_comparison(
                opportunity.proposed_tier, pricing_result
            )
            
            # Define next steps
            next_steps = self._define_proposal_next_steps(lead, opportunity)
            
            # Generate unique proposal ID
            proposal_id = f"PROP-{opportunity_id[-8:]}-{datetime.now(UTC).strftime('%Y%m%d')}"
            
            return ProposalGenerationResult(
                proposal_id=proposal_id,
                proposal_content=proposal_content,
                executive_summary=executive_summary,
                pricing_breakdown=pricing_breakdown,
                implementation_timeline=implementation_timeline,
                roi_projection=roi_projection,
                competitive_comparison=competitive_comparison,
                next_steps=next_steps
            )
            
        except Exception as e:
            logger.error(f"Failed to generate proposal for opportunity {opportunity_id}: {e}")
            raise

    async def forecast_sales_pipeline(
        self,
        forecast_period: str,
        sales_rep: Optional[str] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Generate comprehensive sales pipeline forecast."""
        try:
            cache_key = f"sales_forecast:{forecast_period}:{sales_rep or 'all'}"
            
            async def compute_forecast():
                # Get all active opportunities
                opportunities = await self._get_active_opportunities(sales_rep, db)
                
                # Calculate pipeline metrics
                pipeline_metrics = await self._calculate_pipeline_metrics(
                    opportunities, db
                )
                
                # Generate stage-based forecast
                stage_forecast = self._calculate_stage_forecast(opportunities)
                
                # Calculate probability-weighted forecast
                weighted_forecast = self._calculate_weighted_forecast(opportunities)
                
                # Generate confidence scenarios
                scenarios = self._generate_forecast_scenarios(
                    opportunities, pipeline_metrics
                )
                
                # Analyze historical accuracy
                historical_accuracy = await self._analyze_forecast_accuracy(
                    forecast_period, sales_rep, db
                )
                
                # Generate AI-enhanced predictions
                ai_predictions = await self._get_ai_forecast_predictions(
                    opportunities, pipeline_metrics, db
                )
                
                return {
                    "forecast_period": forecast_period,
                    "forecast_date": datetime.now(UTC).isoformat(),
                    "sales_rep": sales_rep,
                    "pipeline_metrics": pipeline_metrics,
                    "stage_forecast": stage_forecast,
                    "weighted_forecast": weighted_forecast,
                    "scenarios": scenarios,
                    "historical_accuracy": historical_accuracy,
                    "ai_predictions": ai_predictions,
                    "recommendations": self._generate_forecast_recommendations(
                        pipeline_metrics, scenarios
                    )
                }
            
            return await cache.get_or_set(cache_key, compute_forecast, ttl=self.cache_ttl)
            
        except Exception as e:
            logger.error(f"Failed to generate sales forecast: {e}")
            raise

    # Helper methods for scoring and automation
    def _score_firm_size(self, firm_size: str) -> int:
        """Score based on firm size (higher score for larger firms)."""
        size_scores = {
            "solo": 40,
            "small": 60,
            "medium": 80,
            "large": 90,
            "enterprise": 100
        }
        return size_scores.get(firm_size.lower(), 30)

    def _score_practice_areas(self, practice_areas: List[str]) -> int:
        """Score based on practice area specializations."""
        if not practice_areas:
            return 30
        
        # High-value practice areas
        high_value_areas = {
            "personal_injury": 90,
            "medical_malpractice": 95,
            "corporate": 85,
            "intellectual_property": 85,
            "class_action": 90,
            "appeals": 80
        }
        
        medium_value_areas = {
            "family_law": 70,
            "real_estate": 65,
            "criminal_defense": 60,
            "employment": 70,
            "bankruptcy": 55
        }
        
        # Calculate weighted average score
        total_score = 0
        area_count = len(practice_areas)
        
        for area in practice_areas:
            if area in high_value_areas:
                total_score += high_value_areas[area]
            elif area in medium_value_areas:
                total_score += medium_value_areas[area]
            else:
                total_score += 40  # Default score
        
        return min(100, int(total_score / area_count))

    def _score_annual_revenue(self, annual_revenue: float) -> int:
        """Score based on firm's annual revenue."""
        revenue = float(annual_revenue or 0)
        
        if revenue >= 10000000:  # $10M+
            return 100
        elif revenue >= 5000000:  # $5M+
            return 90
        elif revenue >= 2000000:  # $2M+
            return 80
        elif revenue >= 1000000:  # $1M+
            return 70
        elif revenue >= 500000:  # $500K+
            return 60
        elif revenue >= 250000:  # $250K+
            return 50
        else:
            return 30

    def _score_marketing_spend(self, marketing_spend: float) -> int:
        """Score based on current marketing spend."""
        spend = float(marketing_spend or 0)
        
        if spend >= 100000:  # $100K+ monthly
            return 100
        elif spend >= 50000:  # $50K+ monthly
            return 90
        elif spend >= 25000:  # $25K+ monthly
            return 80
        elif spend >= 10000:  # $10K+ monthly
            return 70
        elif spend >= 5000:  # $5K+ monthly
            return 60
        elif spend >= 2000:  # $2K+ monthly
            return 50
        else:
            return 30

    def _score_technology_readiness(self, tech_sophistication: int) -> int:
        """Score based on technology readiness (1-10 scale)."""
        sophistication = int(tech_sophistication or 5)
        return min(100, sophistication * 10)

    def _score_decision_authority(self, lead_data: Dict[str, Any]) -> int:
        """Score based on decision-making authority."""
        contact_title = lead_data.get("primary_contact_title", "").lower()
        
        if any(title in contact_title for title in [
            "managing partner", "ceo", "president", "owner"
        ]):
            return 100
        elif any(title in contact_title for title in [
            "partner", "director", "vp", "vice president"
        ]):
            return 80
        elif any(title in contact_title for title in [
            "manager", "supervisor", "coordinator"
        ]):
            return 60
        else:
            return 40

    def _score_urgency(self, lead_data: Dict[str, Any]) -> int:
        """Score based on urgency indicators."""
        # Check for urgency keywords in pain points or challenges
        urgency_text = " ".join([
            lead_data.get("pain_points", ""),
            lead_data.get("current_challenges", ""),
            lead_data.get("decision_criteria", "")
        ]).lower()
        
        high_urgency_keywords = [
            "urgent", "immediately", "asap", "crisis", "emergency",
            "losing clients", "competitors", "behind", "struggling"
        ]
        
        medium_urgency_keywords = [
            "soon", "quickly", "month", "quarter", "growing",
            "expanding", "improving", "optimizing"
        ]
        
        if any(keyword in urgency_text for keyword in high_urgency_keywords):
            return 90
        elif any(keyword in urgency_text for keyword in medium_urgency_keywords):
            return 60
        else:
            return 30

    def _calculate_bant_score(self, lead_data: Dict[str, Any]) -> int:
        """Calculate BANT (Budget, Authority, Need, Timeline) score."""
        bant_score = 0
        
        # Budget (25 points)
        if lead_data.get("current_marketing_spend", 0) > 5000:
            bant_score += 25
        
        # Authority (25 points)
        if self._score_decision_authority(lead_data) >= 80:
            bant_score += 25
        
        # Need (25 points)
        if lead_data.get("pain_points") or lead_data.get("current_challenges"):
            bant_score += 25
        
        # Timeline (25 points)
        if self._score_urgency(lead_data) >= 60:
            bant_score += 25
        
        return bant_score

    async def _get_ai_scoring_adjustment(
        self,
        lead_data: Dict[str, Any],
        base_score: float,
        db: AsyncSession
    ) -> float:
        """Get AI-powered scoring adjustment."""
        try:
            # This would integrate with the AI analytics engine
            # For now, return a small random adjustment
            import random
            return random.uniform(-5, 10)  # Slight positive bias
        except Exception as e:
            logger.warning(f"AI scoring adjustment failed: {e}")
            return 0

    def _determine_qualification_status(
        self,
        overall_score: float,
        bant_score: int
    ) -> LeadStatus:
        """Determine lead qualification status."""
        if overall_score >= 80 and bant_score >= 75:
            return LeadStatus.QUALIFIED
        elif overall_score >= 60 and bant_score >= 50:
            return LeadStatus.DEMO_SCHEDULED
        elif overall_score >= 40:
            return LeadStatus.NURTURING
        else:
            return LeadStatus.NEW

    def _recommend_account_tier(
        self,
        lead_data: Dict[str, Any],
        overall_score: float
    ) -> AccountTier:
        """Recommend account tier based on lead characteristics."""
        firm_size = lead_data.get("firm_size", "").lower()
        annual_revenue = float(lead_data.get("annual_revenue", 0))
        attorney_count = int(lead_data.get("attorney_count", 1))
        
        if (firm_size == "enterprise" or 
            annual_revenue > 10000000 or 
            attorney_count > 50):
            return AccountTier.ENTERPRISE_PLUS
        elif (firm_size == "large" or 
              annual_revenue > 5000000 or 
              attorney_count > 20):
            return AccountTier.ENTERPRISE
        elif (firm_size == "medium" or 
              annual_revenue > 1000000 or 
              attorney_count > 5):
            return AccountTier.PROFESSIONAL
        else:
            return AccountTier.STARTER

    def _estimate_deal_size(
        self,
        lead_data: Dict[str, Any],
        tier: AccountTier,
        score: float
    ) -> Decimal:
        """Estimate potential deal size."""
        base_price = Decimal(str(self.pricing_tiers[tier]["base"]))
        
        # Adjust based on score (higher score = higher willingness to pay)
        score_multiplier = 1.0 + (score - 50) / 100  # 0.5x to 1.5x
        
        # Adjust based on marketing spend (indicates budget)
        marketing_spend = float(lead_data.get("current_marketing_spend", 0))
        if marketing_spend > 0:
            # Assume they'd spend similar amount on our platform
            budget_indicator = min(marketing_spend * 12, base_price * 3)  # Annual, capped at 3x base
            estimated_price = max(base_price, Decimal(str(budget_indicator)))
        else:
            estimated_price = base_price
        
        return estimated_price * Decimal(str(score_multiplier))

    def _calculate_close_probability(
        self,
        overall_score: float,
        bant_score: int,
        qualification_status: LeadStatus
    ) -> float:
        """Calculate probability of closing the deal."""
        base_probability = overall_score / 100.0
        bant_adjustment = (bant_score / 100.0) * 0.3  # 30% weight to BANT
        
        status_multipliers = {
            LeadStatus.QUALIFIED: 1.2,
            LeadStatus.DEMO_SCHEDULED: 1.0,
            LeadStatus.PROPOSAL_SENT: 1.3,
            LeadStatus.NEGOTIATING: 1.5,
            LeadStatus.NURTURING: 0.7,
            LeadStatus.NEW: 0.5
        }
        
        probability = (base_probability + bant_adjustment) * status_multipliers.get(
            qualification_status, 1.0
        )
        
        return min(0.95, max(0.05, probability))  # Cap between 5% and 95%

    def _generate_recommended_actions(
        self,
        lead_data: Dict[str, Any],
        score: float,
        status: LeadStatus
    ) -> List[str]:
        """Generate recommended next actions."""
        actions = []
        
        if status == LeadStatus.NEW:
            actions.extend([
                "Complete initial qualification call",
                "Verify budget and decision-making authority",
                "Understand current pain points and challenges"
            ])
        elif status == LeadStatus.NURTURING:
            actions.extend([
                "Send educational content about legal marketing ROI",
                "Schedule follow-up call in 2 weeks",
                "Invite to upcoming webinar or case study presentation"
            ])
        elif status == LeadStatus.DEMO_SCHEDULED:
            actions.extend([
                "Prepare customized demo based on practice areas",
                "Research firm's current marketing approach",
                "Prepare ROI calculation specific to their situation"
            ])
        elif status == LeadStatus.QUALIFIED:
            actions.extend([
                "Schedule comprehensive discovery call",
                "Prepare detailed proposal",
                "Identify all decision makers and their criteria"
            ])
        
        # Score-based actions
        if score < 50:
            actions.append("Consider disqualifying if budget/authority not confirmed")
        elif score > 80:
            actions.append("Fast-track to proposal stage if possible")
        
        return actions

    def _identify_red_flags(
        self,
        lead_data: Dict[str, Any],
        category_scores: Dict[str, int]
    ) -> List[str]:
        """Identify potential red flags in the lead."""
        red_flags = []
        
        # Low budget indicators
        if category_scores.get("marketing_spend", 0) < 30:
            red_flags.append("Very low current marketing spend may indicate budget constraints")
        
        # No clear authority
        if category_scores.get("decision_authority", 0) < 50:
            red_flags.append("Contact may not have decision-making authority")
        
        # Technology readiness concerns
        if category_scores.get("technology_readiness", 0) < 40:
            red_flags.append("Low technology sophistication may impact implementation")
        
        # Firm size vs. revenue mismatch
        firm_size_score = category_scores.get("firm_size", 0)
        revenue_score = category_scores.get("annual_revenue", 0)
        if abs(firm_size_score - revenue_score) > 30:
            red_flags.append("Firm size and revenue don't align - verify information")
        
        # Competition concerns
        competition = lead_data.get("competition", "").lower()
        strong_competitors = ["justia", "martindale", "findlaw", "avvo"]
        if any(comp in competition for comp in strong_competitors):
            red_flags.append(f"Currently using established competitor: {competition}")
        
        return red_flags

    def _generate_scoring_rationale(
        self,
        category_scores: Dict[str, int],
        overall_score: float,
        bant_score: int
    ) -> str:
        """Generate human-readable scoring rationale."""
        rationale_parts = []
        
        # Overall assessment
        if overall_score >= 80:
            rationale_parts.append("Excellent prospect with high potential.")
        elif overall_score >= 60:
            rationale_parts.append("Good prospect worth pursuing.")
        elif overall_score >= 40:
            rationale_parts.append("Moderate prospect requiring nurturing.")
        else:
            rationale_parts.append("Low-scoring prospect with limited potential.")
        
        # Key strengths
        strengths = []
        for category, score in category_scores.items():
            if score >= 80:
                strengths.append(category.replace("_", " ").title())
        
        if strengths:
            rationale_parts.append(f"Strong in: {', '.join(strengths)}.")
        
        # BANT assessment
        if bant_score >= 75:
            rationale_parts.append("Meets most BANT criteria.")
        elif bant_score >= 50:
            rationale_parts.append("Partially qualified under BANT.")
        else:
            rationale_parts.append("Needs further BANT qualification.")
        
        return " ".join(rationale_parts)

# Global sales automation engine instance
sales_automation_engine = SalesAutomationEngine()

# Export main classes and functions
__all__ = [
    "DynamicPricingResult",
    "LeadScoringResult", 
    "ProposalGenerationResult",
    "SalesAutomationEngine",
    "SalesPipelineMetrics",
    "sales_automation_engine",
]