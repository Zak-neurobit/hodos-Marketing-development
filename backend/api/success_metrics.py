"""Success Metrics and KPI Tracking API for HODOS Law Firm Market Domination.

Comprehensive API endpoints for monitoring Phase 2 and Phase 3 success metrics:
- Real-time dashboard data
- Business intelligence analytics
- Risk management and early warning systems
- Strategic forecasting and predictive analytics
- Competitive intelligence and market positioning
"""

import logging
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Any
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import func, desc, and_, or_

from ..core.database import get_db
from ..models.success_metrics import (
    SuccessMetric,
    MetricMeasurement,
    MetricMilestone,
    Phase2Metrics,
    Phase3Metrics,
    BusinessIntelligenceDashboard,
    OperationalMetrics,
    RiskIndicator,
    RiskMeasurement,
    StrategicForecast,
    CompetitiveIntelligence,
    SuccessCelebration,
    MetricCategory,
    PhaseTarget,
    MetricStatus,
    RiskLevel,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/success-metrics", tags=["success-metrics"])


# Real-time Dashboard Endpoints
@router.get("/dashboard/overview")
async def get_dashboard_overview(db: AsyncSession = Depends(get_db)):
    """Get comprehensive dashboard overview with key metrics across all phases."""
    try:
        # Get latest Phase 2 metrics
        phase2_query = select(Phase2Metrics).order_by(desc(Phase2Metrics.measurement_date)).limit(1)
        phase2_result = await db.execute(phase2_query)
        phase2_metrics = phase2_result.scalar_one_or_none()
        
        # Get latest Phase 3 metrics
        phase3_query = select(Phase3Metrics).order_by(desc(Phase3Metrics.measurement_date)).limit(1)
        phase3_result = await db.execute(phase3_query)
        phase3_metrics = phase3_result.scalar_one_or_none()
        
        # Get latest BI metrics
        bi_query = select(BusinessIntelligenceDashboard).order_by(
            desc(BusinessIntelligenceDashboard.measurement_date),
            desc(BusinessIntelligenceDashboard.measurement_hour)
        ).limit(1)
        bi_result = await db.execute(bi_query)
        bi_metrics = bi_result.scalar_one_or_none()
        
        # Get active risk count
        risk_query = select(func.count(RiskIndicator.id)).where(RiskIndicator.status == "active")
        risk_result = await db.execute(risk_query)
        active_risks = risk_result.scalar() or 0
        
        # Get critical risk count
        critical_risk_query = select(func.count(RiskIndicator.id)).where(
            and_(RiskIndicator.status == "active", RiskIndicator.risk_level == RiskLevel.CRITICAL)
        )
        critical_risk_result = await db.execute(critical_risk_query)
        critical_risks = critical_risk_result.scalar() or 0
        
        # Get success metrics status summary
        metrics_query = select(
            SuccessMetric.status,
            func.count(SuccessMetric.id).label('count')
        ).where(SuccessMetric.is_active == True).group_by(SuccessMetric.status)
        metrics_result = await db.execute(metrics_query)
        metrics_status = {row.status: row.count for row in metrics_result}
        
        dashboard_data = {
            "phase_2": {
                "law_firms_acquired": phase2_metrics.total_law_firms_acquired if phase2_metrics else 0,
                "target_firms": 25,
                "firm_progress_percentage": (phase2_metrics.total_law_firms_acquired / 25 * 100) if phase2_metrics else 0,
                "monthly_recurring_revenue": float(phase2_metrics.monthly_recurring_revenue) if phase2_metrics else 0,
                "target_mrr": 250000,
                "mrr_progress_percentage": (float(phase2_metrics.monthly_recurring_revenue) / 250000 * 100) if phase2_metrics else 0,
                "customer_satisfaction": float(phase2_metrics.customer_satisfaction_score) if phase2_metrics and phase2_metrics.customer_satisfaction_score else 0,
                "target_satisfaction": 95,
                "uptime_percentage": float(phase2_metrics.uptime_percentage) if phase2_metrics else 0,
                "target_uptime": 99.5,
                "compliance_score": float(phase2_metrics.compliance_score_percentage) if phase2_metrics else 0,
                "target_compliance": 100,
            },
            "phase_3": {
                "law_firms_acquired": phase3_metrics.total_law_firms_acquired if phase3_metrics else 0,
                "target_firms": 100,
                "firm_progress_percentage": (phase3_metrics.total_law_firms_acquired / 100 * 100) if phase3_metrics else 0,
                "annual_recurring_revenue": float(phase3_metrics.annual_recurring_revenue) if phase3_metrics else 0,
                "target_arr_min": 1500000,
                "target_arr_max": 15000000,
                "market_share": float(phase3_metrics.market_share_percentage) if phase3_metrics else 0,
                "international_markets": phase3_metrics.international_markets if phase3_metrics else 0,
                "technology_score": float(phase3_metrics.technology_differentiation_score) if phase3_metrics else 0,
            },
            "real_time": {
                "current_mrr": float(bi_metrics.current_mrr) if bi_metrics else 0,
                "current_arr": float(bi_metrics.current_arr) if bi_metrics else 0,
                "daily_revenue": float(bi_metrics.daily_revenue) if bi_metrics else 0,
                "leads_today": bi_metrics.leads_generated_today if bi_metrics else 0,
                "trials_today": bi_metrics.trials_started_today if bi_metrics else 0,
                "contracts_today": bi_metrics.contracts_signed_today if bi_metrics else 0,
                "last_updated": bi_metrics.created_at.isoformat() if bi_metrics else None,
            },
            "risk_summary": {
                "active_risks": active_risks,
                "critical_risks": critical_risks,
                "risk_status": "healthy" if critical_risks == 0 else "warning" if critical_risks < 3 else "critical",
            },
            "metrics_status": {
                "on_track": metrics_status.get(MetricStatus.ON_TRACK, 0),
                "at_risk": metrics_status.get(MetricStatus.AT_RISK, 0),
                "behind": metrics_status.get(MetricStatus.BEHIND, 0),
                "achieved": metrics_status.get(MetricStatus.ACHIEVED, 0),
                "exceeded": metrics_status.get(MetricStatus.EXCEEDED, 0),
            }
        }
        
        return JSONResponse(content=dashboard_data)
        
    except Exception as e:
        logger.error(f"Error getting dashboard overview: {e}")
        raise HTTPException(status_code=500, detail="Failed to get dashboard overview")


@router.get("/dashboard/phase2")
async def get_phase2_dashboard(
    days: int = Query(30, description="Number of days of historical data"),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed Phase 2 (90 days) dashboard with trend data."""
    try:
        cutoff_date = date.today() - timedelta(days=days)
        
        query = select(Phase2Metrics).where(
            Phase2Metrics.measurement_date >= cutoff_date
        ).order_by(desc(Phase2Metrics.measurement_date))
        
        result = await db.execute(query)
        metrics_data = result.scalars().all()
        
        if not metrics_data:
            # Return empty dashboard structure
            return {
                "current_metrics": None,
                "trend_data": [],
                "targets": {
                    "law_firms": 25,
                    "mrr": 250000,
                    "satisfaction": 95,
                    "uptime": 99.5,
                    "compliance": 100
                },
                "status": "no_data"
            }
        
        latest_metrics = metrics_data[0]
        
        # Format trend data
        trend_data = []
        for metric in metrics_data:
            trend_data.append({
                "date": metric.measurement_date.isoformat(),
                "law_firms": metric.total_law_firms_acquired,
                "mrr": float(metric.monthly_recurring_revenue),
                "satisfaction": float(metric.customer_satisfaction_score) if metric.customer_satisfaction_score else None,
                "uptime": float(metric.uptime_percentage),
                "compliance": float(metric.compliance_score_percentage),
                "conversion_rate": float(metric.conversion_rate_percentage),
                "churn_rate": float(metric.churn_rate_percentage),
            })
        
        # Calculate growth rates
        if len(metrics_data) > 1:
            previous_metrics = metrics_data[1]
            firm_growth = latest_metrics.total_law_firms_acquired - previous_metrics.total_law_firms_acquired
            mrr_growth = float(latest_metrics.monthly_recurring_revenue - previous_metrics.monthly_recurring_revenue)
        else:
            firm_growth = 0
            mrr_growth = 0
        
        dashboard_data = {
            "current_metrics": {
                "measurement_date": latest_metrics.measurement_date.isoformat(),
                "law_firms_acquired": latest_metrics.total_law_firms_acquired,
                "mrr": float(latest_metrics.monthly_recurring_revenue),
                "average_revenue_per_firm": float(latest_metrics.average_revenue_per_firm),
                "conversion_rate": float(latest_metrics.conversion_rate_percentage),
                "customer_satisfaction": float(latest_metrics.customer_satisfaction_score) if latest_metrics.customer_satisfaction_score else None,
                "nps_score": float(latest_metrics.nps_score) if latest_metrics.nps_score else None,
                "churn_rate": float(latest_metrics.churn_rate_percentage),
                "uptime": float(latest_metrics.uptime_percentage),
                "response_time": latest_metrics.average_response_time_ms,
                "compliance_score": float(latest_metrics.compliance_score_percentage),
                "active_jurisdictions": latest_metrics.active_jurisdictions,
                "firms_by_region": latest_metrics.firms_by_region,
            },
            "growth_metrics": {
                "firm_growth": firm_growth,
                "mrr_growth": mrr_growth,
                "revenue_growth_rate": float(latest_metrics.revenue_growth_rate),
            },
            "targets": {
                "law_firms": 25,
                "mrr": 250000,
                "satisfaction": 95,
                "uptime": 99.5,
                "compliance": 100
            },
            "progress": {
                "firms_percentage": (latest_metrics.total_law_firms_acquired / 25) * 100,
                "mrr_percentage": (float(latest_metrics.monthly_recurring_revenue) / 250000) * 100,
                "satisfaction_percentage": (float(latest_metrics.customer_satisfaction_score) / 95) * 100 if latest_metrics.customer_satisfaction_score else 0,
                "uptime_percentage": (float(latest_metrics.uptime_percentage) / 99.5) * 100,
                "compliance_percentage": (float(latest_metrics.compliance_score_percentage) / 100) * 100,
            },
            "trend_data": trend_data,
            "status": "active"
        }
        
        return dashboard_data
        
    except Exception as e:
        logger.error(f"Error getting Phase 2 dashboard: {e}")
        raise HTTPException(status_code=500, detail="Failed to get Phase 2 dashboard")


@router.get("/dashboard/phase3")
async def get_phase3_dashboard(
    months: int = Query(12, description="Number of months of historical data"),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed Phase 3 (12 months) dashboard with market positioning data."""
    try:
        cutoff_date = date.today() - timedelta(days=months * 30)
        
        query = select(Phase3Metrics).where(
            Phase3Metrics.measurement_date >= cutoff_date
        ).order_by(desc(Phase3Metrics.measurement_date))
        
        result = await db.execute(query)
        metrics_data = result.scalars().all()
        
        if not metrics_data:
            return {
                "current_metrics": None,
                "trend_data": [],
                "targets": {
                    "law_firms": 100,
                    "arr_min": 1500000,
                    "arr_max": 15000000,
                    "market_share": 5,
                    "international_markets": 3
                },
                "status": "no_data"
            }
        
        latest_metrics = metrics_data[0]
        
        # Format trend data
        trend_data = []
        for metric in metrics_data:
            trend_data.append({
                "date": metric.measurement_date.isoformat(),
                "law_firms": metric.total_law_firms_acquired,
                "arr": float(metric.annual_recurring_revenue),
                "market_share": float(metric.market_share_percentage),
                "international_markets": metric.international_markets,
                "enterprise_clients": metric.enterprise_clients,
                "retention_rate": float(metric.retention_rate_percentage),
            })
        
        dashboard_data = {
            "current_metrics": {
                "measurement_date": latest_metrics.measurement_date.isoformat(),
                "law_firms_acquired": latest_metrics.total_law_firms_acquired,
                "arr": float(latest_metrics.annual_recurring_revenue),
                "revenue_run_rate": float(latest_metrics.revenue_run_rate),
                "yoy_growth": float(latest_metrics.year_over_year_growth),
                "market_share": float(latest_metrics.market_share_percentage),
                "industry_ranking": latest_metrics.industry_ranking,
                "competitive_win_rate": float(latest_metrics.competitive_win_rate) if latest_metrics.competitive_win_rate else None,
                "international_markets": latest_metrics.international_markets,
                "international_revenue_percentage": float(latest_metrics.international_revenue_percentage),
                "enterprise_clients": latest_metrics.enterprise_clients,
                "average_contract_value": float(latest_metrics.average_contract_value) if latest_metrics.average_contract_value else None,
                "retention_rate": float(latest_metrics.retention_rate_percentage),
                "technology_score": float(latest_metrics.technology_differentiation_score) if latest_metrics.technology_differentiation_score else None,
                "patent_applications": latest_metrics.patent_applications,
            },
            "targets": {
                "law_firms": 100,
                "arr_min": 1500000,
                "arr_max": 15000000,
                "market_share": 5,
                "international_markets": 3,
                "enterprise_clients": 25,
                "retention_rate": 95
            },
            "progress": {
                "firms_percentage": (latest_metrics.total_law_firms_acquired / 100) * 100,
                "arr_percentage": (float(latest_metrics.annual_recurring_revenue) / 15000000) * 100,  # Using max target
                "market_share_progress": float(latest_metrics.market_share_percentage),
                "international_percentage": (latest_metrics.international_markets / 3) * 100,
            },
            "trend_data": trend_data,
            "status": "active"
        }
        
        return dashboard_data
        
    except Exception as e:
        logger.error(f"Error getting Phase 3 dashboard: {e}")
        raise HTTPException(status_code=500, detail="Failed to get Phase 3 dashboard")


# Success Metrics Management
@router.get("/metrics")
async def get_all_success_metrics(
    category: Optional[MetricCategory] = None,
    phase: Optional[PhaseTarget] = None,
    status: Optional[MetricStatus] = None,
    include_measurements: bool = Query(False, description="Include recent measurements"),
    db: AsyncSession = Depends(get_db)
):
    """Get all success metrics with optional filtering."""
    try:
        query = select(SuccessMetric).where(SuccessMetric.is_active == True)
        
        if category:
            query = query.where(SuccessMetric.category == category)
        if phase:
            query = query.where(SuccessMetric.phase_target == phase)
        if status:
            query = query.where(SuccessMetric.status == status)
        
        if include_measurements:
            query = query.options(selectinload(SuccessMetric.measurements))
        
        query = query.order_by(SuccessMetric.priority, SuccessMetric.target_date)
        
        result = await db.execute(query)
        metrics = result.scalars().all()
        
        metrics_data = []
        for metric in metrics:
            metric_data = {
                "id": str(metric.id),
                "name": metric.name,
                "description": metric.description,
                "category": metric.category,
                "phase_target": metric.phase_target,
                "target_value": float(metric.target_value),
                "current_value": float(metric.current_value),
                "achievement_percentage": float(metric.achievement_percentage),
                "status": metric.status,
                "target_date": metric.target_date.isoformat(),
                "days_remaining": (metric.target_date - date.today()).days,
                "unit": metric.unit,
                "priority": metric.priority,
                "owner": metric.owner,
            }
            
            if include_measurements and metric.measurements:
                recent_measurements = metric.measurements[:10]  # Last 10 measurements
                metric_data["recent_measurements"] = [
                    {
                        "date": m.measurement_date.isoformat(),
                        "value": float(m.value),
                        "target_value": float(m.target_value_at_date) if m.target_value_at_date else None,
                    }
                    for m in recent_measurements
                ]
            
            metrics_data.append(metric_data)
        
        return {
            "metrics": metrics_data,
            "total_count": len(metrics_data),
            "summary": {
                "by_status": {},
                "by_category": {},
                "by_phase": {}
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting success metrics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get success metrics")


@router.post("/metrics/{metric_id}/measurement")
async def record_metric_measurement(
    metric_id: str,
    measurement_data: Dict[str, Any],
    db: AsyncSession = Depends(get_db)
):
    """Record a new measurement for a success metric."""
    try:
        # Verify metric exists
        metric_query = select(SuccessMetric).where(SuccessMetric.id == metric_id)
        metric_result = await db.execute(metric_query)
        metric = metric_result.scalar_one_or_none()
        
        if not metric:
            raise HTTPException(status_code=404, detail="Metric not found")
        
        # Create measurement
        measurement = MetricMeasurement(
            metric_id=metric_id,
            measurement_date=date.today(),
            value=Decimal(str(measurement_data["value"])),
            data_source=measurement_data.get("data_source"),
            collection_method=measurement_data.get("collection_method", "manual"),
            notes=measurement_data.get("notes"),
            metadata=measurement_data.get("metadata"),
            confidence_level=Decimal(str(measurement_data.get("confidence_level", 1.0))),
            is_estimated=measurement_data.get("is_estimated", False)
        )
        
        db.add(measurement)
        
        # Update metric current value and status
        metric.current_value = measurement.value
        metric.achievement_percentage = (measurement.value / metric.target_value) * 100
        
        # Update status based on achievement
        if measurement.value >= metric.target_value:
            metric.status = MetricStatus.ACHIEVED if measurement.value == metric.target_value else MetricStatus.EXCEEDED
        elif metric.minimum_threshold and measurement.value >= metric.minimum_threshold:
            metric.status = MetricStatus.ON_TRACK
        elif (metric.target_date - date.today()).days <= 7:
            metric.status = MetricStatus.AT_RISK
        else:
            metric.status = MetricStatus.BEHIND
        
        metric.updated_at = datetime.now()
        
        await db.commit()
        
        return {
            "message": "Measurement recorded successfully",
            "measurement_id": str(measurement.id),
            "updated_status": metric.status,
            "achievement_percentage": float(metric.achievement_percentage)
        }
        
    except Exception as e:
        logger.error(f"Error recording measurement: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="Failed to record measurement")


# Risk Management Endpoints
@router.get("/risks")
async def get_risk_indicators(
    risk_level: Optional[RiskLevel] = None,
    status: str = Query("active", description="Risk status filter"),
    include_measurements: bool = Query(False, description="Include recent measurements"),
    db: AsyncSession = Depends(get_db)
):
    """Get all risk indicators with optional filtering."""
    try:
        query = select(RiskIndicator)
        
        if risk_level:
            query = query.where(RiskIndicator.risk_level == risk_level)
        if status:
            query = query.where(RiskIndicator.status == status)
        
        if include_measurements:
            query = query.options(selectinload(RiskIndicator.measurements))
        
        query = query.order_by(
            RiskIndicator.risk_level.desc(),
            RiskIndicator.potential_impact_score.desc()
        )
        
        result = await db.execute(query)
        risks = result.scalars().all()
        
        risks_data = []
        for risk in risks:
            risk_data = {
                "id": str(risk.id),
                "risk_name": risk.risk_name,
                "category": risk.risk_category,
                "level": risk.risk_level,
                "probability": float(risk.probability_percentage) if risk.probability_percentage else None,
                "impact_score": float(risk.potential_impact_score) if risk.potential_impact_score else None,
                "financial_impact": float(risk.financial_impact_estimate) if risk.financial_impact_estimate else None,
                "current_value": float(risk.current_value) if risk.current_value else None,
                "threshold_warning": float(risk.threshold_warning) if risk.threshold_warning else None,
                "threshold_critical": float(risk.threshold_critical) if risk.threshold_critical else None,
                "detection_date": risk.detection_date.isoformat(),
                "estimated_impact_date": risk.estimated_impact_date.isoformat() if risk.estimated_impact_date else None,
                "mitigation_plan": risk.mitigation_plan,
                "responsible_team": risk.responsible_team,
                "status": risk.status,
            }
            
            if include_measurements and risk.measurements:
                recent_measurements = risk.measurements[:10]
                risk_data["recent_measurements"] = [
                    {
                        "date": m.measurement_date.isoformat(),
                        "risk_score": float(m.risk_score) if m.risk_score else None,
                        "probability": float(m.probability) if m.probability else None,
                        "trend_direction": m.trend_direction,
                    }
                    for m in recent_measurements
                ]
            
            risks_data.append(risk_data)
        
        return {
            "risks": risks_data,
            "total_count": len(risks_data),
            "summary": {
                "critical": len([r for r in risks if r.risk_level == RiskLevel.CRITICAL]),
                "high": len([r for r in risks if r.risk_level == RiskLevel.HIGH]),
                "medium": len([r for r in risks if r.risk_level == RiskLevel.MEDIUM]),
                "low": len([r for r in risks if r.risk_level == RiskLevel.LOW]),
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting risk indicators: {e}")
        raise HTTPException(status_code=500, detail="Failed to get risk indicators")


@router.get("/risks/early-warning")
async def get_early_warning_signals(db: AsyncSession = Depends(get_db)):
    """Get early warning signals for potential risks and issues."""
    try:
        # Get risks approaching critical thresholds
        approaching_critical_query = select(RiskIndicator).where(
            and_(
                RiskIndicator.status == "active",
                RiskIndicator.current_value.isnot(None),
                RiskIndicator.threshold_critical.isnot(None),
                RiskIndicator.current_value >= RiskIndicator.threshold_warning,
                RiskIndicator.current_value < RiskIndicator.threshold_critical
            )
        )
        
        critical_result = await db.execute(approaching_critical_query)
        approaching_critical = critical_result.scalars().all()
        
        # Get metrics at risk of missing targets
        at_risk_metrics_query = select(SuccessMetric).where(
            and_(
                SuccessMetric.is_active == True,
                SuccessMetric.status.in_([MetricStatus.AT_RISK, MetricStatus.BEHIND]),
                SuccessMetric.target_date >= date.today()
            )
        ).order_by(SuccessMetric.target_date)
        
        at_risk_result = await db.execute(at_risk_metrics_query)
        at_risk_metrics = at_risk_result.scalars().all()
        
        # Get recent negative trends (simplified - would use more sophisticated trend analysis)
        recent_date = date.today() - timedelta(days=7)
        negative_trends_query = select(SuccessMetric).where(
            and_(
                SuccessMetric.is_active == True,
                SuccessMetric.updated_at >= recent_date,
                SuccessMetric.achievement_percentage < 80  # Less than 80% of target
            )
        )
        
        trends_result = await db.execute(negative_trends_query)
        negative_trends = trends_result.scalars().all()
        
        early_warnings = {
            "approaching_critical_risks": [
                {
                    "id": str(risk.id),
                    "name": risk.risk_name,
                    "category": risk.risk_category,
                    "current_value": float(risk.current_value),
                    "threshold_critical": float(risk.threshold_critical),
                    "days_until_impact": (risk.estimated_impact_date - date.today()).days if risk.estimated_impact_date else None,
                    "mitigation_plan": risk.mitigation_plan,
                }
                for risk in approaching_critical
            ],
            "at_risk_metrics": [
                {
                    "id": str(metric.id),
                    "name": metric.name,
                    "category": metric.category,
                    "current_percentage": float(metric.achievement_percentage),
                    "days_remaining": (metric.target_date - date.today()).days,
                    "status": metric.status,
                    "owner": metric.owner,
                }
                for metric in at_risk_metrics
            ],
            "negative_trends": [
                {
                    "id": str(metric.id),
                    "name": metric.name,
                    "category": metric.category,
                    "achievement_percentage": float(metric.achievement_percentage),
                    "trend": "declining",
                }
                for metric in negative_trends
            ],
            "alert_level": "critical" if len(approaching_critical) > 2 else "warning" if len(at_risk_metrics) > 3 else "normal",
            "total_warnings": len(approaching_critical) + len(at_risk_metrics) + len(negative_trends),
        }
        
        return early_warnings
        
    except Exception as e:
        logger.error(f"Error getting early warning signals: {e}")
        raise HTTPException(status_code=500, detail="Failed to get early warning signals")


# Strategic Forecasting Endpoints
@router.get("/forecasts")
async def get_strategic_forecasts(
    forecast_type: Optional[str] = None,
    horizon_months: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """Get strategic forecasts and predictions."""
    try:
        query = select(StrategicForecast)
        
        if forecast_type:
            query = query.where(StrategicForecast.forecast_type == forecast_type)
        if horizon_months:
            query = query.where(StrategicForecast.forecast_horizon_months == horizon_months)
        
        query = query.order_by(desc(StrategicForecast.forecast_date))
        
        result = await db.execute(query)
        forecasts = result.scalars().all()
        
        forecasts_data = []
        for forecast in forecasts:
            forecasts_data.append({
                "id": str(forecast.id),
                "name": forecast.forecast_name,
                "type": forecast.forecast_type,
                "horizon_months": forecast.forecast_horizon_months,
                "forecast_period": {
                    "start": forecast.forecast_start_date.isoformat(),
                    "end": forecast.forecast_end_date.isoformat(),
                },
                "predictions": {
                    "conservative": float(forecast.conservative_estimate) if forecast.conservative_estimate else None,
                    "most_likely": float(forecast.most_likely_estimate),
                    "optimistic": float(forecast.optimistic_estimate) if forecast.optimistic_estimate else None,
                },
                "confidence_interval": float(forecast.confidence_interval) if forecast.confidence_interval else None,
                "accuracy_score": float(forecast.accuracy_score) if forecast.accuracy_score else None,
                "key_assumptions": forecast.key_assumptions,
                "required_investment": float(forecast.required_investment) if forecast.required_investment else None,
                "is_approved": forecast.is_approved,
                "last_review_date": forecast.last_review_date.isoformat() if forecast.last_review_date else None,
            })
        
        return {
            "forecasts": forecasts_data,
            "total_count": len(forecasts_data),
        }
        
    except Exception as e:
        logger.error(f"Error getting strategic forecasts: {e}")
        raise HTTPException(status_code=500, detail="Failed to get strategic forecasts")


# Competitive Intelligence Endpoints
@router.get("/competitive-intelligence")
async def get_competitive_intelligence(
    competitor_tier: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """Get competitive intelligence and market positioning data."""
    try:
        query = select(CompetitiveIntelligence)
        
        if competitor_tier:
            query = query.where(CompetitiveIntelligence.competitor_tier == competitor_tier)
        
        query = query.order_by(desc(CompetitiveIntelligence.market_share_percentage))
        
        result = await db.execute(query)
        competitors = result.scalars().all()
        
        competitors_data = []
        for competitor in competitors:
            competitors_data.append({
                "id": str(competitor.id),
                "name": competitor.competitor_name,
                "tier": competitor.competitor_tier,
                "market_focus": competitor.market_focus,
                "estimated_revenue": float(competitor.estimated_revenue) if competitor.estimated_revenue else None,
                "estimated_customers": competitor.estimated_customer_count,
                "market_share": float(competitor.market_share_percentage) if competitor.market_share_percentage else None,
                "geographic_presence": competitor.geographic_presence,
                "competitive_metrics": {
                    "win_rate_against": float(competitor.win_rate_against) if competitor.win_rate_against else None,
                    "deal_size_ratio": float(competitor.average_deal_size_ratio) if competitor.average_deal_size_ratio else None,
                    "sales_cycle_ratio": float(competitor.sales_cycle_ratio) if competitor.sales_cycle_ratio else None,
                },
                "product_scores": {
                    "feature_parity": float(competitor.feature_parity_score) if competitor.feature_parity_score else None,
                    "technology_advantage": float(competitor.technology_advantage_score) if competitor.technology_advantage_score else None,
                    "user_experience": float(competitor.user_experience_score) if competitor.user_experience_score else None,
                },
                "threat_level": competitor.threat_level,
                "recent_funding": float(competitor.recent_funding_amount) if competitor.recent_funding_amount else None,
                "last_update": competitor.last_intelligence_update.isoformat() if competitor.last_intelligence_update else None,
                "intelligence_confidence": float(competitor.intelligence_confidence) if competitor.intelligence_confidence else None,
            })
        
        return {
            "competitors": competitors_data,
            "total_count": len(competitors_data),
            "market_summary": {
                "total_estimated_market_size": sum(float(c.estimated_revenue) for c in competitors if c.estimated_revenue),
                "our_competitive_position": "Calculate based on our metrics vs competitors",
                "biggest_threats": [c.competitor_name for c in competitors if c.threat_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]][:3],
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting competitive intelligence: {e}")
        raise HTTPException(status_code=500, detail="Failed to get competitive intelligence")


# Success Celebrations and Milestones
@router.get("/celebrations")
async def get_success_celebrations(
    category: Optional[MetricCategory] = None,
    recent_days: int = Query(30, description="Show celebrations from last N days"),
    db: AsyncSession = Depends(get_db)
):
    """Get recent success celebrations and achievements."""
    try:
        cutoff_date = date.today() - timedelta(days=recent_days)
        
        query = select(SuccessCelebration).where(
            SuccessCelebration.achieved_date >= cutoff_date
        )
        
        if category:
            query = query.where(SuccessCelebration.category == category)
        
        query = query.order_by(desc(SuccessCelebration.achieved_date))
        
        result = await db.execute(query)
        celebrations = result.scalars().all()
        
        celebrations_data = []
        for celebration in celebrations:
            celebrations_data.append({
                "id": str(celebration.id),
                "milestone_name": celebration.milestone_name,
                "description": celebration.achievement_description,
                "category": celebration.category,
                "achievement": {
                    "target": float(celebration.target_value),
                    "achieved": float(celebration.achieved_value),
                    "exceeded_by": float(celebration.exceeded_by_percentage) if celebration.exceeded_by_percentage else 0,
                },
                "timeline": {
                    "target_date": celebration.target_date.isoformat(),
                    "achieved_date": celebration.achieved_date.isoformat(),
                    "days_ahead_behind": celebration.days_ahead_behind,
                },
                "team_members": celebration.team_members,
                "celebration_activities": celebration.celebration_activities,
                "success_factors": celebration.success_factors,
                "lessons_learned": celebration.lessons_learned,
            })
        
        return {
            "celebrations": celebrations_data,
            "total_count": len(celebrations_data),
            "summary": {
                "achievements_this_month": len([c for c in celebrations if (date.today() - c.achieved_date).days <= 30]),
                "ahead_of_schedule": len([c for c in celebrations if c.days_ahead_behind > 0]),
                "exceeded_targets": len([c for c in celebrations if c.exceeded_by_percentage and c.exceeded_by_percentage > 0]),
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting success celebrations: {e}")
        raise HTTPException(status_code=500, detail="Failed to get success celebrations")


# Analytics and Reporting Endpoints
@router.get("/analytics/cohort-analysis")
async def get_cohort_analysis(
    cohort_type: str = Query("monthly", description="Cohort type: monthly, weekly"),
    months_back: int = Query(12, description="Number of months to analyze"),
    db: AsyncSession = Depends(get_db)
):
    """Get cohort analysis for customer retention and growth."""
    try:
        # This would involve complex queries joining law firm acquisition dates
        # with retention/churn data over time. For now, return a structure.
        
        cohort_data = {
            "cohort_type": cohort_type,
            "analysis_period": f"{months_back} months",
            "cohorts": [
                # Each cohort would show retention rates over time
                {
                    "cohort_month": "2024-01",
                    "initial_customers": 5,
                    "retention_by_month": {
                        "month_1": 100,
                        "month_3": 95,
                        "month_6": 90,
                        "month_12": 85
                    }
                }
                # More cohorts...
            ],
            "summary": {
                "average_retention_month_1": 98.5,
                "average_retention_month_3": 94.2,
                "average_retention_month_6": 89.8,
                "average_retention_month_12": 84.5,
            },
            "insights": [
                "Customer retention is improving over time",
                "Month 3 is critical retention period",
                "Enterprise customers have higher retention"
            ]
        }
        
        return cohort_data
        
    except Exception as e:
        logger.error(f"Error getting cohort analysis: {e}")
        raise HTTPException(status_code=500, detail="Failed to get cohort analysis")


@router.get("/analytics/predictive")
async def get_predictive_analytics(
    metric_type: str = Query("revenue", description="Type of prediction: revenue, growth, churn"),
    prediction_months: int = Query(6, description="Months to predict ahead"),
    db: AsyncSession = Depends(get_db)
):
    """Get predictive analytics for key business metrics."""
    try:
        # This would use ML models for predictions based on historical data
        # For now, return a structure with sample predictions
        
        predictive_data = {
            "metric_type": metric_type,
            "prediction_horizon": f"{prediction_months} months",
            "model_info": {
                "model_type": "Time Series Forecasting",
                "accuracy_score": 0.85,
                "last_trained": "2024-01-15T10:00:00Z"
            },
            "predictions": [
                {
                    "month": "2024-02",
                    "predicted_value": 275000,
                    "confidence_interval": {"lower": 260000, "upper": 290000},
                    "probability": 0.85
                },
                {
                    "month": "2024-03",
                    "predicted_value": 310000,
                    "confidence_interval": {"lower": 285000, "upper": 335000},
                    "probability": 0.82
                }
                # More predictions...
            ],
            "trend_analysis": {
                "overall_trend": "upward",
                "growth_rate": 12.5,
                "seasonality": "Q1 typically slower, Q4 strongest",
                "risk_factors": ["Economic uncertainty", "Competitive pressure"]
            },
            "recommendations": [
                "Accelerate customer acquisition in Q2",
                "Focus on expansion revenue from existing customers",
                "Monitor competitive landscape closely"
            ]
        }
        
        return predictive_data
        
    except Exception as e:
        logger.error(f"Error getting predictive analytics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get predictive analytics")


# Health check and system status
@router.get("/health")
async def success_metrics_health(db: AsyncSession = Depends(get_db)):
    """Health check for success metrics system."""
    try:
        # Check database connectivity and recent data
        recent_date = date.today() - timedelta(days=7)
        
        # Count recent measurements
        measurements_query = select(func.count(MetricMeasurement.id)).where(
            MetricMeasurement.measurement_date >= recent_date
        )
        measurements_result = await db.execute(measurements_query)
        recent_measurements = measurements_result.scalar() or 0
        
        # Count active metrics
        active_metrics_query = select(func.count(SuccessMetric.id)).where(
            SuccessMetric.is_active == True
        )
        active_metrics_result = await db.execute(active_metrics_query)
        active_metrics = active_metrics_result.scalar() or 0
        
        # Count active risks
        active_risks_query = select(func.count(RiskIndicator.id)).where(
            RiskIndicator.status == "active"
        )
        active_risks_result = await db.execute(active_risks_query)
        active_risks = active_risks_result.scalar() or 0
        
        health_status = {
            "status": "healthy",
            "database_connection": "ok",
            "active_metrics": active_metrics,
            "recent_measurements": recent_measurements,
            "active_risks": active_risks,
            "data_freshness": {
                "last_measurement_days_ago": 0,  # Would calculate actual value
                "status": "fresh" if recent_measurements > 0 else "stale"
            },
            "system_info": {
                "version": "1.0.0",
                "features_enabled": [
                    "phase_2_tracking",
                    "phase_3_tracking",
                    "risk_management",
                    "predictive_analytics",
                    "competitive_intelligence"
                ]
            }
        }
        
        return health_status
        
    except Exception as e:
        logger.error(f"Error checking success metrics health: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "database_connection": "failed"
        }