"""Law Firm Performance Monitoring Service.

Specialized performance monitoring for law firm operations including:
- Case management efficiency tracking
- Client acquisition and retention metrics
- Marketing campaign ROI for legal services
- Attorney productivity and utilization
- Revenue per case and practice area analysis
- Client satisfaction and Net Promoter Score
- Compliance performance indicators
"""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from decimal import Decimal

import redis.asyncio as redis
from loguru import logger
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from core.config_secure import settings
from core.database import get_db
from core.monitoring import (
    track_campaign_metrics,
    track_user_activity,
    track_revenue,
    legal_compliance_violations,
    attorney_client_privilege_breaches,
    SENTRY_AVAILABLE,
)

if SENTRY_AVAILABLE:
    import sentry_sdk


class PracticeArea(Enum):
    """Legal practice areas."""
    PERSONAL_INJURY = "personal_injury"
    FAMILY_LAW = "family_law"
    CRIMINAL_DEFENSE = "criminal_defense"
    CORPORATE_LAW = "corporate_law"
    REAL_ESTATE = "real_estate"
    IMMIGRATION = "immigration"
    BANKRUPTCY = "bankruptcy"
    ESTATE_PLANNING = "estate_planning"
    EMPLOYMENT_LAW = "employment_law"
    INTELLECTUAL_PROPERTY = "intellectual_property"


class CaseStatus(Enum):
    """Case status options."""
    NEW = "new"
    IN_PROGRESS = "in_progress"
    DISCOVERY = "discovery"
    NEGOTIATION = "negotiation"
    TRIAL = "trial"
    SETTLEMENT = "settlement"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"
    DISMISSED = "dismissed"


class ClientType(Enum):
    """Client type classification."""
    INDIVIDUAL = "individual"
    SMALL_BUSINESS = "small_business"
    CORPORATION = "corporation"
    NON_PROFIT = "non_profit"
    GOVERNMENT = "government"
    REFERRAL = "referral"


@dataclass
class CaseMetrics:
    """Case performance metrics."""
    case_id: str
    practice_area: PracticeArea
    status: CaseStatus
    client_type: ClientType
    attorney_assigned: str
    start_date: datetime
    estimated_close_date: Optional[datetime]
    actual_close_date: Optional[datetime]
    billable_hours: Decimal
    total_fees: Decimal
    expenses: Decimal
    settlement_amount: Optional[Decimal]
    client_satisfaction_score: Optional[float]
    case_complexity_score: float
    time_to_resolution_days: Optional[int]
    referral_source: Optional[str]


@dataclass
class AttorneyMetrics:
    """Attorney performance metrics."""
    attorney_id: str
    name: str
    practice_areas: List[PracticeArea]
    total_cases: int
    active_cases: int
    billable_hours_month: Decimal
    billable_hours_target: Decimal
    utilization_rate: float
    average_case_value: Decimal
    win_rate: float
    client_satisfaction_avg: float
    revenue_generated_month: Decimal
    cases_closed_month: int
    specialization_score: float


@dataclass
class ClientAcquisitionMetrics:
    """Client acquisition and marketing metrics."""
    period_start: datetime
    period_end: datetime
    total_leads: int
    qualified_leads: int
    conversion_rate: float
    cost_per_lead: Decimal
    cost_per_acquisition: Decimal
    lead_sources: Dict[str, int]
    practice_area_distribution: Dict[str, int]
    average_case_value: Decimal
    lifetime_value: Decimal
    referral_rate: float


@dataclass
class RevenueMetrics:
    """Revenue and financial performance metrics."""
    period_start: datetime
    period_end: datetime
    total_revenue: Decimal
    billable_hours_revenue: Decimal
    contingency_revenue: Decimal
    flat_fee_revenue: Decimal
    collection_rate: float
    accounts_receivable: Decimal
    average_collection_time_days: int
    revenue_by_practice_area: Dict[str, Decimal]
    revenue_per_attorney: Dict[str, Decimal]
    profit_margin: float


