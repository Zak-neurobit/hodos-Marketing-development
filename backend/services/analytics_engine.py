"""
Analytics and Reporting Engine
Real-time metrics and custom reporting across all platforms
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, date, timedelta
from decimal import Decimal
from enum import Enum
import asyncio
from collections import defaultdict
import json
from loguru import logger

from services.platform_connectors import (
    PlatformConnector,
    CampaignMetrics,
    PlatformType
)
from services.campaign_manager import CampaignManager, PlatformManager


class MetricType(str, Enum):
    """Types of metrics available"""
    IMPRESSIONS = "impressions"
    CLICKS = "clicks"
    CONVERSIONS = "conversions"
    SPEND = "spend"
    REVENUE = "revenue"
    ROAS = "roas"
    CTR = "ctr"
    CPC = "cpc"
    CPM = "cpm"
    CPA = "cpa"
    CONVERSION_RATE = "conversion_rate"


class TimeGranularity(str, Enum):
    """Time granularity for reports"""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


class ReportType(str, Enum):
    """Types of reports available"""
    PERFORMANCE_SUMMARY = "performance_summary"
    PLATFORM_COMPARISON = "platform_comparison"
    CAMPAIGN_ANALYSIS = "campaign_analysis"
    CREATIVE_PERFORMANCE = "creative_performance"
    AUDIENCE_INSIGHTS = "audience_insights"
    BUDGET_UTILIZATION = "budget_utilization"
    CONVERSION_FUNNEL = "conversion_funnel"
    ROI_ANALYSIS = "roi_analysis"


class AnalyticsEngine:
    """Real-time analytics and reporting engine"""
    
    def __init__(self, campaign_manager: CampaignManager):
        self.campaign_manager = campaign_manager
        self._metric_cache = {}
        self._cache_ttl = 300  # 5 minutes
    
    async def get_real_time_metrics(
        self,
        campaigns: List[Dict[str, Any]],
        metrics: List[MetricType],
        date_range: Optional[Tuple[date, date]] = None
    ) -> Dict[str, Any]:
        """Get real-time metrics for campaigns"""
        
        if not date_range:
            date_end = date.today()
            date_start = date_end - timedelta(days=7)
        else:
            date_start, date_end = date_range
        
        # Check cache
        cache_key = self._generate_cache_key(campaigns, metrics, date_start, date_end)
        cached_data = self._get_cached_metrics(cache_key)
        if cached_data:
            return cached_data
        
        # Fetch metrics from platforms
        platform_metrics = await self.campaign_manager.get_multi_platform_metrics(
            campaigns,
            date_start,
            date_end
        )
        
        # Aggregate metrics
        aggregated = self._aggregate_metrics(platform_metrics, metrics)
        
        # Calculate derived metrics
        result = {
            "date_range": {
                "start": date_start.isoformat(),
                "end": date_end.isoformat()
            },
            "metrics": aggregated,
            "by_platform": self._group_by_platform(platform_metrics, metrics),
            "by_campaign": self._format_campaign_metrics(platform_metrics, metrics),
            "timestamp": datetime.now().isoformat()
        }
        
        # Cache results
        self._cache_metrics(cache_key, result)
        
        return result
    
    def _aggregate_metrics(
        self,
        platform_metrics: Dict[str, CampaignMetrics],
        requested_metrics: List[MetricType]
    ) -> Dict[str, Any]:
        """Aggregate metrics across all campaigns"""
        
        totals = {
            MetricType.IMPRESSIONS: 0,
            MetricType.CLICKS: 0,
            MetricType.CONVERSIONS: 0,
            MetricType.SPEND: Decimal("0"),
            MetricType.REVENUE: Decimal("0")
        }
        
        for metrics in platform_metrics.values():
            totals[MetricType.IMPRESSIONS] += metrics.impressions
            totals[MetricType.CLICKS] += metrics.clicks
            totals[MetricType.CONVERSIONS] += metrics.conversions
            totals[MetricType.SPEND] += metrics.spend
            if metrics.roas and metrics.spend:
                totals[MetricType.REVENUE] += metrics.spend * metrics.roas
        
        # Calculate derived metrics
        result = {}
        
        for metric in requested_metrics:
            if metric in totals:
                result[metric.value] = float(totals[metric]) if isinstance(totals[metric], Decimal) else totals[metric]
            elif metric == MetricType.ROAS:
                result[metric.value] = float(totals[MetricType.REVENUE] / totals[MetricType.SPEND]) if totals[MetricType.SPEND] > 0 else 0
            elif metric == MetricType.CTR:
                result[metric.value] = (totals[MetricType.CLICKS] / totals[MetricType.IMPRESSIONS] * 100) if totals[MetricType.IMPRESSIONS] > 0 else 0
            elif metric == MetricType.CPC:
                result[metric.value] = float(totals[MetricType.SPEND] / totals[MetricType.CLICKS]) if totals[MetricType.CLICKS] > 0 else 0
            elif metric == MetricType.CPM:
                result[metric.value] = float(totals[MetricType.SPEND] / totals[MetricType.IMPRESSIONS] * 1000) if totals[MetricType.IMPRESSIONS] > 0 else 0
            elif metric == MetricType.CPA:
                result[metric.value] = float(totals[MetricType.SPEND] / totals[MetricType.CONVERSIONS]) if totals[MetricType.CONVERSIONS] > 0 else 0
            elif metric == MetricType.CONVERSION_RATE:
                result[metric.value] = (totals[MetricType.CONVERSIONS] / totals[MetricType.CLICKS] * 100) if totals[MetricType.CLICKS] > 0 else 0
        
        return result
    
    def _group_by_platform(
        self,
        platform_metrics: Dict[str, CampaignMetrics],
        requested_metrics: List[MetricType]
    ) -> Dict[str, Dict[str, Any]]:
        """Group metrics by platform"""
        
        platform_data = defaultdict(lambda: {
            "campaigns": [],
            "totals": defaultdict(lambda: 0)
        })
        
        for key, metrics in platform_metrics.items():
            platform = key.split(":")[0]
            campaign_id = key.split(":")[1]
            
            platform_data[platform]["campaigns"].append(campaign_id)
            platform_data[platform]["totals"]["impressions"] += metrics.impressions
            platform_data[platform]["totals"]["clicks"] += metrics.clicks
            platform_data[platform]["totals"]["conversions"] += metrics.conversions
            platform_data[platform]["totals"]["spend"] += float(metrics.spend)
            if metrics.roas and metrics.spend:
                platform_data[platform]["totals"]["revenue"] += float(metrics.spend * metrics.roas)
        
        # Format results
        result = {}
        for platform, data in platform_data.items():
            platform_metrics = {}
            totals = data["totals"]
            
            for metric in requested_metrics:
                if metric == MetricType.IMPRESSIONS:
                    platform_metrics[metric.value] = totals["impressions"]
                elif metric == MetricType.CLICKS:
                    platform_metrics[metric.value] = totals["clicks"]
                elif metric == MetricType.CONVERSIONS:
                    platform_metrics[metric.value] = totals["conversions"]
                elif metric == MetricType.SPEND:
                    platform_metrics[metric.value] = totals["spend"]
                elif metric == MetricType.REVENUE:
                    platform_metrics[metric.value] = totals["revenue"]
                elif metric == MetricType.ROAS:
                    platform_metrics[metric.value] = totals["revenue"] / totals["spend"] if totals["spend"] > 0 else 0
                elif metric == MetricType.CTR:
                    platform_metrics[metric.value] = (totals["clicks"] / totals["impressions"] * 100) if totals["impressions"] > 0 else 0
                elif metric == MetricType.CPC:
                    platform_metrics[metric.value] = totals["spend"] / totals["clicks"] if totals["clicks"] > 0 else 0
                elif metric == MetricType.CPM:
                    platform_metrics[metric.value] = (totals["spend"] / totals["impressions"] * 1000) if totals["impressions"] > 0 else 0
                elif metric == MetricType.CPA:
                    platform_metrics[metric.value] = totals["spend"] / totals["conversions"] if totals["conversions"] > 0 else 0
                elif metric == MetricType.CONVERSION_RATE:
                    platform_metrics[metric.value] = (totals["conversions"] / totals["clicks"] * 100) if totals["clicks"] > 0 else 0
            
            result[platform] = {
                "campaigns_count": len(data["campaigns"]),
                "metrics": platform_metrics
            }
        
        return result
    
    def _format_campaign_metrics(
        self,
        platform_metrics: Dict[str, CampaignMetrics],
        requested_metrics: List[MetricType]
    ) -> List[Dict[str, Any]]:
        """Format metrics by campaign"""
        
        result = []
        
        for key, metrics in platform_metrics.items():
            platform, campaign_id = key.split(":")
            
            campaign_data = {
                "campaign_id": campaign_id,
                "platform": platform,
                "metrics": {}
            }
            
            for metric in requested_metrics:
                if metric == MetricType.IMPRESSIONS:
                    campaign_data["metrics"][metric.value] = metrics.impressions
                elif metric == MetricType.CLICKS:
                    campaign_data["metrics"][metric.value] = metrics.clicks
                elif metric == MetricType.CONVERSIONS:
                    campaign_data["metrics"][metric.value] = metrics.conversions
                elif metric == MetricType.SPEND:
                    campaign_data["metrics"][metric.value] = float(metrics.spend)
                elif metric == MetricType.REVENUE:
                    campaign_data["metrics"][metric.value] = float(metrics.spend * metrics.roas) if metrics.roas else 0
                elif metric == MetricType.ROAS:
                    campaign_data["metrics"][metric.value] = float(metrics.roas) if metrics.roas else 0
                elif metric == MetricType.CTR:
                    campaign_data["metrics"][metric.value] = float(metrics.ctr) if metrics.ctr else 0
                elif metric == MetricType.CPC:
                    campaign_data["metrics"][metric.value] = float(metrics.cpc) if metrics.cpc else 0
                elif metric == MetricType.CPM:
                    campaign_data["metrics"][metric.value] = float(metrics.cpm) if metrics.cpm else 0
                elif metric == MetricType.CPA:
                    campaign_data["metrics"][metric.value] = float(metrics.spend / metrics.conversions) if metrics.conversions > 0 else 0
                elif metric == MetricType.CONVERSION_RATE:
                    campaign_data["metrics"][metric.value] = float(metrics.conversion_rate) if metrics.conversion_rate else 0
            
            result.append(campaign_data)
        
        return result
    
    async def generate_report(
        self,
        report_type: ReportType,
        campaigns: List[Dict[str, Any]],
        date_range: Tuple[date, date],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate a comprehensive report"""
        
        if report_type == ReportType.PERFORMANCE_SUMMARY:
            return await self._generate_performance_summary(campaigns, date_range, options)
        elif report_type == ReportType.PLATFORM_COMPARISON:
            return await self._generate_platform_comparison(campaigns, date_range, options)
        elif report_type == ReportType.CAMPAIGN_ANALYSIS:
            return await self._generate_campaign_analysis(campaigns, date_range, options)
        elif report_type == ReportType.BUDGET_UTILIZATION:
            return await self._generate_budget_utilization(campaigns, date_range, options)
        elif report_type == ReportType.ROI_ANALYSIS:
            return await self._generate_roi_analysis(campaigns, date_range, options)
        else:
            raise ValueError(f"Unsupported report type: {report_type}")
    
    async def _generate_performance_summary(
        self,
        campaigns: List[Dict[str, Any]],
        date_range: Tuple[date, date],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate performance summary report"""
        
        # Get all key metrics
        metrics = await self.get_real_time_metrics(
            campaigns,
            [
                MetricType.IMPRESSIONS,
                MetricType.CLICKS,
                MetricType.CONVERSIONS,
                MetricType.SPEND,
                MetricType.REVENUE,
                MetricType.ROAS,
                MetricType.CTR,
                MetricType.CPC,
                MetricType.CPA
            ],
            date_range
        )
        
        # Get previous period for comparison
        date_start, date_end = date_range
        period_length = (date_end - date_start).days
        prev_date_start = date_start - timedelta(days=period_length)
        prev_date_end = date_start - timedelta(days=1)
        
        prev_metrics = await self.get_real_time_metrics(
            campaigns,
            [MetricType.SPEND, MetricType.REVENUE, MetricType.CONVERSIONS, MetricType.ROAS],
            (prev_date_start, prev_date_end)
        )
        
        # Calculate changes
        changes = {}
        for metric in ["spend", "revenue", "conversions", "roas"]:
            current = metrics["metrics"].get(metric, 0)
            previous = prev_metrics["metrics"].get(metric, 0)
            if previous > 0:
                changes[f"{metric}_change"] = round((current - previous) / previous * 100, 1)
            else:
                changes[f"{metric}_change"] = 0
        
        # Top performers
        campaign_metrics = sorted(
            metrics["by_campaign"],
            key=lambda x: x["metrics"].get("roas", 0),
            reverse=True
        )
        
        return {
            "report_type": "performance_summary",
            "date_range": {
                "start": date_start.isoformat(),
                "end": date_end.isoformat()
            },
            "summary": {
                "total_spend": metrics["metrics"]["spend"],
                "total_revenue": metrics["metrics"]["revenue"],
                "total_conversions": metrics["metrics"]["conversions"],
                "overall_roas": metrics["metrics"]["roas"],
                "average_cpa": metrics["metrics"]["cpa"],
                "average_ctr": metrics["metrics"]["ctr"]
            },
            "changes_vs_previous": changes,
            "top_performers": campaign_metrics[:5],
            "bottom_performers": campaign_metrics[-5:] if len(campaign_metrics) > 5 else [],
            "by_platform": metrics["by_platform"],
            "generated_at": datetime.now().isoformat()
        }
    
    async def _generate_platform_comparison(
        self,
        campaigns: List[Dict[str, Any]],
        date_range: Tuple[date, date],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate platform comparison report"""
        
        metrics = await self.get_real_time_metrics(
            campaigns,
            [
                MetricType.IMPRESSIONS,
                MetricType.CLICKS,
                MetricType.CONVERSIONS,
                MetricType.SPEND,
                MetricType.REVENUE,
                MetricType.ROAS,
                MetricType.CTR,
                MetricType.CPC,
                MetricType.CPA,
                MetricType.CONVERSION_RATE
            ],
            date_range
        )
        
        # Rank platforms by different metrics
        platforms = list(metrics["by_platform"].keys())
        
        rankings = {
            "by_roas": sorted(platforms, key=lambda p: metrics["by_platform"][p]["metrics"].get("roas", 0), reverse=True),
            "by_conversions": sorted(platforms, key=lambda p: metrics["by_platform"][p]["metrics"].get("conversions", 0), reverse=True),
            "by_efficiency": sorted(platforms, key=lambda p: metrics["by_platform"][p]["metrics"].get("cpa", float('inf'))),
            "by_volume": sorted(platforms, key=lambda p: metrics["by_platform"][p]["metrics"].get("impressions", 0), reverse=True)
        }
        
        # Platform strengths and weaknesses
        insights = []
        for platform in platforms:
            platform_metrics = metrics["by_platform"][platform]["metrics"]
            
            strengths = []
            weaknesses = []
            
            # Analyze performance
            if platform_metrics.get("roas", 0) > metrics["metrics"]["roas"]:
                strengths.append("Above average ROAS")
            else:
                weaknesses.append("Below average ROAS")
            
            if platform_metrics.get("ctr", 0) > metrics["metrics"]["ctr"]:
                strengths.append("High engagement rate")
            else:
                weaknesses.append("Low engagement rate")
            
            if platform_metrics.get("cpa", float('inf')) < metrics["metrics"]["cpa"]:
                strengths.append("Efficient conversions")
            else:
                weaknesses.append("High conversion costs")
            
            insights.append({
                "platform": platform,
                "strengths": strengths,
                "weaknesses": weaknesses,
                "recommendation": self._generate_platform_recommendation(platform, strengths, weaknesses)
            })
        
        return {
            "report_type": "platform_comparison",
            "date_range": {
                "start": date_range[0].isoformat(),
                "end": date_range[1].isoformat()
            },
            "platform_metrics": metrics["by_platform"],
            "rankings": rankings,
            "insights": insights,
            "budget_allocation_recommendation": self._recommend_budget_allocation(metrics["by_platform"]),
            "generated_at": datetime.now().isoformat()
        }
    
    async def _generate_campaign_analysis(
        self,
        campaigns: List[Dict[str, Any]],
        date_range: Tuple[date, date],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate detailed campaign analysis"""
        
        metrics = await self.get_real_time_metrics(
            campaigns,
            list(MetricType),
            date_range
        )
        
        # Get time series data
        time_series = await self._get_time_series_metrics(
            campaigns,
            [MetricType.SPEND, MetricType.CONVERSIONS, MetricType.ROAS],
            date_range,
            TimeGranularity.DAILY
        )
        
        # Analyze each campaign
        campaign_analysis = []
        
        for campaign_data in metrics["by_campaign"]:
            campaign_metrics = campaign_data["metrics"]
            
            # Performance score (0-100)
            score = self._calculate_campaign_score(campaign_metrics)
            
            # Trend analysis
            trend = self._analyze_trend(
                time_series.get(f"{campaign_data['platform']}:{campaign_data['campaign_id']}", [])
            )
            
            # Health indicators
            health = self._assess_campaign_health(campaign_metrics)
            
            campaign_analysis.append({
                "campaign_id": campaign_data["campaign_id"],
                "platform": campaign_data["platform"],
                "performance_score": score,
                "health_status": health["status"],
                "health_issues": health["issues"],
                "trend": trend,
                "metrics": campaign_metrics,
                "recommendations": self._generate_campaign_recommendations(
                    campaign_metrics,
                    health,
                    trend
                )
            })
        
        # Sort by performance score
        campaign_analysis.sort(key=lambda x: x["performance_score"], reverse=True)
        
        return {
            "report_type": "campaign_analysis",
            "date_range": {
                "start": date_range[0].isoformat(),
                "end": date_range[1].isoformat()
            },
            "total_campaigns": len(campaigns),
            "campaigns": campaign_analysis,
            "summary": {
                "healthy_campaigns": len([c for c in campaign_analysis if c["health_status"] == "healthy"]),
                "warning_campaigns": len([c for c in campaign_analysis if c["health_status"] == "warning"]),
                "critical_campaigns": len([c for c in campaign_analysis if c["health_status"] == "critical"]),
                "average_score": sum(c["performance_score"] for c in campaign_analysis) / len(campaign_analysis) if campaign_analysis else 0
            },
            "generated_at": datetime.now().isoformat()
        }
    
    async def _generate_budget_utilization(
        self,
        campaigns: List[Dict[str, Any]],
        date_range: Tuple[date, date],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate budget utilization report"""
        
        metrics = await self.get_real_time_metrics(
            campaigns,
            [MetricType.SPEND, MetricType.REVENUE, MetricType.ROAS],
            date_range
        )
        
        # Get daily spend data
        daily_data = await self._get_time_series_metrics(
            campaigns,
            [MetricType.SPEND],
            date_range,
            TimeGranularity.DAILY
        )
        
        # Calculate budget metrics
        total_days = (date_range[1] - date_range[0]).days + 1
        total_spend = metrics["metrics"]["spend"]
        daily_average = total_spend / total_days if total_days > 0 else 0
        
        # Budget efficiency by platform
        platform_efficiency = {}
        for platform, data in metrics["by_platform"].items():
            platform_metrics = data["metrics"]
            efficiency_score = platform_metrics.get("roas", 0) * 100 / (platform_metrics.get("spend", 1) / 1000)
            platform_efficiency[platform] = {
                "spend": platform_metrics.get("spend", 0),
                "spend_percentage": platform_metrics.get("spend", 0) / total_spend * 100 if total_spend > 0 else 0,
                "roas": platform_metrics.get("roas", 0),
                "efficiency_score": round(efficiency_score, 2)
            }
        
        # Pacing analysis
        if options and "monthly_budget" in options:
            monthly_budget = options["monthly_budget"]
            days_in_month = 30
            expected_spend = (total_days / days_in_month) * monthly_budget
            pacing = {
                "expected_spend": expected_spend,
                "actual_spend": total_spend,
                "variance": total_spend - expected_spend,
                "pacing_percentage": (total_spend / expected_spend * 100) if expected_spend > 0 else 0,
                "daily_budget_needed": (monthly_budget - total_spend) / (days_in_month - total_days) if days_in_month > total_days else 0
            }
        else:
            pacing = None
        
        return {
            "report_type": "budget_utilization",
            "date_range": {
                "start": date_range[0].isoformat(),
                "end": date_range[1].isoformat()
            },
            "summary": {
                "total_spend": total_spend,
                "daily_average_spend": round(daily_average, 2),
                "total_revenue": metrics["metrics"]["revenue"],
                "overall_roas": metrics["metrics"]["roas"]
            },
            "platform_breakdown": platform_efficiency,
            "pacing": pacing,
            "recommendations": self._generate_budget_recommendations(
                platform_efficiency,
                pacing,
                metrics["metrics"]
            ),
            "generated_at": datetime.now().isoformat()
        }
    
    async def _generate_roi_analysis(
        self,
        campaigns: List[Dict[str, Any]],
        date_range: Tuple[date, date],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate ROI analysis report"""
        
        metrics = await self.get_real_time_metrics(
            campaigns,
            [
                MetricType.SPEND,
                MetricType.REVENUE,
                MetricType.CONVERSIONS,
                MetricType.ROAS,
                MetricType.CPA
            ],
            date_range
        )
        
        # Calculate ROI metrics
        total_spend = metrics["metrics"]["spend"]
        total_revenue = metrics["metrics"]["revenue"]
        roi = ((total_revenue - total_spend) / total_spend * 100) if total_spend > 0 else 0
        
        # Profit analysis
        profit = total_revenue - total_spend
        profit_margin = (profit / total_revenue * 100) if total_revenue > 0 else 0
        
        # Break-even analysis
        if options and "fixed_costs" in options:
            fixed_costs = options["fixed_costs"]
            total_costs = total_spend + fixed_costs
            break_even_revenue = total_costs
            break_even_conversions = int(break_even_revenue / (total_revenue / metrics["metrics"]["conversions"])) if metrics["metrics"]["conversions"] > 0 else 0
        else:
            break_even_revenue = total_spend
            break_even_conversions = int(total_spend / (total_revenue / metrics["metrics"]["conversions"])) if metrics["metrics"]["conversions"] > 0 else 0
        
        # ROI by platform
        platform_roi = {}
        for platform, data in metrics["by_platform"].items():
            platform_metrics = data["metrics"]
            platform_spend = platform_metrics.get("spend", 0)
            platform_revenue = platform_metrics.get("revenue", 0)
            platform_roi[platform] = {
                "spend": platform_spend,
                "revenue": platform_revenue,
                "profit": platform_revenue - platform_spend,
                "roi": ((platform_revenue - platform_spend) / platform_spend * 100) if platform_spend > 0 else 0,
                "roas": platform_metrics.get("roas", 0)
            }
        
        # Lifetime value analysis (if provided)
        if options and "average_ltv" in options:
            ltv = options["average_ltv"]
            ltv_analysis = {
                "average_ltv": ltv,
                "cpa": metrics["metrics"]["cpa"],
                "ltv_to_cpa_ratio": ltv / metrics["metrics"]["cpa"] if metrics["metrics"]["cpa"] > 0 else 0,
                "projected_lifetime_revenue": metrics["metrics"]["conversions"] * ltv,
                "projected_lifetime_roi": ((metrics["metrics"]["conversions"] * ltv - total_spend) / total_spend * 100) if total_spend > 0 else 0
            }
        else:
            ltv_analysis = None
        
        return {
            "report_type": "roi_analysis",
            "date_range": {
                "start": date_range[0].isoformat(),
                "end": date_range[1].isoformat()
            },
            "summary": {
                "total_spend": total_spend,
                "total_revenue": total_revenue,
                "profit": round(profit, 2),
                "roi_percentage": round(roi, 2),
                "profit_margin": round(profit_margin, 2),
                "roas": metrics["metrics"]["roas"]
            },
            "break_even_analysis": {
                "break_even_revenue": round(break_even_revenue, 2),
                "break_even_conversions": break_even_conversions,
                "current_conversions": metrics["metrics"]["conversions"],
                "distance_to_break_even": max(0, break_even_conversions - metrics["metrics"]["conversions"])
            },
            "platform_roi": platform_roi,
            "ltv_analysis": ltv_analysis,
            "recommendations": self._generate_roi_recommendations(
                roi,
                platform_roi,
                ltv_analysis
            ),
            "generated_at": datetime.now().isoformat()
        }
    
    async def _get_time_series_metrics(
        self,
        campaigns: List[Dict[str, Any]],
        metrics: List[MetricType],
        date_range: Tuple[date, date],
        granularity: TimeGranularity
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Get time series data for metrics"""
        
        # This is a simplified implementation
        # In production, this would fetch granular data from platforms
        
        time_series = defaultdict(list)
        
        # Generate date points based on granularity
        date_points = self._generate_date_points(date_range, granularity)
        
        # For demo purposes, generate synthetic time series
        for campaign in campaigns:
            key = f"{campaign['platform']}:{campaign['campaign_id']}"
            
            for date_point in date_points:
                point_data = {
                    "date": date_point.isoformat(),
                    "metrics": {}
                }
                
                # Generate synthetic metrics
                for metric in metrics:
                    if metric == MetricType.SPEND:
                        point_data["metrics"][metric.value] = 100 + (hash(f"{key}{date_point}") % 50)
                    elif metric == MetricType.CONVERSIONS:
                        point_data["metrics"][metric.value] = 5 + (hash(f"{key}{date_point}conv") % 10)
                    elif metric == MetricType.ROAS:
                        point_data["metrics"][metric.value] = 2.5 + (hash(f"{key}{date_point}roas") % 30) / 10
                
                time_series[key].append(point_data)
        
        return dict(time_series)
    
    def _generate_date_points(
        self,
        date_range: Tuple[date, date],
        granularity: TimeGranularity
    ) -> List[date]:
        """Generate date points based on granularity"""
        
        start_date, end_date = date_range
        date_points = []
        
        if granularity == TimeGranularity.DAILY:
            current = start_date
            while current <= end_date:
                date_points.append(current)
                current += timedelta(days=1)
        elif granularity == TimeGranularity.WEEKLY:
            current = start_date
            while current <= end_date:
                date_points.append(current)
                current += timedelta(days=7)
        elif granularity == TimeGranularity.MONTHLY:
            current = start_date.replace(day=1)
            while current <= end_date:
                date_points.append(current)
                # Move to next month
                if current.month == 12:
                    current = current.replace(year=current.year + 1, month=1)
                else:
                    current = current.replace(month=current.month + 1)
        
        return date_points
    
    def _calculate_campaign_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate campaign performance score (0-100)"""
        
        score = 0
        weights = {
            "roas": 0.3,
            "ctr": 0.2,
            "conversion_rate": 0.2,
            "volume": 0.15,
            "efficiency": 0.15
        }
        
        # ROAS component
        roas = metrics.get("roas", 0)
        roas_score = min(roas / 4.0, 1.0) * 100 * weights["roas"]
        score += roas_score
        
        # CTR component
        ctr = metrics.get("ctr", 0)
        ctr_score = min(ctr / 2.0, 1.0) * 100 * weights["ctr"]
        score += ctr_score
        
        # Conversion rate component
        conv_rate = metrics.get("conversion_rate", 0)
        conv_score = min(conv_rate / 5.0, 1.0) * 100 * weights["conversion_rate"]
        score += conv_score
        
        # Volume component (conversions)
        conversions = metrics.get("conversions", 0)
        volume_score = min(conversions / 100, 1.0) * 100 * weights["volume"]
        score += volume_score
        
        # Efficiency component (CPA)
        cpa = metrics.get("cpa", float('inf'))
        if cpa < float('inf') and cpa > 0:
            efficiency_score = min(50 / cpa, 1.0) * 100 * weights["efficiency"]
            score += efficiency_score
        
        return round(score, 1)
    
    def _analyze_trend(self, time_series: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze trend from time series data"""
        
        if len(time_series) < 2:
            return {"direction": "stable", "strength": 0}
        
        # Simple trend analysis based on first and last periods
        first_period = time_series[0]["metrics"]
        last_period = time_series[-1]["metrics"]
        
        # Calculate average change across metrics
        changes = []
        
        for metric in ["spend", "conversions", "roas"]:
            if metric in first_period and metric in last_period:
                first_val = first_period[metric]
                last_val = last_period[metric]
                if first_val > 0:
                    change = (last_val - first_val) / first_val
                    changes.append(change)
        
        if not changes:
            return {"direction": "stable", "strength": 0}
        
        avg_change = sum(changes) / len(changes)
        
        if avg_change > 0.1:
            direction = "improving"
        elif avg_change < -0.1:
            direction = "declining"
        else:
            direction = "stable"
        
        strength = min(abs(avg_change) * 100, 100)
        
        return {
            "direction": direction,
            "strength": round(strength, 1),
            "change_percentage": round(avg_change * 100, 1)
        }
    
    def _assess_campaign_health(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Assess campaign health status"""
        
        issues = []
        
        # Check ROAS
        roas = metrics.get("roas", 0)
        if roas < 1.5:
            issues.append("Low ROAS - not profitable")
        elif roas < 2.0:
            issues.append("ROAS below target")
        
        # Check CTR
        ctr = metrics.get("ctr", 0)
        if ctr < 0.5:
            issues.append("Very low CTR - poor ad relevance")
        elif ctr < 1.0:
            issues.append("Below average CTR")
        
        # Check conversions
        conversions = metrics.get("conversions", 0)
        if conversions == 0:
            issues.append("No conversions")
        elif conversions < 10:
            issues.append("Low conversion volume")
        
        # Check CPA
        cpa = metrics.get("cpa", 0)
        if cpa > 100:
            issues.append("High cost per acquisition")
        
        # Determine status
        if len(issues) >= 3 or "No conversions" in issues or "Low ROAS - not profitable" in issues:
            status = "critical"
        elif len(issues) >= 1:
            status = "warning"
        else:
            status = "healthy"
        
        return {
            "status": status,
            "issues": issues
        }
    
    def _generate_platform_recommendation(
        self,
        platform: str,
        strengths: List[str],
        weaknesses: List[str]
    ) -> str:
        """Generate recommendation for a platform"""
        
        if not weaknesses:
            return f"Continue scaling {platform} - strong performance across all metrics"
        elif len(weaknesses) > len(strengths):
            return f"Review and optimize {platform} campaigns - multiple performance issues detected"
        else:
            return f"Optimize {platform} to address: {', '.join(weaknesses)}"
    
    def _recommend_budget_allocation(
        self,
        platform_metrics: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Recommend budget allocation across platforms"""
        
        total_spend = sum(
            data["metrics"].get("spend", 0)
            for data in platform_metrics.values()
        )
        
        if total_spend == 0:
            return {"message": "No spend data available"}
        
        # Score each platform
        platform_scores = {}
        for platform, data in platform_metrics.items():
            metrics = data["metrics"]
            # Simple scoring based on ROAS and efficiency
            score = metrics.get("roas", 0) * 0.6 + (1 / (metrics.get("cpa", 100) / 50)) * 0.4
            platform_scores[platform] = max(score, 0.1)
        
        # Calculate recommended allocation
        total_score = sum(platform_scores.values())
        recommendations = {}
        
        for platform, score in platform_scores.items():
            current_spend = platform_metrics[platform]["metrics"].get("spend", 0)
            current_percentage = current_spend / total_spend * 100
            recommended_percentage = score / total_score * 100
            
            recommendations[platform] = {
                "current_percentage": round(current_percentage, 1),
                "recommended_percentage": round(recommended_percentage, 1),
                "change": round(recommended_percentage - current_percentage, 1)
            }
        
        return recommendations
    
    def _generate_campaign_recommendations(
        self,
        metrics: Dict[str, Any],
        health: Dict[str, Any],
        trend: Dict[str, Any]
    ) -> List[str]:
        """Generate recommendations for a campaign"""
        
        recommendations = []
        
        # Based on health issues
        if "Low ROAS - not profitable" in health["issues"]:
            recommendations.append("Consider pausing campaign or major optimization")
        if "Very low CTR - poor ad relevance" in health["issues"]:
            recommendations.append("Refresh ad creatives and review targeting")
        if "No conversions" in health["issues"]:
            recommendations.append("Review conversion tracking and landing page")
        
        # Based on trend
        if trend["direction"] == "declining" and trend["strength"] > 20:
            recommendations.append("Investigate cause of performance decline")
        elif trend["direction"] == "improving" and trend["strength"] > 20:
            recommendations.append("Consider increasing budget to capitalize on momentum")
        
        # Based on metrics
        if metrics.get("roas", 0) > 4.0:
            recommendations.append("High performer - increase budget allocation")
        if metrics.get("ctr", 0) > 2.0:
            recommendations.append("Strong creative performance - test similar ads")
        
        return recommendations
    
    def _generate_budget_recommendations(
        self,
        platform_efficiency: Dict[str, Any],
        pacing: Optional[Dict[str, Any]],
        overall_metrics: Dict[str, Any]
    ) -> List[str]:
        """Generate budget recommendations"""
        
        recommendations = []
        
        # Pacing recommendations
        if pacing:
            if pacing["pacing_percentage"] > 110:
                recommendations.append("Budget pacing too fast - reduce daily spend or increase monthly budget")
            elif pacing["pacing_percentage"] < 90:
                recommendations.append("Budget pacing too slow - increase daily spend to fully utilize budget")
        
        # Efficiency recommendations
        high_efficiency_platforms = [
            p for p, data in platform_efficiency.items()
            if data["efficiency_score"] > 50
        ]
        if high_efficiency_platforms:
            recommendations.append(f"Shift more budget to high-efficiency platforms: {', '.join(high_efficiency_platforms)}")
        
        # Overall performance
        if overall_metrics.get("roas", 0) > 3.0:
            recommendations.append("Strong overall performance - consider increasing total budget")
        elif overall_metrics.get("roas", 0) < 2.0:
            recommendations.append("Below target ROAS - optimize before increasing spend")
        
        return recommendations
    
    def _generate_roi_recommendations(
        self,
        overall_roi: float,
        platform_roi: Dict[str, Any],
        ltv_analysis: Optional[Dict[str, Any]]
    ) -> List[str]:
        """Generate ROI recommendations"""
        
        recommendations = []
        
        # Overall ROI recommendations
        if overall_roi > 100:
            recommendations.append("Excellent ROI - scale successful campaigns")
        elif overall_roi > 50:
            recommendations.append("Good ROI - optimize underperformers to increase overall returns")
        elif overall_roi > 0:
            recommendations.append("Positive ROI but below target - focus on efficiency improvements")
        else:
            recommendations.append("Negative ROI - urgent optimization needed")
        
        # Platform-specific
        for platform, data in platform_roi.items():
            if data["roi"] < 0:
                recommendations.append(f"Review {platform} strategy - currently unprofitable")
            elif data["roi"] > 150:
                recommendations.append(f"Scale {platform} campaigns - exceptional ROI")
        
        # LTV recommendations
        if ltv_analysis:
            if ltv_analysis["ltv_to_cpa_ratio"] > 3:
                recommendations.append("Strong LTV:CPA ratio - can afford higher CPAs for growth")
            elif ltv_analysis["ltv_to_cpa_ratio"] < 2:
                recommendations.append("Low LTV:CPA ratio - focus on retention or reduce acquisition costs")
        
        return recommendations
    
    def _generate_cache_key(
        self,
        campaigns: List[Dict[str, Any]],
        metrics: List[MetricType],
        date_start: date,
        date_end: date
    ) -> str:
        """Generate cache key for metrics"""
        
        campaign_ids = sorted([f"{c['platform']}:{c['campaign_id']}" for c in campaigns])
        metric_names = sorted([m.value for m in metrics])
        
        key_parts = [
            "metrics",
            date_start.isoformat(),
            date_end.isoformat(),
            ",".join(campaign_ids),
            ",".join(metric_names)
        ]
        
        return ":".join(key_parts)
    
    def _get_cached_metrics(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Get metrics from cache"""
        
        if cache_key in self._metric_cache:
            cached_data, timestamp = self._metric_cache[cache_key]
            if datetime.now().timestamp() - timestamp < self._cache_ttl:
                return cached_data
        
        return None
    
    def _cache_metrics(self, cache_key: str, data: Dict[str, Any]):
        """Cache metrics data"""
        
        self._metric_cache[cache_key] = (data, datetime.now().timestamp())
        
        # Clean old cache entries
        if len(self._metric_cache) > 100:
            current_time = datetime.now().timestamp()
            self._metric_cache = {
                k: v for k, v in self._metric_cache.items()
                if current_time - v[1] < self._cache_ttl
            }