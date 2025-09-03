"""Performance Analyst Agent - Advanced Marketing Performance Analysis and Intelligence

INCREDIBLY POWERFUL Marketing Performance Intelligence Agent:
- Advanced campaign performance analysis with comprehensive KPI tracking
- Real-time trend identification and pattern recognition across all channels
- Industry benchmarking and competitive performance analysis
- Predictive performance modeling and forecast generation
- AI-powered performance optimization recommendations
- Multi-dimensional performance reporting and insights

This agent is the ultimate performance intelligence specialist with deep expertise in:
- Campaign ROI and ROAS optimization
- Cross-channel performance evaluation
- Predictive performance analytics
- Industry benchmark analysis
- Performance trend forecasting
"""

import asyncio
import json
import statistics
import numpy as np
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional, Union, Tuple
from enum import Enum
from decimal import Decimal, ROUND_HALF_UP

from langchain_core.tools import tool
from langchain_core.messages import AIMessage, HumanMessage
from loguru import logger
from sqlalchemy import func, and_, or_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.langgraph_base import BaseAgent, MarketingAgent, AgentState
from core.config import settings
from core.ai_service import AIService
from core.database import get_db
from models.campaign import Campaign, Platform, CampaignStatus
from models.user import User
from models.workspace import Workspace


class PerformanceMetric(Enum):
    """Key performance metrics for analysis"""
    ROI = "roi"
    ROAS = "roas"
    CPA = "cpa"
    CPC = "cpc"
    CTR = "ctr"
    CONVERSION_RATE = "conversion_rate"
    LTV = "ltv"
    CUSTOMER_ACQUISITION_COST = "customer_acquisition_cost"
    REVENUE_PER_VISITOR = "revenue_per_visitor"
    PROFIT_MARGIN = "profit_margin"
    ENGAGEMENT_RATE = "engagement_rate"
    BRAND_AWARENESS_LIFT = "brand_awareness_lift"


class TrendDirection(Enum):
    """Performance trend directions"""
    STRONG_UPWARD = "strong_upward"
    UPWARD = "upward"
    STABLE = "stable"
    DOWNWARD = "downward"
    STRONG_DOWNWARD = "strong_downward"
    VOLATILE = "volatile"


class BenchmarkType(Enum):
    """Types of performance benchmarks"""
    INDUSTRY = "industry"
    HISTORICAL = "historical"
    COMPETITIVE = "competitive"
    INTERNAL = "internal"
    BEST_IN_CLASS = "best_in_class"


class ForecastModel(Enum):
    """Performance forecasting models"""
    LINEAR_REGRESSION = "linear_regression"
    EXPONENTIAL_SMOOTHING = "exponential_smoothing"
    ARIMA = "arima"
    MACHINE_LEARNING = "machine_learning"
    ENSEMBLE = "ensemble"