class LawFirmPerformanceMonitoringService:
    """Comprehensive performance monitoring for law firm operations."""
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.performance_cache: Dict[str, Any] = {}
        self.cache_ttl = 300  # 5 minutes
        self.monitoring_active = False
        
        # Performance thresholds
        self.performance_thresholds = {
            "attorney_utilization_target": 0.75,  # 75% billable hour utilization
            "case_resolution_time_target": 180,   # 6 months average
            "client_satisfaction_target": 4.0,    # 4.0/5.0 rating
            "win_rate_target": 0.70,             # 70% success rate
            "collection_rate_target": 0.90,      # 90% collection rate
            "lead_conversion_target": 0.15,      # 15% lead to client conversion
            "referral_rate_target": 0.30,        # 30% referral rate
        }
        
        # KPI categories for legal industry
        self.legal_kpis = {
            "financial": [
                "total_revenue", "billable_hours_revenue", "collection_rate",
                "profit_margin", "average_case_value", "revenue_per_attorney"
            ],
            "operational": [
                "case_resolution_time", "attorney_utilization", "case_load_per_attorney",
                "billable_hour_efficiency", "case_complexity_distribution"
            ],
            "client": [
                "client_satisfaction", "client_retention", "referral_rate",
                "net_promoter_score", "client_acquisition_cost", "lifetime_value"
            ],
            "marketing": [
                "lead_conversion_rate", "cost_per_lead", "marketing_roi",
                "channel_effectiveness", "practice_area_growth", "brand_awareness"
            ],
            "compliance": [
                "audit_trail_integrity", "privilege_breach_incidents",
                "compliance_violations", "data_security_score", "regulatory_adherence"
            ]
        }
        
    async def initialize(self):
        """Initialize the law firm performance monitoring service."""
        try:
            # Connect to Redis for caching
            self.redis_client = redis.from_url(settings.REDIS_URL)
            await self.redis_client.ping()
            logger.info("Law firm performance monitoring connected to Redis")
            
            # Start background monitoring tasks
            asyncio.create_task(self.performance_data_collector())
            asyncio.create_task(self.kpi_calculator())
            asyncio.create_task(self.performance_alert_monitor())
            
            self.monitoring_active = True
            logger.info("Law firm performance monitoring service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize law firm performance monitoring: {e}")
            raise
    
    async def track_case_performance(
        self,
        case_id: str,
        practice_area: PracticeArea,
        status: CaseStatus,
        client_type: ClientType,
        attorney_id: str,
        billable_hours: Decimal = Decimal("0"),
        total_fees: Decimal = Decimal("0"),
        expenses: Decimal = Decimal("0"),
        settlement_amount: Optional[Decimal] = None,
        client_satisfaction: Optional[float] = None,
    ):
        """Track individual case performance metrics."""
        try:
            # Create case metrics record
            case_metrics = {
                "case_id": case_id,
                "practice_area": practice_area.value,
                "status": status.value,
                "client_type": client_type.value,
                "attorney_id": attorney_id,
                "billable_hours": float(billable_hours),
                "total_fees": float(total_fees),
                "expenses": float(expenses),
                "settlement_amount": float(settlement_amount) if settlement_amount else None,
                "client_satisfaction": client_satisfaction,
                "timestamp": datetime.now(UTC).isoformat(),
                "last_updated": datetime.now(UTC).isoformat(),
            }
            
            # Store in Redis
            if self.redis_client:
                await self.redis_client.hset(
                    f"case_metrics:{case_id}",
                    mapping=case_metrics
                )
                
                # Add to practice area index
                await self.redis_client.sadd(
                    f"practice_area:{practice_area.value}:cases",
                    case_id
                )
                
                # Add to attorney case index
                await self.redis_client.sadd(
                    f"attorney:{attorney_id}:cases",
                    case_id
                )
            
            # Track revenue
            if total_fees > 0:
                track_revenue(
                    amount=float(total_fees),
                    workspace_id=f"law_firm_{practice_area.value}",
                    source="legal_fees"
                )
            
            # Log activity
            logger.info(
                f"Case performance tracked: {case_id}",
                extra={
                    "case_id": case_id,
                    "practice_area": practice_area.value,
                    "status": status.value,
                    "attorney_id": attorney_id,
                    "total_fees": float(total_fees),
                    "billable_hours": float(billable_hours),
                }
            )
            
        except Exception as e:
            logger.error(f"Failed to track case performance for {case_id}: {e}")
    
    async def track_attorney_performance(
        self,
        attorney_id: str,
        name: str,
        practice_areas: List[PracticeArea],
        billable_hours_month: Decimal,
        billable_hours_target: Decimal,
        cases_handled: int,
        revenue_generated: Decimal,
    ):
        """Track attorney performance metrics."""
        try:
            utilization_rate = float(billable_hours_month / billable_hours_target) if billable_hours_target > 0 else 0.0
            
            attorney_metrics = {
                "attorney_id": attorney_id,
                "name": name,
                "practice_areas": [pa.value for pa in practice_areas],
                "billable_hours_month": float(billable_hours_month),
                "billable_hours_target": float(billable_hours_target),
                "utilization_rate": utilization_rate,
                "cases_handled": cases_handled,
                "revenue_generated": float(revenue_generated),
                "timestamp": datetime.now(UTC).isoformat(),
            }
            
            # Store in Redis
            if self.redis_client:
                await self.redis_client.hset(
                    f"attorney_metrics:{attorney_id}",
                    mapping=attorney_metrics
                )
            
            # Check performance thresholds
            if utilization_rate < self.performance_thresholds["attorney_utilization_target"]:
                await self.create_performance_alert(
                    alert_type="low_attorney_utilization",
                    severity="warning",
                    message=f"Attorney {name} utilization rate ({utilization_rate:.1%}) below target",
                    metadata={
                        "attorney_id": attorney_id,
                        "utilization_rate": utilization_rate,
                        "target": self.performance_thresholds["attorney_utilization_target"],
                    }
                )
            
            logger.info(
                f"Attorney performance tracked: {attorney_id}",
                extra={
                    "attorney_id": attorney_id,
                    "utilization_rate": utilization_rate,
                    "revenue_generated": float(revenue_generated),
                    "cases_handled": cases_handled,
                }
            )
            
        except Exception as e:
            logger.error(f"Failed to track attorney performance for {attorney_id}: {e}")
    
    async def track_client_acquisition(
        self,
        lead_source: str,
        practice_area: PracticeArea,
        client_type: ClientType,
        conversion_cost: Decimal,
        converted: bool,
        case_value: Optional[Decimal] = None,
    ):
        """Track client acquisition and marketing effectiveness."""
        try:
            acquisition_data = {
                "lead_source": lead_source,
                "practice_area": practice_area.value,
                "client_type": client_type.value,
                "conversion_cost": float(conversion_cost),
                "converted": converted,
                "case_value": float(case_value) if case_value else None,
                "timestamp": datetime.now(UTC).isoformat(),
            }
            
            # Store in Redis
            if self.redis_client:
                await self.redis_client.lpush(
                    "client_acquisition_log",
                    json.dumps(acquisition_data)
                )
                
                # Track by source
                await self.redis_client.hincrby(
                    f"lead_source:{lead_source}:stats",
                    "total_leads",
                    1
                )
                
                if converted:
                    await self.redis_client.hincrby(
                        f"lead_source:{lead_source}:stats",
                        "conversions",
                        1
                    )
                    
                    if case_value:
                        await self.redis_client.hincrbyfloat(
                            f"lead_source:{lead_source}:stats",
                            "total_value",
                            float(case_value)
                        )
            
            # Track marketing campaign metrics
            track_campaign_metrics(
                campaign_id=f"{lead_source}_{practice_area.value}",
                workspace_id=f"law_firm_{practice_area.value}",
                platform=lead_source,
                spend=float(conversion_cost),
                revenue=float(case_value) if case_value else 0.0,
                conversions=1 if converted else 0,
            )
            
            logger.info(
                f"Client acquisition tracked: {lead_source} -> {practice_area.value}",
                extra={
                    "lead_source": lead_source,
                    "practice_area": practice_area.value,
                    "converted": converted,
                    "conversion_cost": float(conversion_cost),
                }
            )
            
        except Exception as e:
            logger.error(f"Failed to track client acquisition: {e}")
    
    async def calculate_practice_area_performance(
        self,
        practice_area: PracticeArea,
        time_period_days: int = 30
    ) -> Dict[str, Any]:
        """Calculate comprehensive performance metrics for a practice area."""
        try:
            start_date = datetime.now(UTC) - timedelta(days=time_period_days)
            
            # Get all cases for this practice area
            case_ids = []
            if self.redis_client:
                case_ids = await self.redis_client.smembers(f"practice_area:{practice_area.value}:cases")
            
            total_revenue = Decimal("0")
            total_billable_hours = Decimal("0")
            total_cases = 0
            closed_cases = 0
            won_cases = 0
            total_client_satisfaction = 0.0
            satisfaction_responses = 0
            
            for case_id in case_ids:
                if self.redis_client:
                    case_data = await self.redis_client.hgetall(f"case_metrics:{case_id}")
                    if case_data:
                        case_timestamp = datetime.fromisoformat(case_data.get("timestamp", ""))
                        
                        if case_timestamp >= start_date:
                            total_cases += 1
                            total_revenue += Decimal(str(case_data.get("total_fees", "0")))
                            total_billable_hours += Decimal(str(case_data.get("billable_hours", "0")))
                            
                            status = case_data.get("status")
                            if status in ["closed_won", "closed_lost", "settlement", "dismissed"]:
                                closed_cases += 1
                                if status in ["closed_won", "settlement"]:
                                    won_cases += 1
                            
                            satisfaction = case_data.get("client_satisfaction")
                            if satisfaction:
                                total_client_satisfaction += float(satisfaction)
                                satisfaction_responses += 1
            
            # Calculate metrics
            win_rate = (won_cases / closed_cases) if closed_cases > 0 else 0.0
            avg_case_value = total_revenue / total_cases if total_cases > 0 else Decimal("0")
            avg_satisfaction = total_client_satisfaction / satisfaction_responses if satisfaction_responses > 0 else 0.0
            
            performance_metrics = {
                "practice_area": practice_area.value,
                "time_period_days": time_period_days,
                "total_cases": total_cases,
                "closed_cases": closed_cases,
                "win_rate": win_rate,
                "total_revenue": float(total_revenue),
                "average_case_value": float(avg_case_value),
                "total_billable_hours": float(total_billable_hours),
                "average_client_satisfaction": avg_satisfaction,
                "calculated_at": datetime.now(UTC).isoformat(),
            }
            
            # Cache results
            if self.redis_client:
                await self.redis_client.setex(
                    f"practice_area_performance:{practice_area.value}",
                    self.cache_ttl,
                    json.dumps(performance_metrics)
                )
            
            return performance_metrics
            
        except Exception as e:
            logger.error(f"Failed to calculate practice area performance for {practice_area.value}: {e}")
            return {}
    
    async def calculate_firm_kpis(self, time_period_days: int = 30) -> Dict[str, Any]:
        """Calculate comprehensive law firm KPIs."""
        try:
            kpi_results = {}
            
            # Financial KPIs
            kpi_results["financial"] = await self.calculate_financial_kpis(time_period_days)
            
            # Operational KPIs
            kpi_results["operational"] = await self.calculate_operational_kpis(time_period_days)
            
            # Client KPIs
            kpi_results["client"] = await self.calculate_client_kpis(time_period_days)
            
            # Marketing KPIs
            kpi_results["marketing"] = await self.calculate_marketing_kpis(time_period_days)
            
            # Compliance KPIs
            kpi_results["compliance"] = await self.calculate_compliance_kpis(time_period_days)
            
            # Overall firm performance score
            kpi_results["overall_score"] = await self.calculate_overall_performance_score(kpi_results)
            
            # Cache results
            if self.redis_client:
                await self.redis_client.setex(
                    f"firm_kpis:{time_period_days}d",
                    self.cache_ttl,
                    json.dumps(kpi_results)
                )
            
            return kpi_results
            
        except Exception as e:
            logger.error(f"Failed to calculate firm KPIs: {e}")
            return {}
    
    async def calculate_financial_kpis(self, time_period_days: int) -> Dict[str, Any]:
        """Calculate financial performance KPIs."""
        # This would query actual financial data from the database
        # For now, returning sample data structure
        return {
            "total_revenue": 125000.00,
            "billable_hours_revenue": 95000.00,
            "contingency_revenue": 20000.00,
            "flat_fee_revenue": 10000.00,
            "collection_rate": 0.92,
            "accounts_receivable": 45000.00,
            "profit_margin": 0.35,
            "revenue_growth_rate": 0.08,
            "average_hourly_rate": 350.00,
            "realization_rate": 0.88,
        }
    
    async def calculate_operational_kpis(self, time_period_days: int) -> Dict[str, Any]:
        """Calculate operational efficiency KPIs."""
        return {
            "average_case_resolution_days": 165,
            "attorney_utilization_rate": 0.78,
            "average_cases_per_attorney": 12,
            "billable_hour_efficiency": 0.82,
            "case_backlog": 45,
            "staff_productivity_index": 0.85,
            "technology_adoption_rate": 0.75,
            "process_automation_score": 0.60,
        }
    
    async def calculate_client_kpis(self, time_period_days: int) -> Dict[str, Any]:
        """Calculate client satisfaction and retention KPIs."""
        return {
            "average_client_satisfaction": 4.3,
            "net_promoter_score": 68,
            "client_retention_rate": 0.85,
            "referral_rate": 0.32,
            "client_lifetime_value": 15000.00,
            "client_acquisition_cost": 1200.00,
            "response_time_hours": 4.5,
            "complaint_resolution_time_days": 2.8,
        }
    
    async def calculate_marketing_kpis(self, time_period_days: int) -> Dict[str, Any]:
        """Calculate marketing effectiveness KPIs."""
        return {
            "lead_conversion_rate": 0.18,
            "cost_per_lead": 85.00,
            "cost_per_acquisition": 1200.00,
            "marketing_roi": 4.2,
            "website_conversion_rate": 0.12,
            "organic_traffic_growth": 0.15,
            "social_media_engagement": 0.08,
            "brand_awareness_score": 0.72,
        }
    
    async def calculate_compliance_kpis(self, time_period_days: int) -> Dict[str, Any]:
        """Calculate legal compliance KPIs."""
        try:
            # Get actual compliance metrics from monitoring system
            privilege_breaches = 0
            compliance_violations = 0
            audit_integrity = 98.5
            
            if self.redis_client:
                # Get recent privilege breaches
                breach_keys = await self.redis_client.keys("legal_violation:privilege_breach*")
                privilege_breaches = len(breach_keys)
                
                # Get compliance violations
                violation_keys = await self.redis_client.keys("legal_violation:compliance*")
                compliance_violations = len(violation_keys)
            
            return {
                "privilege_breach_incidents": privilege_breaches,
                "compliance_violations": compliance_violations,
                "audit_trail_integrity": audit_integrity,
                "data_security_score": 95.8,
                "regulatory_adherence_rate": 0.98,
                "training_completion_rate": 0.92,
                "policy_acknowledgment_rate": 0.96,
                "incident_response_time_minutes": 15,
            }
            
        except Exception as e:
            logger.error(f"Failed to calculate compliance KPIs: {e}")
            return {}
    
    async def calculate_overall_performance_score(self, kpis: Dict[str, Any]) -> float:
        """Calculate overall law firm performance score (0-100)."""
        try:
            # Weight different KPI categories
            weights = {
                "financial": 0.35,
                "operational": 0.25,
                "client": 0.20,
                "marketing": 0.10,
                "compliance": 0.10,
            }
            
            category_scores = {}
            
            # Calculate financial score
            financial = kpis.get("financial", {})
            financial_score = (
                min(financial.get("collection_rate", 0) * 100, 100) * 0.3 +
                min(financial.get("profit_margin", 0) * 200, 100) * 0.3 +
                min(financial.get("realization_rate", 0) * 100, 100) * 0.2 +
                min(financial.get("revenue_growth_rate", 0) * 500, 100) * 0.2
            )
            category_scores["financial"] = financial_score
            
            # Calculate operational score
            operational = kpis.get("operational", {})
            operational_score = (
                min(operational.get("attorney_utilization_rate", 0) * 100, 100) * 0.3 +
                min(operational.get("billable_hour_efficiency", 0) * 100, 100) * 0.3 +
                max(0, 100 - (operational.get("average_case_resolution_days", 180) / 180 * 100)) * 0.2 +
                min(operational.get("staff_productivity_index", 0) * 100, 100) * 0.2
            )
            category_scores["operational"] = operational_score
            
            # Calculate client score
            client = kpis.get("client", {})
            client_score = (
                min(client.get("average_client_satisfaction", 0) * 20, 100) * 0.3 +
                min(client.get("net_promoter_score", 0), 100) * 0.2 +
                min(client.get("client_retention_rate", 0) * 100, 100) * 0.3 +
                min(client.get("referral_rate", 0) * 250, 100) * 0.2
            )
            category_scores["client"] = client_score
            
            # Calculate marketing score
            marketing = kpis.get("marketing", {})
            marketing_score = (
                min(marketing.get("lead_conversion_rate", 0) * 500, 100) * 0.3 +
                min(marketing.get("marketing_roi", 0) * 20, 100) * 0.3 +
                min(marketing.get("website_conversion_rate", 0) * 800, 100) * 0.2 +
                min(marketing.get("brand_awareness_score", 0) * 100, 100) * 0.2
            )
            category_scores["marketing"] = marketing_score
            
            # Calculate compliance score
            compliance = kpis.get("compliance", {})
            compliance_score = (
                min(compliance.get("audit_trail_integrity", 0), 100) * 0.3 +
                min(compliance.get("data_security_score", 0), 100) * 0.3 +
                min(compliance.get("regulatory_adherence_rate", 0) * 100, 100) * 0.2 +
                max(0, 100 - compliance.get("privilege_breach_incidents", 0) * 50) * 0.2
            )
            category_scores["compliance"] = compliance_score
            
            # Calculate weighted overall score
            overall_score = sum(
                category_scores.get(category, 0) * weight
                for category, weight in weights.items()
            )
            
            return round(overall_score, 1)
            
        except Exception as e:
            logger.error(f"Failed to calculate overall performance score: {e}")
            return 0.0
    
    async def create_performance_alert(
        self,
        alert_type: str,
        severity: str,
        message: str,
        metadata: Dict[str, Any]
    ):
        """Create performance-related alert."""
        try:
            alert_data = {
                "alert_type": alert_type,
                "severity": severity,
                "message": message,
                "metadata": metadata,
                "timestamp": datetime.now(UTC).isoformat(),
            }
            
            # Store in Redis
            if self.redis_client:
                await self.redis_client.lpush(
                    "performance_alerts",
                    json.dumps(alert_data)
                )
            
            logger.warning(
                f"Performance alert: {message}",
                extra=alert_data
            )
            
        except Exception as e:
            logger.error(f"Failed to create performance alert: {e}")
    
    async def performance_data_collector(self):
        """Background task to collect performance data."""
        while self.monitoring_active:
            try:
                await asyncio.sleep(300)  # Run every 5 minutes
                
                # Collect performance data from various sources
                await self.collect_system_performance()
                await self.collect_user_activity_metrics()
                await self.update_performance_cache()
                
            except Exception as e:
                logger.error(f"Performance data collector error: {e}")
    
    async def kpi_calculator(self):
        """Background task to calculate KPIs."""
        while self.monitoring_active:
            try:
                await asyncio.sleep(1800)  # Run every 30 minutes
                
                # Calculate firm-wide KPIs
                await self.calculate_firm_kpis(30)  # 30-day metrics
                await self.calculate_firm_kpis(7)   # 7-day metrics
                
                logger.info("KPI calculation completed")
                
            except Exception as e:
                logger.error(f"KPI calculator error: {e}")
    
    async def performance_alert_monitor(self):
        """Monitor performance metrics and generate alerts."""
        while self.monitoring_active:
            try:
                await asyncio.sleep(600)  # Check every 10 minutes
                
                # Get current KPIs
                kpis = await self.calculate_firm_kpis(7)
                
                # Check thresholds and create alerts
                await self.check_performance_thresholds(kpis)
                
            except Exception as e:
                logger.error(f"Performance alert monitor error: {e}")
    
    async def check_performance_thresholds(self, kpis: Dict[str, Any]):
        """Check performance thresholds and create alerts."""
        try:
            # Check financial thresholds
            financial = kpis.get("financial", {})
            if financial.get("collection_rate", 1.0) < self.performance_thresholds["collection_rate_target"]:
                await self.create_performance_alert(
                    "low_collection_rate",
                    "warning",
                    f"Collection rate ({financial.get('collection_rate', 0):.1%}) below target",
                    {"current": financial.get("collection_rate"), "target": self.performance_thresholds["collection_rate_target"]}
                )
            
            # Check client satisfaction
            client = kpis.get("client", {})
            if client.get("average_client_satisfaction", 0) < self.performance_thresholds["client_satisfaction_target"]:
                await self.create_performance_alert(
                    "low_client_satisfaction",
                    "warning",
                    f"Client satisfaction ({client.get('average_client_satisfaction', 0):.1f}) below target",
                    {"current": client.get("average_client_satisfaction"), "target": self.performance_thresholds["client_satisfaction_target"]}
                )
            
            # Check compliance issues
            compliance = kpis.get("compliance", {})
            if compliance.get("privilege_breach_incidents", 0) > 0:
                await self.create_performance_alert(
                    "privilege_breach_detected",
                    "critical",
                    f"{compliance.get('privilege_breach_incidents')} privilege breach incidents detected",
                    {"incidents": compliance.get("privilege_breach_incidents")}
                )
                
        except Exception as e:
            logger.error(f"Failed to check performance thresholds: {e}")
    
    async def collect_system_performance(self):
        """Collect system performance metrics."""
        try:
            # This would collect actual system metrics
            # For now, just updating cache timestamp
            if self.redis_client:
                await self.redis_client.set(
                    "system_performance_last_update",
                    datetime.now(UTC).isoformat()
                )
                
        except Exception as e:
            logger.error(f"Failed to collect system performance: {e}")
    
    async def collect_user_activity_metrics(self):
        """Collect user activity and engagement metrics."""
        try:
            # Track user activity for attorneys, staff, and clients
            active_users = 25  # This would be calculated from actual data
            
            if self.redis_client:
                await self.redis_client.set("active_users_count", active_users)
                
        except Exception as e:
            logger.error(f"Failed to collect user activity metrics: {e}")
    
    async def update_performance_cache(self):
        """Update performance data cache."""
        try:
            # Update cache with latest performance data
            cache_data = {
                "last_updated": datetime.now(UTC).isoformat(),
                "cache_ttl": self.cache_ttl,
                "monitoring_active": self.monitoring_active,
            }
            
            if self.redis_client:
                await self.redis_client.setex(
                    "performance_cache_status",
                    self.cache_ttl,
                    json.dumps(cache_data)
                )
                
        except Exception as e:
            logger.error(f"Failed to update performance cache: {e}")
    
    async def get_performance_dashboard_data(self, time_period_days: int = 30) -> Dict[str, Any]:
        """Get comprehensive performance dashboard data."""
        try:
            # Check cache first
            cache_key = f"performance_dashboard:{time_period_days}d"
            
            if self.redis_client:
                cached_data = await self.redis_client.get(cache_key)
                if cached_data:
                    return json.loads(cached_data)
            
            # Calculate fresh data
            dashboard_data = {
                "period_days": time_period_days,
                "generated_at": datetime.now(UTC).isoformat(),
                "firm_kpis": await self.calculate_firm_kpis(time_period_days),
                "practice_area_performance": {},
                "attorney_rankings": await self.get_attorney_performance_rankings(),
                "client_metrics": await self.get_client_metrics_summary(),
                "marketing_effectiveness": await self.get_marketing_effectiveness_summary(),
                "compliance_status": await self.get_compliance_status_summary(),
            }
            
            # Calculate practice area performance
            for practice_area in PracticeArea:
                dashboard_data["practice_area_performance"][practice_area.value] = await self.calculate_practice_area_performance(practice_area, time_period_days)
            
            # Cache the results
            if self.redis_client:
                await self.redis_client.setex(
                    cache_key,
                    self.cache_ttl,
                    json.dumps(dashboard_data)
                )
            
            return dashboard_data
            
        except Exception as e:
            logger.error(f"Failed to get performance dashboard data: {e}")
            return {}
    
    async def get_attorney_performance_rankings(self) -> List[Dict[str, Any]]:
        """Get attorney performance rankings."""
        # This would query actual attorney performance data
        return [
            {
                "attorney_id": "att_001",
                "name": "Sarah Johnson",
                "utilization_rate": 0.85,
                "revenue_generated": 45000,
                "client_satisfaction": 4.8,
                "cases_won": 12,
                "rank": 1,
            },
            {
                "attorney_id": "att_002", 
                "name": "Michael Chen",
                "utilization_rate": 0.82,
                "revenue_generated": 42000,
                "client_satisfaction": 4.6,
                "cases_won": 10,
                "rank": 2,
            },
        ]
    
    async def get_client_metrics_summary(self) -> Dict[str, Any]:
        """Get client metrics summary."""
        return {
            "total_active_clients": 156,
            "new_clients_this_period": 23,
            "client_retention_rate": 0.87,
            "average_satisfaction_score": 4.4,
            "net_promoter_score": 72,
            "referral_percentage": 0.34,
        }
    
    async def get_marketing_effectiveness_summary(self) -> Dict[str, Any]:
        """Get marketing effectiveness summary."""
        return {
            "total_leads": 145,
            "conversion_rate": 0.19,
            "cost_per_lead": 78.50,
            "cost_per_acquisition": 1150.00,
            "roi": 4.8,
            "top_sources": [
                {"source": "Google Ads", "leads": 45, "conversions": 9},
                {"source": "Referrals", "leads": 38, "conversions": 12},
                {"source": "Website Organic", "leads": 32, "conversions": 5},
            ],
        }
    
    async def get_compliance_status_summary(self) -> Dict[str, Any]:
        """Get compliance status summary."""
        return {
            "overall_status": "compliant",
            "audit_score": 98.5,
            "privilege_breach_incidents": 0,
            "compliance_violations": 0,
            "data_security_score": 96.2,
            "last_audit_date": "2025-01-15",
            "next_audit_due": "2025-04-15",
        }
    
    async def shutdown(self):
        """Shutdown the performance monitoring service."""
        try:
            self.monitoring_active = False
            
            # Close Redis connection
            if self.redis_client:
                await self.redis_client.close()
            
            logger.info("Law firm performance monitoring service shut down successfully")
            
        except Exception as e:
            logger.error(f"Error shutting down performance monitoring service: {e}")


