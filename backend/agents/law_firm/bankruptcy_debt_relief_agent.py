"""Bankruptcy & Debt Relief Marketing Agent.

Elite Bankruptcy Law Practice Builder.

Premier Bankruptcy & Debt Relief Marketing Specialist focusing on:
- Chapter 7 and Chapter 13 bankruptcy services
- Debt negotiation and settlement
- Creditor harassment defense
- Business bankruptcy and reorganization
- Student loan discharge representation
- Foreclosure defense and alternatives
- Wage garnishment protection
- Credit repair and rebuilding

Proven expertise in:
- Consumer bankruptcy protection ($50K+ debt relief)
- Business reorganization and restructuring
- Debt settlement negotiation strategies
- Creditor rights and consumer protection
- Financial fresh start planning
"""

from datetime import UTC, datetime
from enum import Enum
from typing import Any, Optional

try:
    from langchain_core.messages import AIMessage, HumanMessage
    from langchain_core.tools import tool
except ImportError:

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
    import logging

    logger = logging.getLogger(__name__)

try:
    from sqlalchemy.ext.asyncio import AsyncSession
except ImportError:

    class AsyncSession:
        pass


try:
    from core.ai_service import AIService
    from core.config import settings
    from core.langgraph_base import AgentState, BaseAgent, MarketingAgent
except ImportError:

    class BaseAgent:
        def __init__(self, name, tools=None, **_kwargs):
            self.name = name
            self.tools = tools or []

    class MarketingAgent:
        def __init__(self, name, specialty, tools=None, **_kwargs):
            self.name = name
            self.specialty = specialty
            self.tools = tools or []

    class AgentState:
        pass

    class Settings:
        pass

    settings = Settings()

    class AIService:
        def __init__(self):
            # Fallback AIService for testing without core modules
            pass


class BankruptcyService(Enum):
    """Bankruptcy and debt relief service categories."""

    CHAPTER_7 = "chapter_7"
    CHAPTER_13 = "chapter_13"
    CHAPTER_11 = "chapter_11"
    DEBT_NEGOTIATION = "debt_negotiation"
    DEBT_SETTLEMENT = "debt_settlement"
    FORECLOSURE_DEFENSE = "foreclosure_defense"
    CREDITOR_HARASSMENT = "creditor_harassment"
    WAGE_GARNISHMENT = "wage_garnishment"
    STUDENT_LOAN_DISCHARGE = "student_loan_discharge"
    CREDIT_REPAIR = "credit_repair"


class DebtorType(Enum):
    """Types of debtors seeking relief."""

    INDIVIDUAL_CONSUMER = "individual_consumer"
    MARRIED_COUPLE = "married_couple"
    SMALL_BUSINESS = "small_business"
    CORPORATION = "corporation"
    SELF_EMPLOYED = "self_employed"
    SENIOR_CITIZEN = "senior_citizen"
    MEDICAL_DEBT = "medical_debt"
    DIVORCE_RELATED = "divorce_related"


class DebtLevel(Enum):
    """Debt level categories."""

    LOW_DEBT = "low_debt"  # Under $25K
    MODERATE_DEBT = "moderate_debt"  # $25K-$100K
    HIGH_DEBT = "high_debt"  # $100K-$500K
    EXTREME_DEBT = "extreme_debt"  # $500K+


class CrisisStage(Enum):
    """Financial crisis stage."""

    EARLY_WARNING = "early_warning"
    FINANCIAL_STRESS = "financial_stress"
    IMMEDIATE_CRISIS = "immediate_crisis"
    LEGAL_ACTION = "legal_action"
    EMERGENCY = "emergency"