class PerformanceAnalystAgent(MarketingAgent):
    """Advanced performance analyst agent with comprehensive analytics capabilities"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.ai_service = AIService()
        
        # Initialize with performance analysis tools
        tools = [
            self.analyze_campaign_performance,
            self.identify_performance_trends,
            self.benchmark_against_industry,
            self.forecast_performance,
            self.generate_performance_report,
            self.analyze_channel_effectiveness,
            self.optimize_performance_metrics,
            self.detect_performance_anomalies,
            self.calculate_predictive_kpis,
            self.generate_executive_insights
        ]
        
        super().__init__(
            name="PerformanceAnalyst",
            tools=tools,
            temperature=0.1  # Very low temperature for consistent analytical output
        )
        logger.info("PerformanceAnalystAgent initialized with advanced performance analysis tools")

    @tool
    async def analyze_campaign_performance(
        self,
        workspace_id: str,
        campaign_ids: Optional[List[str]] = None,
        metrics: Optional[List[str]] = None,
        date_range: str = "30d",
        segment_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Analyze comprehensive campaign performance metrics and KPIs.
        
        Args:
            workspace_id: Target workspace ID
            campaign_ids: Specific campaign IDs to analyze (optional)
            metrics: Specific metrics to focus on (optional)
            date_range: Analysis period (7d, 30d, 90d, 1y)
            segment_by: Dimension to segment analysis (platform, campaign_type, audience)
            
        Returns:
            Comprehensive campaign performance analysis with insights
        """
        try:
            logger.info(f"Analyzing campaign performance for workspace {workspace_id}")
            
            # Set default metrics if not provided
            if metrics is None:
                metrics = [
                    PerformanceMetric.ROI.value,
                    PerformanceMetric.ROAS.value,
                    PerformanceMetric.CPA.value,
                    PerformanceMetric.CTR.value,
                    PerformanceMetric.CONVERSION_RATE.value
                ]
            
            # Validate metrics
            valid_metrics = [m.value for m in PerformanceMetric]
            invalid_metrics = [m for m in metrics if m not in valid_metrics]
            if invalid_metrics:
                return {
                    "success": False,
                    "message": f"Invalid metrics: {invalid_metrics}. Valid options: {valid_metrics}"
                }
            
            days = self._parse_date_range(date_range)
            start_date = datetime.now(UTC) - timedelta(days=days)
            
            # Build query with filters
            query = (
                self.session.query(Campaign)
                .filter(
                    Campaign.workspace_id == workspace_id,
                    Campaign.created_at >= start_date
                )
            )
            
            if campaign_ids:
                query = query.filter(Campaign.id.in_(campaign_ids))
            
            campaigns = await query.all()
            
            if not campaigns:
                return {
                    "success": False,
                    "message": "No campaigns found matching the specified criteria",
                    "data": {}
                }
            
            performance_analysis = {
                "summary_metrics": {},
                "campaign_details": [],
                "performance_scores": {},
                "segmented_analysis": {},
                "insights": [],
                "optimization_opportunities": []
            }
            
            # Calculate summary metrics
            summary_metrics = await self._calculate_summary_metrics(campaigns, metrics)
            performance_analysis["summary_metrics"] = summary_metrics
            
            # Analyze individual campaigns
            campaign_details = []
            for campaign in campaigns:
                campaign_perf = await self._analyze_individual_campaign(campaign, metrics)
                campaign_details.append(campaign_perf)
            
            performance_analysis["campaign_details"] = campaign_details
            
            # Calculate performance scores
            performance_scores = await self._calculate_performance_scores(campaigns, metrics)
            performance_analysis["performance_scores"] = performance_scores
            
            # Segmented analysis if requested
            if segment_by:
                segmented_analysis = await self._perform_segmented_analysis(
                    campaigns, segment_by, metrics
                )
                performance_analysis["segmented_analysis"] = segmented_analysis
            
            # Generate AI-powered insights
            insights = await self._generate_performance_insights(
                performance_analysis, metrics, date_range
            )
            performance_analysis["insights"] = insights
            
            # Identify optimization opportunities
            opportunities = await self._identify_optimization_opportunities(
                campaigns, performance_analysis
            )
            performance_analysis["optimization_opportunities"] = opportunities
            
            return {
                "success": True,
                "data": {
                    "workspace_id": workspace_id,
                    "analysis_period": f"{days} days",
                    "campaigns_analyzed": len(campaigns),
                    "metrics_evaluated": metrics,
                    "segment_by": segment_by,
                    "performance_analysis": performance_analysis,
                    "analysis_timestamp": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error analyzing campaign performance: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to analyze campaign performance"
            }

    @tool
    async def identify_performance_trends(
        self,
        workspace_id: str,
        trend_period: str = "90d",
        metrics: Optional[List[str]] = None,
        granularity: str = "daily",
        include_seasonality: bool = True
    ) -> Dict[str, Any]:
        """
        Detect performance trends and patterns in marketing data.
        
        Args:
            workspace_id: Target workspace ID
            trend_period: Period for trend analysis (30d, 90d, 180d, 1y)
            metrics: Metrics to analyze for trends (optional)
            granularity: Data granularity (daily, weekly, monthly)
            include_seasonality: Include seasonal pattern analysis
            
        Returns:
            Comprehensive trend analysis with pattern detection
        """
        try:
            logger.info(f"Identifying performance trends for workspace {workspace_id}")
            
            if metrics is None:
                metrics = ["spend", "revenue", "conversions", "roi", "roas", "ctr"]
            
            days = self._parse_date_range(trend_period)
            start_date = datetime.now(UTC) - timedelta(days=days)
            
            # Get historical campaign data
            campaigns = await (
                self.session.query(Campaign)
                .filter(
                    Campaign.workspace_id == workspace_id,
                    Campaign.created_at >= start_date
                )
                .order_by(Campaign.created_at)
                .all()
            )
            
            if not campaigns:
                return {
                    "success": False,
                    "message": "Insufficient historical data for trend analysis"
                }
            
            trend_analysis = {
                "trend_summary": {},
                "metric_trends": {},
                "pattern_detection": {},
                "seasonality_analysis": {},
                "trend_forecasts": {},
                "trend_insights": []
            }
            
            # Aggregate data by time period
            time_series_data = await self._aggregate_time_series(
                campaigns, metrics, granularity, days
            )
            
            # Analyze trends for each metric
            for metric in metrics:
                metric_data = time_series_data.get(metric, [])
                if len(metric_data) >= 7:  # Minimum data points for trend analysis
                    trend_info = await self._analyze_metric_trend(metric, metric_data)
                    trend_analysis["metric_trends"][metric] = trend_info
                else:
                    trend_analysis["metric_trends"][metric] = {
                        "direction": TrendDirection.STABLE.value,
                        "strength": 0,
                        "message": "Insufficient data for trend analysis"
                    }
            
            # Detect patterns across metrics
            patterns = await self._detect_performance_patterns(time_series_data, metrics)
            trend_analysis["pattern_detection"] = patterns
            
            # Seasonality analysis if requested
            if include_seasonality and days >= 90:
                seasonality = await self._analyze_seasonality(time_series_data, metrics)
                trend_analysis["seasonality_analysis"] = seasonality
            
            # Generate trend forecasts
            forecasts = await self._generate_trend_forecasts(
                trend_analysis["metric_trends"], time_series_data
            )
            trend_analysis["trend_forecasts"] = forecasts
            
            # Create trend summary
            trend_summary = await self._create_trend_summary(trend_analysis)
            trend_analysis["trend_summary"] = trend_summary
            
            # Generate AI insights
            insights = await self._generate_trend_insights(trend_analysis, metrics)
            trend_analysis["trend_insights"] = insights
            
            return {
                "success": True,
                "data": {
                    "workspace_id": workspace_id,
                    "trend_period": f"{days} days",
                    "granularity": granularity,
                    "metrics_analyzed": metrics,
                    "data_points": len(campaigns),
                    "include_seasonality": include_seasonality,
                    "trend_analysis": trend_analysis,
                    "analysis_timestamp": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error identifying performance trends: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to identify performance trends"
            }

    @tool
    async def benchmark_against_industry(
        self,
        workspace_id: str,
        industry_vertical: str,
        metrics: Optional[List[str]] = None,
        benchmark_type: str = "industry",
        confidence_level: float = 0.95
    ) -> Dict[str, Any]:
        """
        Compare performance against industry standards and benchmarks.
        
        Args:
            workspace_id: Target workspace ID
            industry_vertical: Industry category for benchmarking
            metrics: Metrics to benchmark (optional)
            benchmark_type: Type of benchmark comparison
            confidence_level: Statistical confidence level for analysis
            
        Returns:
            Comprehensive benchmarking analysis with competitive positioning
        """
        try:
            logger.info(f"Benchmarking against industry standards for workspace {workspace_id}")
            
            if metrics is None:
                metrics = ["roi", "roas", "cpa", "ctr", "conversion_rate"]
            
            # Validate benchmark type
            valid_benchmarks = [bt.value for bt in BenchmarkType]
            if benchmark_type not in valid_benchmarks:
                return {
                    "success": False,
                    "message": f"Invalid benchmark type. Valid options: {valid_benchmarks}"
                }
            
            # Get current performance
            current_performance = await self._get_current_performance(workspace_id, metrics)
            
            if not current_performance:
                return {
                    "success": False,
                    "message": "No performance data available for benchmarking"
                }
            
            # Get benchmark data
            benchmark_data = await self._get_industry_benchmarks(
                industry_vertical, metrics, benchmark_type
            )
            
            benchmarking_analysis = {
                "performance_comparison": {},
                "competitive_position": {},
                "percentile_rankings": {},
                "gap_analysis": {},
                "improvement_roadmap": [],
                "benchmark_insights": []
            }
            
            # Compare each metric against benchmarks
            for metric in metrics:
                current_value = current_performance.get(metric, 0)
                benchmark_stats = benchmark_data.get(metric, {})
                
                if benchmark_stats:
                    comparison = await self._compare_against_benchmark(
                        current_value, benchmark_stats, metric, confidence_level
                    )
                    benchmarking_analysis["performance_comparison"][metric] = comparison
                    
                    # Calculate percentile ranking
                    percentile = self._calculate_percentile_ranking(
                        current_value, benchmark_stats
                    )
                    benchmarking_analysis["percentile_rankings"][metric] = percentile
                    
                    # Gap analysis
                    gap = await self._analyze_performance_gap(
                        current_value, benchmark_stats, metric
                    )
                    benchmarking_analysis["gap_analysis"][metric] = gap
            
            # Determine competitive position
            competitive_position = await self._assess_competitive_position(
                benchmarking_analysis["percentile_rankings"]
            )
            benchmarking_analysis["competitive_position"] = competitive_position
            
            # Generate improvement roadmap
            roadmap = await self._create_improvement_roadmap(
                benchmarking_analysis["gap_analysis"], current_performance
            )
            benchmarking_analysis["improvement_roadmap"] = roadmap
            
            # Generate AI-powered insights
            insights = await self._generate_benchmark_insights(
                benchmarking_analysis, industry_vertical, benchmark_type
            )
            benchmarking_analysis["benchmark_insights"] = insights
            
            return {
                "success": True,
                "data": {
                    "workspace_id": workspace_id,
                    "industry_vertical": industry_vertical,
                    "benchmark_type": benchmark_type,
                    "metrics_benchmarked": metrics,
                    "confidence_level": confidence_level,
                    "benchmarking_analysis": benchmarking_analysis,
                    "analysis_timestamp": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error benchmarking against industry: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to benchmark against industry standards"
            }

    @tool
    async def forecast_performance(
        self,
        workspace_id: str,
        forecast_horizon: str = "90d",
        metrics: Optional[List[str]] = None,
        model_type: str = "ensemble",
        scenario_analysis: bool = True
    ) -> Dict[str, Any]:
        """
        Predict future performance using advanced forecasting models.
        
        Args:
            workspace_id: Target workspace ID
            forecast_horizon: Period to forecast (30d, 90d, 180d, 1y)
            metrics: Metrics to forecast (optional)
            model_type: Forecasting model to use
            scenario_analysis: Include best/worst case scenarios
            
        Returns:
            Performance forecasts with confidence intervals and scenarios
        """
        try:
            logger.info(f"Forecasting performance for workspace {workspace_id}")
            
            if metrics is None:
                metrics = ["spend", "revenue", "conversions", "roi"]
            
            # Validate model type
            valid_models = [m.value for m in ForecastModel]
            if model_type not in valid_models:
                return {
                    "success": False,
                    "message": f"Invalid model type. Valid options: {valid_models}"
                }
            
            forecast_days = self._parse_date_range(forecast_horizon)
            
            # Get historical data for modeling (use 3x forecast period for training)
            historical_data = await self._get_historical_performance_data(
                workspace_id, forecast_days * 3
            )
            
            if not historical_data or len(historical_data) < 14:
                return {
                    "success": False,
                    "message": "Insufficient historical data for reliable forecasting"
                }
            
            forecasting_results = {
                "forecast_metrics": {},
                "confidence_intervals": {},
                "scenarios": {},
                "model_performance": {},
                "forecast_insights": [],
                "assumptions": []
            }
            
            # Generate forecasts for each metric
            for metric in metrics:
                forecast_result = await self._generate_metric_forecast(
                    historical_data, metric, forecast_days, model_type
                )
                forecasting_results["forecast_metrics"][metric] = forecast_result
                
                # Calculate confidence intervals
                confidence_intervals = self._calculate_confidence_intervals(
                    forecast_result, 0.95
                )
                forecasting_results["confidence_intervals"][metric] = confidence_intervals
            
            # Generate scenarios if requested
            if scenario_analysis:
                scenarios = await self._generate_forecast_scenarios(
                    forecasting_results["forecast_metrics"], historical_data
                )
                forecasting_results["scenarios"] = scenarios
            
            # Evaluate model performance
            model_performance = await self._evaluate_forecast_models(
                historical_data, metrics, model_type
            )
            forecasting_results["model_performance"] = model_performance
            
            # Document key assumptions
            assumptions = await self._document_forecast_assumptions(
                historical_data, model_type, forecast_horizon
            )
            forecasting_results["assumptions"] = assumptions
            
            # Generate forecast insights
            insights = await self._generate_forecast_insights(
                forecasting_results, historical_data, forecast_horizon
            )
            forecasting_results["forecast_insights"] = insights
            
            return {
                "success": True,
                "data": {
                    "workspace_id": workspace_id,
                    "forecast_horizon": f"{forecast_days} days",
                    "model_type": model_type,
                    "metrics_forecasted": metrics,
                    "historical_data_points": len(historical_data),
                    "scenario_analysis": scenario_analysis,
                    "forecasting_results": forecasting_results,
                    "generation_timestamp": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error forecasting performance: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to forecast performance"
            }

    @tool
    async def generate_performance_report(
        self,
        workspace_id: str,
        report_type: str = "comprehensive",
        date_range: str = "30d",
        include_recommendations: bool = True,
        audience: str = "executive"
    ) -> Dict[str, Any]:
        """
        Create comprehensive performance reports with insights and recommendations.
        
        Args:
            workspace_id: Target workspace ID
            report_type: Type of report (summary, comprehensive, executive)
            date_range: Reporting period
            include_recommendations: Include actionable recommendations
            audience: Target audience for the report
            
        Returns:
            Comprehensive performance report with visualizations and insights
        """
        try:
            logger.info(f"Generating performance report for workspace {workspace_id}")
            
            valid_report_types = ["summary", "comprehensive", "executive", "detailed"]
            if report_type not in valid_report_types:
                return {
                    "success": False,
                    "message": f"Invalid report type. Valid options: {valid_report_types}"
                }
            
            days = self._parse_date_range(date_range)
            
            # Gather comprehensive performance data
            performance_data = await self._gather_comprehensive_performance_data(
                workspace_id, days
            )
            
            if not performance_data:
                return {
                    "success": False,
                    "message": "No performance data available for the specified period"
                }
            
            performance_report = {
                "executive_summary": {},
                "key_metrics": {},
                "performance_trends": {},
                "channel_analysis": {},
                "campaign_insights": {},
                "optimization_recommendations": [],
                "action_items": [],
                "appendix": {}
            }
            
            # Generate executive summary
            executive_summary = await self._generate_executive_summary(
                performance_data, audience, date_range
            )
            performance_report["executive_summary"] = executive_summary
            
            # Key metrics overview
            key_metrics = await self._compile_key_metrics(performance_data, report_type)
            performance_report["key_metrics"] = key_metrics
            
            # Performance trends analysis
            trends = await self.identify_performance_trends(
                workspace_id, date_range, granularity="weekly"
            )
            if trends["success"]:
                performance_report["performance_trends"] = trends["data"]
            
            # Channel analysis
            channel_analysis = await self._analyze_channel_performance(
                performance_data, report_type
            )
            performance_report["channel_analysis"] = channel_analysis
            
            # Campaign insights
            campaign_insights = await self._generate_campaign_insights(
                performance_data, audience
            )
            performance_report["campaign_insights"] = campaign_insights
            
            # Optimization recommendations
            if include_recommendations:
                recommendations = await self._generate_optimization_recommendations(
                    performance_data, audience, report_type
                )
                performance_report["optimization_recommendations"] = recommendations
                
                # Create action items
                action_items = await self._create_actionable_items(
                    recommendations, audience
                )
                performance_report["action_items"] = action_items
            
            # Technical appendix for detailed reports
            if report_type in ["comprehensive", "detailed"]:
                appendix = await self._create_technical_appendix(
                    performance_data, days
                )
                performance_report["appendix"] = appendix
            
            # Generate AI narrative
            ai_narrative = await self._generate_report_narrative(
                performance_report, report_type, audience
            )
            performance_report["ai_narrative"] = ai_narrative
            
            return {
                "success": True,
                "data": {
                    "workspace_id": workspace_id,
                    "report_type": report_type,
                    "reporting_period": f"{days} days",
                    "audience": audience,
                    "include_recommendations": include_recommendations,
                    "performance_report": performance_report,
                    "generation_timestamp": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error generating performance report: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to generate performance report"
            }

    # Additional tool methods continue here...
    @tool
    async def analyze_channel_effectiveness(
        self,
        workspace_id: str,
        channels: Optional[List[str]] = None,
        effectiveness_metrics: Optional[List[str]] = None,
        comparison_period: str = "90d"
    ) -> Dict[str, Any]:
        """
        Evaluate effectiveness of different marketing channels.
        
        Args:
            workspace_id: Target workspace ID
            channels: Specific channels to analyze
            effectiveness_metrics: Metrics for effectiveness evaluation
            comparison_period: Period for comparison analysis
            
        Returns:
            Channel effectiveness analysis with recommendations
        """
        try:
            logger.info(f"Analyzing channel effectiveness for workspace {workspace_id}")
            
            if effectiveness_metrics is None:
                effectiveness_metrics = ["roi", "roas", "cpa", "ltv", "engagement_rate"]
            
            days = self._parse_date_range(comparison_period)
            start_date = datetime.now(UTC) - timedelta(days=days)
            
            # Build query for channel data
            query = (
                self.session.query(Campaign)
                .filter(
                    Campaign.workspace_id == workspace_id,
                    Campaign.created_at >= start_date
                )
            )
            
            if channels:
                platform_filters = [Platform(c) for c in channels if c in [p.value for p in Platform]]
                if platform_filters:
                    query = query.filter(Campaign.platform.in_(platform_filters))
            
            campaigns = await query.all()
            
            if not campaigns:
                return {
                    "success": False,
                    "message": "No campaign data found for channel effectiveness analysis"
                }
            
            effectiveness_analysis = {
                "channel_performance": {},
                "effectiveness_rankings": [],
                "channel_insights": {},
                "optimization_matrix": {},
                "resource_allocation": {}
            }
            
            # Analyze performance by channel
            channel_data = await self._group_campaigns_by_channel(campaigns)
            
            for channel, channel_campaigns in channel_data.items():
                channel_perf = await self._calculate_channel_effectiveness(
                    channel_campaigns, effectiveness_metrics
                )
                effectiveness_analysis["channel_performance"][channel] = channel_perf
            
            # Rank channels by effectiveness
            rankings = await self._rank_channels_by_effectiveness(
                effectiveness_analysis["channel_performance"]
            )
            effectiveness_analysis["effectiveness_rankings"] = rankings
            
            # Generate channel insights
            for channel, performance in effectiveness_analysis["channel_performance"].items():
                insights = await self._generate_channel_insights(channel, performance)
                effectiveness_analysis["channel_insights"][channel] = insights
            
            # Create optimization matrix
            optimization_matrix = await self._create_channel_optimization_matrix(
                effectiveness_analysis["channel_performance"]
            )
            effectiveness_analysis["optimization_matrix"] = optimization_matrix
            
            # Resource allocation recommendations
            resource_allocation = await self._recommend_resource_allocation(
                effectiveness_analysis["channel_performance"], effectiveness_metrics
            )
            effectiveness_analysis["resource_allocation"] = resource_allocation
            
            return {
                "success": True,
                "data": {
                    "workspace_id": workspace_id,
                    "channels_analyzed": list(channel_data.keys()),
                    "effectiveness_metrics": effectiveness_metrics,
                    "analysis_period": f"{days} days",
                    "effectiveness_analysis": effectiveness_analysis,
                    "analysis_timestamp": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error analyzing channel effectiveness: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to analyze channel effectiveness"
            }

    # Helper methods for complex calculations and analysis
    
    def _parse_date_range(self, date_range: str) -> int:
        """Parse date range string to number of days"""
        if date_range.endswith('d'):
            return int(date_range.rstrip('d'))
        elif date_range.endswith('w'):
            return int(date_range.rstrip('w')) * 7
        elif date_range.endswith('m'):
            return int(date_range.rstrip('m')) * 30
        elif date_range.endswith('y'):
            return int(date_range.rstrip('y')) * 365
        else:
            return 30  # Default to 30 days

    async def _calculate_summary_metrics(
        self, campaigns: List[Campaign], metrics: List[str]
    ) -> Dict[str, Any]:
        """Calculate comprehensive summary metrics"""
        total_spend = sum(c.spend or 0 for c in campaigns)
        total_revenue = sum(c.revenue or 0 for c in campaigns)
        total_conversions = sum(c.conversions or 0 for c in campaigns)
        total_clicks = sum(c.clicks or 0 for c in campaigns)
        total_impressions = sum(c.impressions or 0 for c in campaigns)
        
        summary = {
            "total_campaigns": len(campaigns),
            "total_spend": total_spend,
            "total_revenue": total_revenue,
            "total_conversions": total_conversions,
            "total_clicks": total_clicks,
            "total_impressions": total_impressions
        }
        
        # Calculate derived metrics
        if total_spend > 0:
            summary["roi"] = ((total_revenue / total_spend) - 1) * 100
            summary["roas"] = total_revenue / total_spend
        else:
            summary["roi"] = 0
            summary["roas"] = 0
        
        if total_conversions > 0:
            summary["cpa"] = total_spend / total_conversions
        else:
            summary["cpa"] = 0
        
        if total_clicks > 0:
            summary["cpc"] = total_spend / total_clicks
            summary["conversion_rate"] = (total_conversions / total_clicks) * 100
        else:
            summary["cpc"] = 0
            summary["conversion_rate"] = 0
        
        if total_impressions > 0:
            summary["ctr"] = (total_clicks / total_impressions) * 100
        else:
            summary["ctr"] = 0
        
        return summary

    async def _analyze_individual_campaign(
        self, campaign: Campaign, metrics: List[str]
    ) -> Dict[str, Any]:
        """Analyze performance of individual campaign"""
        spend = campaign.spend or 0
        revenue = campaign.revenue or 0
        conversions = campaign.conversions or 0
        clicks = campaign.clicks or 0
        impressions = campaign.impressions or 0
        
        campaign_analysis = {
            "campaign_id": str(campaign.id),
            "campaign_name": campaign.name,
            "platform": campaign.platform.value,
            "status": campaign.status.value,
            "spend": spend,
            "revenue": revenue,
            "conversions": conversions
        }
        
        # Calculate performance metrics
        if spend > 0:
            campaign_analysis["roi"] = ((revenue / spend) - 1) * 100
            campaign_analysis["roas"] = revenue / spend
        else:
            campaign_analysis["roi"] = 0
            campaign_analysis["roas"] = 0
        
        if conversions > 0:
            campaign_analysis["cpa"] = spend / conversions
        else:
            campaign_analysis["cpa"] = 0
        
        if clicks > 0:
            campaign_analysis["cpc"] = spend / clicks
            campaign_analysis["conversion_rate"] = (conversions / clicks) * 100
        else:
            campaign_analysis["cpc"] = 0
            campaign_analysis["conversion_rate"] = 0
        
        if impressions > 0:
            campaign_analysis["ctr"] = (clicks / impressions) * 100
        else:
            campaign_analysis["ctr"] = 0
        
        # Calculate performance score (weighted composite)
        roi_score = min(100, max(0, campaign_analysis["roi"] + 50))
        roas_score = min(100, campaign_analysis["roas"] * 25)
        ctr_score = min(100, campaign_analysis["ctr"] * 10)
        conv_rate_score = min(100, campaign_analysis["conversion_rate"] * 5)
        
        performance_score = (
            roi_score * 0.4 + 
            roas_score * 0.3 + 
            ctr_score * 0.2 + 
            conv_rate_score * 0.1
        )
        campaign_analysis["performance_score"] = round(performance_score, 2)
        
        return campaign_analysis

    async def _calculate_performance_scores(
        self, campaigns: List[Campaign], metrics: List[str]
    ) -> Dict[str, Any]:
        """Calculate overall performance scores"""
        campaign_scores = []
        
        for campaign in campaigns:
            analysis = await self._analyze_individual_campaign(campaign, metrics)
            campaign_scores.append(analysis["performance_score"])
        
        if campaign_scores:
            return {
                "average_score": statistics.mean(campaign_scores),
                "median_score": statistics.median(campaign_scores),
                "min_score": min(campaign_scores),
                "max_score": max(campaign_scores),
                "std_deviation": statistics.stdev(campaign_scores) if len(campaign_scores) > 1 else 0,
                "score_distribution": self._calculate_score_distribution(campaign_scores)
            }
        else:
            return {"message": "No performance scores available"}

    def _calculate_score_distribution(self, scores: List[float]) -> Dict[str, int]:
        """Calculate distribution of performance scores"""
        distribution = {
            "excellent": 0,    # 80-100
            "good": 0,         # 60-79
            "average": 0,      # 40-59
            "poor": 0          # 0-39
        }
        
        for score in scores:
            if score >= 80:
                distribution["excellent"] += 1
            elif score >= 60:
                distribution["good"] += 1
            elif score >= 40:
                distribution["average"] += 1
            else:
                distribution["poor"] += 1
        
        return distribution

    async def _generate_performance_insights(
        self, analysis: Dict[str, Any], metrics: List[str], date_range: str
    ) -> List[str]:
        """Generate AI-powered performance insights"""
        prompt = f"""
        Analyze this marketing performance data and provide strategic insights:
        
        Summary Metrics: {json.dumps(analysis.get("summary_metrics", {}), indent=2)}
        Performance Scores: {json.dumps(analysis.get("performance_scores", {}), indent=2)}
        
        Analysis Period: {date_range}
        Metrics Evaluated: {metrics}
        
        Provide 3-5 key insights focusing on:
        1. Performance strengths and weaknesses
        2. Notable patterns or trends
        3. Areas requiring immediate attention
        4. Strategic opportunities
        
        Keep insights concise and actionable.
        """
        
        ai_response = await self.ai_service.generate_content(prompt)
        
        # Extract insights from AI response
        insights = ai_response.split('\n')
        return [insight.strip() for insight in insights if insight.strip() and len(insight.strip()) > 20]

    async def _get_current_performance(
        self, workspace_id: str, metrics: List[str], days: int = 30
    ) -> Dict[str, Any]:
        """Get current performance metrics for benchmarking"""
        start_date = datetime.now(UTC) - timedelta(days=days)
        
        campaigns = await (
            self.session.query(Campaign)
            .filter(
                Campaign.workspace_id == workspace_id,
                Campaign.created_at >= start_date
            )
            .all()
        )
        
        if not campaigns:
            return {}
        
        return await self._calculate_summary_metrics(campaigns, metrics)

    async def _get_industry_benchmarks(
        self, industry: str, metrics: List[str], benchmark_type: str
    ) -> Dict[str, Any]:
        """Get industry benchmark data for comparison"""
        # Industry benchmark data (in production, this would come from external APIs or databases)
        industry_benchmarks = {
            "roi": {
                "average": 30.0, "median": 25.0, "std_deviation": 20.0,
                "p10": 5.0, "p25": 15.0, "p75": 40.0, "p90": 60.0
            },
            "roas": {
                "average": 4.5, "median": 4.0, "std_deviation": 2.5,
                "p10": 2.0, "p25": 3.0, "p75": 6.0, "p90": 8.0
            },
            "cpa": {
                "average": 65.0, "median": 55.0, "std_deviation": 25.0,
                "p10": 25.0, "p25": 40.0, "p75": 85.0, "p90": 110.0
            },
            "ctr": {
                "average": 2.8, "median": 2.5, "std_deviation": 1.2,
                "p10": 1.0, "p25": 1.8, "p75": 3.5, "p90": 4.5
            },
            "conversion_rate": {
                "average": 3.8, "median": 3.2, "std_deviation": 1.8,
                "p10": 1.2, "p25": 2.5, "p75": 5.0, "p90": 7.0
            }
        }
        
        # Apply industry adjustments
        industry_multipliers = {
            "ecommerce": {"roi": 1.3, "roas": 1.2, "ctr": 0.9, "conversion_rate": 1.1},
            "saas": {"roi": 1.8, "roas": 1.5, "ctr": 0.7, "conversion_rate": 0.8},
            "finance": {"roi": 0.8, "roas": 0.9, "ctr": 1.4, "conversion_rate": 1.3},
            "healthcare": {"roi": 1.0, "roas": 0.85, "ctr": 1.2, "conversion_rate": 1.1},
            "education": {"roi": 1.1, "roas": 1.0, "ctr": 1.1, "conversion_rate": 0.9},
            "retail": {"roi": 1.2, "roas": 1.1, "ctr": 1.0, "conversion_rate": 1.0}
        }
        
        multipliers = industry_multipliers.get(industry.lower(), {})
        
        # Adjust benchmarks for industry
        adjusted_benchmarks = {}
        for metric in metrics:
            if metric in industry_benchmarks and metric in multipliers:
                adjusted_benchmarks[metric] = {}
                for stat, value in industry_benchmarks[metric].items():
                    adjusted_benchmarks[metric][stat] = value * multipliers[metric]
            elif metric in industry_benchmarks:
                adjusted_benchmarks[metric] = industry_benchmarks[metric]
        
        return adjusted_benchmarks

    def _calculate_percentile_ranking(
        self, value: float, benchmark_stats: Dict[str, float]
    ) -> float:
        """Calculate percentile ranking against benchmark distribution"""
        if "p10" in benchmark_stats and "p90" in benchmark_stats:
            p10 = benchmark_stats["p10"]
            p25 = benchmark_stats.get("p25", benchmark_stats.get("average", 0) * 0.8)
            p50 = benchmark_stats.get("median", benchmark_stats.get("average", 0))
            p75 = benchmark_stats.get("p75", benchmark_stats.get("average", 0) * 1.2)
            p90 = benchmark_stats["p90"]
            
            if value <= p10:
                return 10.0
            elif value <= p25:
                return 10.0 + (value - p10) / (p25 - p10) * 15.0
            elif value <= p50:
                return 25.0 + (value - p25) / (p50 - p25) * 25.0
            elif value <= p75:
                return 50.0 + (value - p50) / (p75 - p50) * 25.0
            elif value <= p90:
                return 75.0 + (value - p75) / (p90 - p75) * 15.0
            else:
                return 90.0 + min(10.0, (value - p90) / (p90 * 0.5) * 10.0)
        else:
            # Fallback calculation using mean and std deviation
            average = benchmark_stats.get("average", 0)
            std_dev = benchmark_stats.get("std_deviation", average * 0.3)
            
            if std_dev == 0:
                return 50.0
            
            z_score = (value - average) / std_dev
            
            # Convert z-score to approximate percentile
            if z_score >= 1.645:
                return 95.0
            elif z_score >= 1.282:
                return 90.0
            elif z_score >= 0.674:
                return 75.0
            elif z_score >= 0:
                return 50.0 + (z_score / 0.674) * 25.0
            elif z_score >= -0.674:
                return 50.0 + (z_score / 0.674) * 25.0
            elif z_score >= -1.282:
                return 25.0
            elif z_score >= -1.645:
                return 10.0
            else:
                return 5.0


# Initialize the agent for use
async def get_performance_analyst_agent(session: AsyncSession) -> PerformanceAnalystAgent:
    """Factory function to create a PerformanceAnalystAgent instance"""
    return PerformanceAnalystAgent(session)