# Global service instance
law_firm_performance_service = LawFirmPerformanceMonitoringService()


# Convenience functions for tracking specific metrics

import json

async def track_case_outcome(
    case_id: str,
    practice_area: str,
    outcome: str,
    settlement_amount: Optional[float] = None,
    client_satisfaction: Optional[float] = None
):
    """Track case outcome and results."""
    await law_firm_performance_service.track_case_performance(
        case_id=case_id,
        practice_area=PracticeArea(practice_area),
        status=CaseStatus(outcome),
        client_type=ClientType.INDIVIDUAL,  # Would be determined from case data
        attorney_id="unknown",  # Would be determined from case data
        settlement_amount=Decimal(str(settlement_amount)) if settlement_amount else None,
        client_satisfaction=client_satisfaction,
    )


async def track_marketing_campaign_result(
    campaign_source: str,
    practice_area: str,
    leads_generated: int,
    conversions: int,
    total_cost: float,
    total_revenue: float
):
    """Track marketing campaign results."""
    for i in range(leads_generated):
        converted = i < conversions
        case_value = total_revenue / conversions if conversions > 0 and converted else None
        
        await law_firm_performance_service.track_client_acquisition(
            lead_source=campaign_source,
            practice_area=PracticeArea(practice_area),
            client_type=ClientType.INDIVIDUAL,
            conversion_cost=Decimal(str(total_cost / leads_generated)),
            converted=converted,
            case_value=Decimal(str(case_value)) if case_value else None,
        )