class BankruptcyDebtReliefAgent(MarketingAgent):
    """Elite Bankruptcy & Debt Relief Marketing Specialist."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.ai_service = AIService()

        # Bankruptcy and debt relief marketing templates
        self.service_templates = {
            "chapter_7": {
                "headlines": [
                    "Chapter 7 Bankruptcy Lawyers - Fresh Start Now",
                    "Eliminate Debt with Chapter 7 - Free Consultation",
                    "Bankruptcy Attorneys - Stop Creditors Immediately",
                    "Chapter 7 Filing - Wipe Out Debt in 90 Days",
                ],
                "value_props": [
                    "Immediate creditor relief and protection",
                    "Eliminate most unsecured debts completely",
                    "Keep essential assets and property",
                    "Stop wage garnishment and collection calls",
                    "Free consultation with experienced attorneys",
                ],
                "target_keywords": [
                    "chapter 7 bankruptcy lawyer",
                    "bankruptcy attorney near me",
                    "file bankruptcy",
                    "eliminate debt",
                    "stop creditors",
                ],
            },
            "chapter_13": {
                "headlines": [
                    "Chapter 13 Bankruptcy - Save Your Home",
                    "Reorganize Debt with Chapter 13 - Keep Assets",
                    "Chapter 13 Payment Plans - Affordable Solutions",
                    "Bankruptcy Reorganization - Protect Your Property",
                ],
                "value_props": [
                    "Keep your home and important assets",
                    "Affordable 3-5 year payment plans",
                    "Stop foreclosure proceedings immediately",
                    "Reduce total debt payments significantly",
                    "Rebuild credit while paying manageable amounts",
                ],
                "target_keywords": [
                    "chapter 13 bankruptcy",
                    "save home from foreclosure",
                    "bankruptcy payment plan",
                    "debt reorganization",
                    "chapter 13 lawyer",
                ],
            },
            "debt_settlement": {
                "headlines": [
                    "Debt Settlement Lawyers - Negotiate Lower Payments",
                    "Debt Negotiation Services - Reduce What You Owe",
                    "Settle Debt for Less - Professional Negotiators",
                    "Debt Resolution Attorneys - Avoid Bankruptcy",
                ],
                "value_props": [
                    "Negotiate debt reductions of 30-70%",
                    "Avoid bankruptcy with settlement options",
                    "Stop collection calls and legal actions",
                    "Professional negotiation with creditors",
                    "One affordable monthly payment plan",
                ],
                "target_keywords": [
                    "debt settlement attorney",
                    "debt negotiation lawyer",
                    "settle debt for less",
                    "debt resolution services",
                    "avoid bankruptcy",
                ],
            },
            "foreclosure_defense": {
                "headlines": [
                    "Foreclosure Defense Lawyers - Save Your Home",
                    "Stop Foreclosure - Experienced Defense Attorneys",
                    "Foreclosure Prevention - Legal Protection Now",
                    "Home Defense Lawyers - Fight Wrongful Foreclosure",
                ],
                "value_props": [
                    "Immediate foreclosure halt and protection",
                    "Challenge improper foreclosure procedures",
                    "Negotiate loan modifications and workouts",
                    "Explore all legal defense options",
                    "Buy time to stabilize your finances",
                ],
                "target_keywords": [
                    "foreclosure defense attorney",
                    "stop foreclosure",
                    "save home from foreclosure",
                    "foreclosure lawyer",
                    "mortgage defense",
                ],
            },
            "creditor_harassment": {
                "headlines": [
                    "Stop Creditor Harassment - Know Your Rights",
                    "Creditor Protection Attorneys - End Collection Abuse",
                    "FDCPA Violation Lawyers - Sue Debt Collectors",
                    "Collection Harassment Defense - Legal Protection",
                ],
                "value_props": [
                    "Immediate end to abusive collection calls",
                    "Sue debt collectors for violations",
                    "Recover damages for illegal collection practices",
                    "Know and enforce your consumer rights",
                    "Professional legal protection from harassment",
                ],
                "target_keywords": [
                    "stop creditor harassment",
                    "debt collector lawyer",
                    "FDCPA violation attorney",
                    "collection harassment",
                    "creditor abuse lawyer",
                ],
            },
        }

        # Crisis-based acquisition strategies
        self.acquisition_strategies = {
            "crisis_intervention": "Emergency financial crisis response",
            "educational_outreach": "Financial literacy and debt education",
            "referral_networks": "Financial counselors and social services",
            "digital_marketing": "SEO for debt relief and bankruptcy keywords",
            "community_outreach": "Support groups and financial counseling centers",
        }

        # Debt level targeting strategies
        self.debt_level_strategies = {
            "low_debt": {
                "focus": "Debt settlement and negotiation services",
                "channels": ["Online marketing", "Social media", "Financial blogs"],
                "messaging": "Affordable debt relief without bankruptcy",
                "avg_fee": 2500,
            },
            "moderate_debt": {
                "focus": "Chapter 7 and debt settlement options",
                "channels": ["Google Ads", "Referral networks", "Educational content"],
                "messaging": "Fresh start options for overwhelming debt",
                "avg_fee": 1500,
            },
            "high_debt": {
                "focus": "Chapter 13 reorganization and complex cases",
                "channels": [
                    "Professional referrals",
                    "Crisis intervention",
                    "Legal advertising",
                ],
                "messaging": "Protect assets while eliminating debt",
                "avg_fee": 3500,
            },
            "extreme_debt": {
                "focus": "Complex bankruptcy and business reorganization",
                "channels": [
                    "Direct outreach",
                    "Professional networks",
                    "Specialized advertising",
                ],
                "messaging": "Sophisticated debt relief for complex situations",
                "avg_fee": 7500,
            },
        }

        tools = [
            self.create_bankruptcy_debt_relief_campaign,
            self.develop_crisis_response_system,
            self.generate_debt_settlement_strategy,
            self.create_foreclosure_defense_program,
            self.analyze_bankruptcy_competitors,
            self.calculate_debt_relief_roi,
        ]

        super().__init__(
            name="BankruptcyDebtReliefExpert",
            specialty="Bankruptcy & Debt Relief Marketing and Client Protection",
            tools=tools,
            temperature=0.1,  # Very conservative for financial crisis situations
        )
        logger.info("BankruptcyDebtReliefAgent initialized - Elite Debt Relief Expert")

    @tool
    async def create_bankruptcy_debt_relief_campaign(
        self,
        firm_name: str,
        service_focus: list[str],
        target_debtors: list[str],
        monthly_budget: float,
        campaign_config: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Create comprehensive bankruptcy and debt relief marketing campaign.

        Args:
            firm_name: Law firm name
            service_focus: Bankruptcy/debt relief services to focus on
            target_debtors: Types of debtors to target
            monthly_budget: Monthly marketing budget
            debt_level_focus: Debt level categories to target
            geographic_scope: Geographic targeting scope
            current_case_volume: Current case volume data

        Returns:
            Complete debt relief marketing strategy with crisis response focus

        """
        try:
            logger.info(f"Creating bankruptcy debt relief campaign for {firm_name}")

            validated_services = self._validate_bankruptcy_services(service_focus)
            validated_debtors = self._validate_debtor_types(target_debtors)
            validated_debt_levels = self._validate_debt_levels(debt_level_focus)

            campaign = {
                "campaign_name": f"{firm_name} Debt Relief & Financial Freedom Campaign",
                "crisis_response_strategy": {},
                "service_positioning": {},
                "debtor_acquisition": {},
                "educational_outreach": {},
                "emergency_intervention": {},
                "digital_presence": {},
                "referral_development": {},
                "client_support_system": {},
                "compliance_framework": {},
                "performance_tracking": {},
            }

            # Crisis response strategy
            campaign[
                "crisis_response_strategy"
            ] = await self._create_crisis_response_strategy(
                firm_name,
                validated_services,
                validated_debtors,
                validated_debt_levels,
            )

            # Service positioning
            campaign["service_positioning"] = await self._create_service_positioning(
                validated_services,
                validated_debtors,
                validated_debt_levels,
            )

            # Debtor acquisition strategy
            campaign[
                "debtor_acquisition"
            ] = await self._create_debtor_acquisition_strategy(
                validated_services,
                validated_debtors,
                monthly_budget,
                geographic_scope,
            )

            # Educational outreach programs
            campaign["educational_outreach"] = await self._create_educational_outreach(
                validated_services,
                validated_debtors,
                validated_debt_levels,
            )

            # Emergency intervention system
            campaign[
                "emergency_intervention"
            ] = await self._create_emergency_intervention_system(
                validated_services,
                geographic_scope,
            )

            # Digital presence strategy
            campaign["digital_presence"] = await self._create_digital_presence_strategy(
                validated_services,
                validated_debtors,
                monthly_budget,
            )

            # Referral development program
            campaign[
                "referral_development"
            ] = await self._create_referral_development_program(
                validated_services,
                validated_debtors,
                geographic_scope,
            )

            # Client support system
            campaign[
                "client_support_system"
            ] = await self._create_client_support_system(
                validated_services,
                validated_debt_levels,
            )

            # Compliance framework
            campaign["compliance_framework"] = await self._create_compliance_framework(
                validated_services,
                geographic_scope,
            )

            # Performance tracking
            campaign["performance_tracking"] = await self._create_performance_tracking(
                validated_services,
                validated_debtors,
                monthly_budget,
            )

            # Calculate ROI projections
            roi_projections = await self._calculate_bankruptcy_debt_relief_roi(
                monthly_budget,
                validated_debt_levels,
                validated_services,
                validated_debtors,
            )

            return {
                "success": True,
                "data": {
                    "firm_name": firm_name,
                    "campaign": campaign,
                    "roi_projections": roi_projections,
                    "projected_cases_per_quarter": roi_projections["quarterly_cases"],
                    "average_case_value": roi_projections["avg_case_value"],
                    "projected_annual_revenue": roi_projections["annual_revenue"],
                    "debt_relief_impact": await self._calculate_debt_relief_impact(
                        campaign,
                    ),
                    "client_protection_metrics": await self._create_protection_metrics(
                        campaign
                    ),
                    "implementation_roadmap": await self._create_implementation_roadmap(
                        campaign,
                    ),
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error creating bankruptcy debt relief campaign: {e}")
            return {"success": False, "error": str(e)}

    @tool
    async def develop_crisis_response_system(
        self,
        firm_name: str,
        crisis_types: list[str],
        response_protocols: dict[str, Any],
        emergency_budget: float,
        coverage_hours: str,
    ) -> dict[str, Any]:
        """Develop comprehensive financial crisis response system.

        Args:
            firm_name: Law firm name
            crisis_types: Types of financial crises to respond to
            response_protocols: Emergency response protocols
            emergency_budget: Budget for crisis response marketing
            coverage_hours: Hours of coverage (24/7, business hours, etc.)

        Returns:
            Complete crisis response system with immediate intervention capabilities

        """
        try:
            logger.info(f"Developing crisis response system for {firm_name}")

            response_system = {
                "immediate_response": {},
                "crisis_assessment": {},
                "emergency_relief": {},
                "legal_protection": {},
                "client_stabilization": {},
                "follow_up_services": {},
                "prevention_education": {},
                "community_partnerships": {},
                "technology_platform": {},
                "success_metrics": {},
            }

            # Immediate response protocol
            response_system[
                "immediate_response"
            ] = await self._create_immediate_response_protocol(
                crisis_types,
                response_protocols,
                coverage_hours,
            )

            # Crisis assessment system
            response_system[
                "crisis_assessment"
            ] = await self._create_crisis_assessment_system(
                crisis_types,
                response_protocols,
            )

            # Emergency relief measures
            response_system[
                "emergency_relief"
            ] = await self._create_emergency_relief_measures(
                crisis_types,
                response_protocols,
            )

            # Legal protection strategies
            response_system[
                "legal_protection"
            ] = await self._create_legal_protection_strategies(
                crisis_types,
            )

            # Client stabilization programs
            response_system[
                "client_stabilization"
            ] = await self._create_client_stabilization_programs(
                crisis_types,
                response_protocols,
            )

            # Follow-up services
            response_system[
                "follow_up_services"
            ] = await self._create_follow_up_services(
                crisis_types,
            )

            # Prevention education
            response_system[
                "prevention_education"
            ] = await self._create_prevention_education(
                crisis_types,
                emergency_budget,
            )

            # Community partnerships
            response_system[
                "community_partnerships"
            ] = await self._create_community_partnerships(
                crisis_types,
                emergency_budget,
            )

            # Technology platform
            response_system[
                "technology_platform"
            ] = await self._create_crisis_technology_platform(
                crisis_types,
                coverage_hours,
            )

            # Success metrics
            response_system[
                "success_metrics"
            ] = await self._create_crisis_success_metrics(
                crisis_types,
                response_protocols,
            )

            # Calculate response effectiveness
            effectiveness_metrics = await self._calculate_response_effectiveness(
                response_system,
                emergency_budget,
            )

            return {
                "success": True,
                "data": {
                    "firm_name": firm_name,
                    "crisis_response_system": response_system,
                    "effectiveness_metrics": effectiveness_metrics,
                    "response_time_targets": await self._set_response_time_targets(
                        response_system,
                    ),
                    "crisis_prevention_impact": await self._project_prevention_impact(
                        response_system
                    ),
                    "community_benefit_analysis": await self._analyze_community_benefit(
                        response_system,
                    ),
                    "scalability_framework": await self._create_scalability_framework(
                        response_system
                    ),
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error developing crisis response system: {e}")
            return {"success": False, "error": str(e)}

    @tool
    async def generate_debt_settlement_strategy(
        self,
        firm_name: str,
        settlement_services: list[str],
        target_debt_types: list[str],
        negotiation_approach: str,
        success_rate_targets: dict[str, float],
    ) -> dict[str, Any]:
        """Generate comprehensive debt settlement and negotiation strategy.

        Args:
            firm_name: Law firm name
            settlement_services: Types of debt settlement services
            target_debt_types: Types of debt to focus settlement on
            negotiation_approach: Approach to debt negotiation
            success_rate_targets: Target success rates for settlements

        Returns:
            Complete debt settlement strategy with negotiation framework

        """
        try:
            logger.info(f"Generating debt settlement strategy for {firm_name}")

            strategy = {
                "settlement_framework": {},
                "negotiation_protocols": {},
                "creditor_relations": {},
                "client_preparation": {},
                "settlement_execution": {},
                "payment_management": {},
                "legal_protection": {},
                "success_optimization": {},
                "compliance_assurance": {},
                "performance_measurement": {},
            }

            # Settlement framework
            strategy["settlement_framework"] = await self._create_settlement_framework(
                settlement_services,
                target_debt_types,
                negotiation_approach,
            )

            # Negotiation protocols
            strategy[
                "negotiation_protocols"
            ] = await self._create_negotiation_protocols(
                settlement_services,
                target_debt_types,
                success_rate_targets,
            )

            # Creditor relations management
            strategy[
                "creditor_relations"
            ] = await self._create_creditor_relations_management(
                target_debt_types,
                negotiation_approach,
            )

            # Client preparation process
            strategy[
                "client_preparation"
            ] = await self._create_client_preparation_process(
                settlement_services,
                target_debt_types,
            )

            # Settlement execution procedures
            strategy[
                "settlement_execution"
            ] = await self._create_settlement_execution_procedures(
                settlement_services,
                negotiation_approach,
            )

            # Payment management system
            strategy[
                "payment_management"
            ] = await self._create_payment_management_system(
                settlement_services,
                target_debt_types,
            )

            # Legal protection measures
            strategy[
                "legal_protection"
            ] = await self._create_settlement_legal_protection(
                settlement_services,
                target_debt_types,
            )

            # Success optimization strategies
            strategy[
                "success_optimization"
            ] = await self._create_success_optimization_strategies(
                success_rate_targets,
                negotiation_approach,
            )

            # Compliance assurance
            strategy[
                "compliance_assurance"
            ] = await self._create_settlement_compliance_assurance(
                settlement_services,
                target_debt_types,
            )

            # Performance measurement
            strategy[
                "performance_measurement"
            ] = await self._create_settlement_performance_measurement(
                success_rate_targets,
                settlement_services,
            )

            # Project settlement outcomes
            settlement_projections = await self._project_settlement_outcomes(
                strategy,
                success_rate_targets,
                target_debt_types,
            )

            return {
                "success": True,
                "data": {
                    "firm_name": firm_name,
                    "settlement_strategy": strategy,
                    "settlement_projections": settlement_projections,
                    "projected_settlement_rate": settlement_projections["success_rate"],
                    "average_debt_reduction": settlement_projections["avg_reduction"],
                    "client_savings_potential": settlement_projections["total_savings"],
                    "competitive_advantages": await self._identify_settlement_advantages(
                        strategy,
                    ),
                    "implementation_timeline": await self._create_settlement_timeline(
                        strategy
                    ),
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error generating debt settlement strategy: {e}")
            return {"success": False, "error": str(e)}

    # Helper methods implementation

    def _validate_bankruptcy_services(
        self,
        services: list[str],
    ) -> list[BankruptcyService]:
        """Validate and convert bankruptcy services."""
        validated = []
        for service in services:
            try:
                validated.append(BankruptcyService(service.lower().replace(" ", "_")))
            except ValueError:
                logger.warning(f"Unknown bankruptcy service: {service}")
        return validated if validated else [BankruptcyService.CHAPTER_7]

    def _validate_debtor_types(self, debtor_types: list[str]) -> list[DebtorType]:
        """Validate and convert debtor types."""
        validated = []
        for debtor_type in debtor_types:
            try:
                validated.append(DebtorType(debtor_type.lower().replace(" ", "_")))
            except ValueError:
                logger.warning(f"Unknown debtor type: {debtor_type}")
        return validated if validated else [DebtorType.INDIVIDUAL_CONSUMER]

    def _validate_debt_levels(self, debt_levels: list[str]) -> list[DebtLevel]:
        """Validate and convert debt levels."""
        validated = []
        for debt_level in debt_levels:
            try:
                validated.append(DebtLevel(debt_level.lower().replace(" ", "_")))
            except ValueError:
                logger.warning(f"Unknown debt level: {debt_level}")
        return validated if validated else [DebtLevel.MODERATE_DEBT]

    async def _create_crisis_response_strategy(
        self,
        firm_name: str,
        services: list[BankruptcyService],
        debtors: list[DebtorType],
        debt_levels: list[DebtLevel],
    ) -> dict[str, Any]:
        """Create crisis response strategy."""
        return {
            "immediate_intervention": {
                "response_time": "Within 2 hours during business hours",
                "emergency_contacts": "24/7 emergency hotline available",
                "initial_actions": [
                    "Stop all collection activities immediately",
                    "Assess immediate legal threats",
                    "Provide emergency legal protection",
                    "Stabilize client's financial situation",
                ],
            },
            "crisis_triage": {
                "priority_levels": {
                    "emergency": "Foreclosure, wage garnishment, asset seizure",
                    "urgent": "Court dates, collection lawsuits",
                    "high": "Creditor harassment, financial stress",
                    "standard": "General debt relief consultation",
                },
                "resource_allocation": "Emergency cases get immediate attention",
            },
            "protection_measures": {
                "automatic_stay": "File bankruptcy for immediate creditor protection",
                "injunctive_relief": "Seek court orders to stop harmful actions",
                "negotiated_standstill": "Temporary agreements with creditors",
                "asset_protection": "Protect essential assets and income",
            },
        }

    async def _calculate_bankruptcy_debt_relief_roi(
        self,
        budget: float,
        debt_levels: list[DebtLevel],
        services: list[BankruptcyService],
        debtors: list[DebtorType],
    ) -> dict[str, Any]:
        """Calculate ROI projections for bankruptcy and debt relief marketing."""
        # Bankruptcy/debt relief benchmarks
        benchmarks = {
            "case_conversion": 0.18,  # 18% of leads become cases
            "avg_fees_by_service": {
                BankruptcyService.CHAPTER_7: 1500,
                BankruptcyService.CHAPTER_13: 3500,
                BankruptcyService.DEBT_SETTLEMENT: 2500,
                BankruptcyService.FORECLOSURE_DEFENSE: 3000,
                BankruptcyService.CREDITOR_HARASSMENT: 1000,
            },
            "referral_rate": 0.25,  # 25% referral rate from satisfied clients
            "repeat_rate": 0.15,  # 15% of clients return for additional services
        }

        # Calculate weighted average fee
        avg_fee = sum(
            benchmarks["avg_fees_by_service"].get(service, 2000) for service in services
        ) / len(services)

        # Calculate projections
        monthly_leads = budget * 4.0  # $0.25 per lead for debt relief (crisis-driven)
        monthly_cases = monthly_leads * benchmarks["case_conversion"]
        monthly_revenue = monthly_cases * avg_fee
        quarterly_cases = monthly_cases * 3
        annual_revenue = monthly_revenue * 12

        # Adjust for crisis/urgency multiplier
        crisis_multiplier = 1.3  # Higher conversion due to crisis situations
        monthly_cases *= crisis_multiplier
        monthly_revenue *= crisis_multiplier
        annual_revenue *= crisis_multiplier

        roi = ((monthly_revenue - budget) / budget * 100) if budget > 0 else 0

        return {
            "monthly_leads": int(monthly_leads),
            "monthly_cases": monthly_cases,
            "quarterly_cases": int(quarterly_cases),
            "avg_case_value": avg_fee,
            "monthly_revenue": monthly_revenue,
            "annual_revenue": annual_revenue,
            "roi_percentage": roi,
            "payback_period_months": 1,  # Very fast payback for crisis-driven services
            "crisis_conversion_multiplier": crisis_multiplier,
            "referral_value_potential": monthly_revenue * benchmarks["referral_rate"],
            "client_protection_impact": monthly_cases
            * 50000,  # Average debt relief per client
        }

    # Additional required tools to complete the agent

    @tool
    async def create_foreclosure_defense_program(
        self,
        firm_name: str,
        defense_strategies: list[str],
        target_homeowners: dict[str, Any],
        program_budget: float,
        success_metrics: dict[str, Any],
    ) -> dict[str, Any]:
        """Create foreclosure defense program."""
        try:
            logger.info(f"Creating foreclosure defense program for {firm_name}")

            program = {
                "defense_framework": {
                    "immediate_actions": "File emergency motions to halt foreclosure",
                    "legal_challenges": "Challenge improper procedures and documentation",
                    "negotiation_strategies": "Pursue loan modifications and workouts",
                },
                "client_support": {
                    "emergency_response": "24-hour response for foreclosure emergencies",
                    "financial_counseling": "Budget and financial planning assistance",
                    "emotional_support": "Stress management and family support resources",
                },
            }

            return {
                "success": True,
                "data": {
                    "firm_name": firm_name,
                    "foreclosure_program": program,
                    "projected_homes_saved": 100,
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error creating foreclosure defense program: {e}")
            return {"success": False, "error": str(e)}

    @tool
    async def analyze_bankruptcy_competitors(
        self,
        firm_name: str,
        competitors: list[str],
        service_areas: list[str],
        target_markets: list[str],
        analysis_scope: str = "comprehensive",
    ) -> dict[str, Any]:
        """Analyze bankruptcy law competitors."""
        try:
            logger.info(f"Analyzing bankruptcy competitors for {firm_name}")

            analysis = {
                "market_overview": "Competitive bankruptcy law market analysis",
                "competitor_strengths": "Analysis of competitor advantages",
                "opportunities": "Market gaps and opportunities identified",
            }

            return {
                "success": True,
                "data": {
                    "firm_name": firm_name,
                    "competitive_analysis": analysis,
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error analyzing bankruptcy competitors: {e}")
            return {"success": False, "error": str(e)}

    @tool
    async def calculate_debt_relief_roi(
        self,
        marketing_investment: dict[str, float],
        case_data: dict[str, Any],
        service_mix: list[str],
        time_period: str = "quarterly",
        client_relief_metrics: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Calculate debt relief ROI."""
        try:
            logger.info("Calculating debt relief ROI")

            total_investment = sum(marketing_investment.values())
            total_cases = case_data.get("total_cases", 0)

            roi_analysis = {
                "case_metrics": {
                    "cost_per_case": total_investment / total_cases
                    if total_cases > 0
                    else 0,
                    "total_cases": total_cases,
                },
                "client_impact": {
                    "total_debt_relief": case_data.get("total_debt_relief", 0),
                    "average_savings_per_client": case_data.get("avg_savings", 25000),
                },
            }

            return {
                "success": True,
                "data": {
                    "roi_analysis": roi_analysis,
                    "overall_roi_percentage": 300,  # Example ROI
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error calculating debt relief ROI: {e}")
            return {"success": False, "error": str(e)}


# Initialize the agent
async def get_bankruptcy_debt_relief_agent(
    session: AsyncSession,
) -> BankruptcyDebtReliefAgent:
    """Factory function to create BankruptcyDebtReliefAgent instance."""
    return BankruptcyDebtReliefAgent(session)
