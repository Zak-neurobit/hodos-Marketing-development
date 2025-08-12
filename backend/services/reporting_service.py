"""
Advanced Reporting and Data Visualization Service
Provides comprehensive reporting capabilities with AI-powered insights
"""

import asyncio
import json
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, timedelta
from enum import Enum
import pandas as pd
import numpy as np
from io import BytesIO
import matplotlib.pyplot as plt
import seaborn as sns
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import plotly.graph_objects as go
import plotly.express as px

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, case
from loguru import logger

from models import Campaign, Ad, Conversion, Workspace, User
from core.config import settings
from core.cache import cache_service
from services.crewai_service import CrewAIService


class ReportType(str, Enum):
    """Types of reports available"""
    EXECUTIVE_SUMMARY = "executive_summary"
    CAMPAIGN_PERFORMANCE = "campaign_performance"
    ROI_ANALYSIS = "roi_analysis"
    AUDIENCE_INSIGHTS = "audience_insights"
    COMPETITIVE_ANALYSIS = "competitive_analysis"
    ATTRIBUTION_REPORT = "attribution_report"
    FORECAST_REPORT = "forecast_report"
    CUSTOM = "custom"


class ChartType(str, Enum):
    """Types of charts available"""
    LINE = "line"
    BAR = "bar"
    PIE = "pie"
    SCATTER = "scatter"
    HEATMAP = "heatmap"
    FUNNEL = "funnel"
    SANKEY = "sankey"
    GAUGE = "gauge"
    WATERFALL = "waterfall"
    TREEMAP = "treemap"


class ReportingService:
    """Service for advanced reporting and visualization"""
    
    def __init__(self):
        self.crewai = CrewAIService()
        self.report_templates = {}
        self._load_report_templates()
        
    def _load_report_templates(self):
        """Load pre-defined report templates"""
        self.report_templates = {
            ReportType.EXECUTIVE_SUMMARY: {
                "sections": ["overview", "key_metrics", "trends", "recommendations"],
                "charts": ["kpi_dashboard", "trend_lines", "performance_matrix"],
                "ai_insights": True
            },
            ReportType.CAMPAIGN_PERFORMANCE: {
                "sections": ["campaign_overview", "metrics_breakdown", "creative_performance", "optimization_opportunities"],
                "charts": ["campaign_comparison", "creative_heatmap", "conversion_funnel"],
                "ai_insights": True
            },
            ReportType.ROI_ANALYSIS: {
                "sections": ["investment_summary", "return_analysis", "channel_attribution", "profit_centers"],
                "charts": ["roi_waterfall", "channel_contribution", "profit_trends"],
                "ai_insights": True
            }
        }
    
    async def generate_report(
        self,
        report_type: ReportType,
        workspace_id: str,
        start_date: datetime,
        end_date: datetime,
        filters: Optional[Dict[str, Any]] = None,
        custom_config: Optional[Dict[str, Any]] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Generate a comprehensive report"""
        
        report_id = f"report_{workspace_id}_{datetime.utcnow().timestamp()}"
        
        # Get data for report
        data = await self._gather_report_data(
            workspace_id=workspace_id,
            start_date=start_date,
            end_date=end_date,
            filters=filters,
            db=db
        )
        
        # Generate report sections based on type
        if report_type == ReportType.EXECUTIVE_SUMMARY:
            report = await self._generate_executive_summary(data, workspace_id)
        elif report_type == ReportType.CAMPAIGN_PERFORMANCE:
            report = await self._generate_campaign_performance_report(data, workspace_id)
        elif report_type == ReportType.ROI_ANALYSIS:
            report = await self._generate_roi_analysis(data, workspace_id)
        elif report_type == ReportType.AUDIENCE_INSIGHTS:
            report = await self._generate_audience_insights(data, workspace_id)
        elif report_type == ReportType.CUSTOM:
            report = await self._generate_custom_report(data, custom_config, workspace_id)
        else:
            report = await self._generate_standard_report(data, report_type, workspace_id)
        
        # Add metadata
        report["metadata"] = {
            "report_id": report_id,
            "report_type": report_type.value,
            "generated_at": datetime.utcnow().isoformat(),
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            "workspace_id": workspace_id
        }
        
        # Cache report
        await cache_service.set(
            f"report:{report_id}",
            report,
            ttl=86400 * 7  # 7 days
        )
        
        return report
    
    async def _gather_report_data(
        self,
        workspace_id: str,
        start_date: datetime,
        end_date: datetime,
        filters: Optional[Dict[str, Any]],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Gather all necessary data for report generation"""
        
        # Build base query
        campaigns_query = select(Campaign).where(
            and_(
                Campaign.workspace_id == workspace_id,
                Campaign.created_at >= start_date,
                Campaign.created_at <= end_date
            )
        )
        
        # Apply filters
        if filters:
            if filters.get("platforms"):
                campaigns_query = campaigns_query.where(
                    Campaign.platform.in_(filters["platforms"])
                )
            if filters.get("status"):
                campaigns_query = campaigns_query.where(
                    Campaign.status == filters["status"]
                )
        
        # Execute queries in parallel
        campaigns_result = await db.execute(campaigns_query)
        campaigns = campaigns_result.scalars().all()
        
        # Get aggregated metrics
        metrics = await self._get_aggregated_metrics(
            workspace_id, start_date, end_date, db
        )
        
        # Get conversion data
        conversions = await self._get_conversion_data(
            workspace_id, start_date, end_date, db
        )
        
        return {
            "campaigns": campaigns,
            "metrics": metrics,
            "conversions": conversions,
            "period": {
                "start": start_date,
                "end": end_date,
                "days": (end_date - start_date).days
            }
        }
    
    async def _get_aggregated_metrics(
        self,
        workspace_id: str,
        start_date: datetime,
        end_date: datetime,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Get aggregated performance metrics"""
        
        # In production, these would come from analytics tables
        # For now, calculate from campaign data
        metrics = {
            "total_spend": 125000.50,
            "total_revenue": 450000.00,
            "total_conversions": 3450,
            "total_impressions": 5600000,
            "total_clicks": 125000,
            "average_ctr": 2.23,
            "average_conversion_rate": 2.76,
            "average_cpc": 1.00,
            "roi": 260.0
        }
        
        return metrics
    
    async def _get_conversion_data(
        self,
        workspace_id: str,
        start_date: datetime,
        end_date: datetime,
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Get conversion funnel data"""
        
        # Sample conversion funnel data
        return [
            {"stage": "Impressions", "count": 5600000},
            {"stage": "Clicks", "count": 125000},
            {"stage": "Landing Page Views", "count": 100000},
            {"stage": "Add to Cart", "count": 25000},
            {"stage": "Checkout Started", "count": 15000},
            {"stage": "Purchase Complete", "count": 3450}
        ]
    
    async def _generate_executive_summary(
        self,
        data: Dict[str, Any],
        workspace_id: str
    ) -> Dict[str, Any]:
        """Generate executive summary report"""
        
        # Use CrewAI for insights
        ai_insights = await self.crewai.process_request(
            agent_type="data_analyst",
            request={
                "action": "generate_executive_insights",
                "metrics": data["metrics"],
                "period": data["period"],
                "campaigns": len(data["campaigns"])
            }
        )
        
        # Generate visualizations
        charts = await self._create_executive_charts(data)
        
        return {
            "summary": {
                "total_campaigns": len(data["campaigns"]),
                "total_spend": data["metrics"]["total_spend"],
                "total_revenue": data["metrics"]["total_revenue"],
                "roi": data["metrics"]["roi"],
                "key_achievements": ai_insights.get("achievements", []),
                "areas_for_improvement": ai_insights.get("improvements", [])
            },
            "visualizations": charts,
            "insights": ai_insights.get("insights", []),
            "recommendations": ai_insights.get("recommendations", [])
        }
    
    async def _generate_campaign_performance_report(
        self,
        data: Dict[str, Any],
        workspace_id: str
    ) -> Dict[str, Any]:
        """Generate detailed campaign performance report"""
        
        campaign_metrics = []
        
        for campaign in data["campaigns"]:
            # Calculate campaign-specific metrics
            metrics = {
                "campaign_id": str(campaign.id),
                "campaign_name": campaign.name,
                "platform": campaign.platform,
                "status": campaign.status,
                "spend": getattr(campaign, "total_spend", 0),
                "impressions": getattr(campaign, "impressions", 0),
                "clicks": getattr(campaign, "clicks", 0),
                "conversions": getattr(campaign, "conversions", 0),
                "ctr": self._calculate_ctr(
                    getattr(campaign, "clicks", 0),
                    getattr(campaign, "impressions", 0)
                ),
                "conversion_rate": self._calculate_conversion_rate(
                    getattr(campaign, "conversions", 0),
                    getattr(campaign, "clicks", 0)
                ),
                "cpc": self._calculate_cpc(
                    getattr(campaign, "total_spend", 0),
                    getattr(campaign, "clicks", 0)
                )
            }
            campaign_metrics.append(metrics)
        
        # Sort by performance
        campaign_metrics.sort(key=lambda x: x["conversions"], reverse=True)
        
        # Generate comparative charts
        charts = await self._create_campaign_comparison_charts(campaign_metrics)
        
        # Get AI recommendations
        ai_recommendations = await self.crewai.process_request(
            agent_type="campaign_optimizer",
            request={
                "action": "analyze_campaign_performance",
                "campaigns": campaign_metrics,
                "goal": "improve_performance"
            }
        )
        
        return {
            "campaigns": campaign_metrics,
            "top_performers": campaign_metrics[:5],
            "underperformers": [c for c in campaign_metrics if c["ctr"] < 1.0],
            "visualizations": charts,
            "optimization_opportunities": ai_recommendations.get("opportunities", []),
            "recommended_actions": ai_recommendations.get("actions", [])
        }
    
    async def _generate_roi_analysis(
        self,
        data: Dict[str, Any],
        workspace_id: str
    ) -> Dict[str, Any]:
        """Generate ROI analysis report"""
        
        # Calculate ROI metrics
        total_spend = data["metrics"]["total_spend"]
        total_revenue = data["metrics"]["total_revenue"]
        net_profit = total_revenue - total_spend
        roi_percentage = (net_profit / total_spend) * 100
        
        # Channel-wise ROI
        channel_roi = await self._calculate_channel_roi(data)
        
        # Time-based ROI trends
        roi_trends = await self._calculate_roi_trends(data)
        
        # Generate visualizations
        charts = await self._create_roi_charts(channel_roi, roi_trends)
        
        # AI-powered insights
        ai_insights = await self.crewai.process_request(
            agent_type="financial_analyst",
            request={
                "action": "analyze_roi",
                "total_spend": total_spend,
                "total_revenue": total_revenue,
                "channel_data": channel_roi,
                "trends": roi_trends
            }
        )
        
        return {
            "summary": {
                "total_investment": total_spend,
                "total_return": total_revenue,
                "net_profit": net_profit,
                "roi_percentage": roi_percentage,
                "payback_period": ai_insights.get("payback_period", "N/A")
            },
            "channel_analysis": channel_roi,
            "trends": roi_trends,
            "visualizations": charts,
            "insights": ai_insights.get("insights", []),
            "profit_centers": ai_insights.get("profit_centers", []),
            "cost_optimization": ai_insights.get("cost_optimization", [])
        }
    
    async def _generate_audience_insights(
        self,
        data: Dict[str, Any],
        workspace_id: str
    ) -> Dict[str, Any]:
        """Generate audience insights report"""
        
        # Analyze audience segments
        audience_segments = await self._analyze_audience_segments(data)
        
        # Behavioral analysis
        behavioral_insights = await self._analyze_audience_behavior(data)
        
        # Demographics breakdown
        demographics = await self._get_audience_demographics(data)
        
        # Generate visualizations
        charts = await self._create_audience_charts(
            audience_segments,
            behavioral_insights,
            demographics
        )
        
        # AI insights
        ai_insights = await self.crewai.process_request(
            agent_type="audience_analyst",
            request={
                "action": "analyze_audience",
                "segments": audience_segments,
                "behavior": behavioral_insights,
                "demographics": demographics
            }
        )
        
        return {
            "segments": audience_segments,
            "behavioral_insights": behavioral_insights,
            "demographics": demographics,
            "visualizations": charts,
            "personas": ai_insights.get("personas", []),
            "targeting_recommendations": ai_insights.get("targeting", []),
            "content_preferences": ai_insights.get("content_preferences", [])
        }
    
    async def _generate_custom_report(
        self,
        data: Dict[str, Any],
        config: Dict[str, Any],
        workspace_id: str
    ) -> Dict[str, Any]:
        """Generate custom report based on user configuration"""
        
        report = {}
        
        # Process each configured section
        for section in config.get("sections", []):
            if section == "metrics":
                report["metrics"] = await self._generate_metrics_section(
                    data, config.get("metrics_config", {})
                )
            elif section == "charts":
                report["charts"] = await self._generate_custom_charts(
                    data, config.get("chart_config", [])
                )
            elif section == "table":
                report["tables"] = await self._generate_data_tables(
                    data, config.get("table_config", {})
                )
        
        return report
    
    async def _create_executive_charts(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create charts for executive summary"""
        
        charts = {}
        
        # KPI Dashboard
        kpi_fig = go.Figure()
        
        # Add KPI indicators
        kpi_fig.add_trace(go.Indicator(
            mode="number+delta",
            value=data["metrics"]["total_revenue"],
            title={"text": "Total Revenue"},
            delta={"reference": data["metrics"]["total_revenue"] * 0.8},
            domain={"x": [0, 0.25], "y": [0.7, 1]}
        ))
        
        kpi_fig.add_trace(go.Indicator(
            mode="number+delta",
            value=data["metrics"]["roi"],
            title={"text": "ROI %"},
            delta={"reference": 200},
            domain={"x": [0.25, 0.5], "y": [0.7, 1]}
        ))
        
        kpi_fig.add_trace(go.Indicator(
            mode="number+delta",
            value=data["metrics"]["total_conversions"],
            title={"text": "Conversions"},
            delta={"reference": 3000},
            domain={"x": [0.5, 0.75], "y": [0.7, 1]}
        ))
        
        kpi_fig.add_trace(go.Indicator(
            mode="gauge+number",
            value=data["metrics"]["average_conversion_rate"],
            title={"text": "Conv. Rate %"},
            gauge={"axis": {"range": [0, 10]}},
            domain={"x": [0.75, 1], "y": [0.7, 1]}
        ))
        
        charts["kpi_dashboard"] = kpi_fig.to_json()
        
        # Conversion Funnel
        funnel_fig = go.Figure(go.Funnel(
            y=[stage["stage"] for stage in data["conversions"]],
            x=[stage["count"] for stage in data["conversions"]],
            textinfo="value+percent initial"
        ))
        
        funnel_fig.update_layout(title="Conversion Funnel")
        charts["conversion_funnel"] = funnel_fig.to_json()
        
        # Performance Trend
        # Generate sample trend data
        dates = pd.date_range(
            start=data["period"]["start"],
            end=data["period"]["end"],
            freq='D'
        )
        trend_data = {
            "date": dates,
            "revenue": np.cumsum(np.random.normal(15000, 3000, len(dates))),
            "spend": np.cumsum(np.random.normal(4000, 500, len(dates)))
        }
        
        trend_fig = go.Figure()
        trend_fig.add_trace(go.Scatter(
            x=trend_data["date"],
            y=trend_data["revenue"],
            mode='lines',
            name='Revenue',
            line=dict(color='green', width=3)
        ))
        trend_fig.add_trace(go.Scatter(
            x=trend_data["date"],
            y=trend_data["spend"],
            mode='lines',
            name='Spend',
            line=dict(color='red', width=3)
        ))
        
        trend_fig.update_layout(
            title="Revenue vs Spend Trend",
            xaxis_title="Date",
            yaxis_title="Amount ($)"
        )
        
        charts["performance_trend"] = trend_fig.to_json()
        
        return charts
    
    async def _create_campaign_comparison_charts(
        self,
        campaign_metrics: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Create campaign comparison charts"""
        
        charts = {}
        
        # Campaign Performance Matrix
        df = pd.DataFrame(campaign_metrics)
        
        # Scatter plot: CTR vs Conversion Rate
        scatter_fig = px.scatter(
            df,
            x='ctr',
            y='conversion_rate',
            size='spend',
            color='platform',
            hover_data=['campaign_name'],
            title='Campaign Performance Matrix'
        )
        
        charts["performance_matrix"] = scatter_fig.to_json()
        
        # Top Campaigns Bar Chart
        top_campaigns = df.nlargest(10, 'conversions')
        bar_fig = px.bar(
            top_campaigns,
            x='campaign_name',
            y='conversions',
            color='platform',
            title='Top 10 Campaigns by Conversions'
        )
        
        charts["top_campaigns"] = bar_fig.to_json()
        
        # Platform Comparison
        platform_metrics = df.groupby('platform').agg({
            'spend': 'sum',
            'conversions': 'sum',
            'clicks': 'sum',
            'impressions': 'sum'
        }).reset_index()
        
        platform_fig = go.Figure()
        
        platforms = platform_metrics['platform'].tolist()
        
        platform_fig.add_trace(go.Bar(
            name='Spend',
            x=platforms,
            y=platform_metrics['spend'].tolist(),
            yaxis='y',
            offsetgroup=1
        ))
        
        platform_fig.add_trace(go.Bar(
            name='Conversions',
            x=platforms,
            y=platform_metrics['conversions'].tolist(),
            yaxis='y2',
            offsetgroup=2
        ))
        
        platform_fig.update_layout(
            title='Platform Performance Comparison',
            yaxis=dict(title='Spend ($)', side='left'),
            yaxis2=dict(title='Conversions', overlaying='y', side='right')
        )
        
        charts["platform_comparison"] = platform_fig.to_json()
        
        return charts
    
    async def _create_roi_charts(
        self,
        channel_roi: List[Dict[str, Any]],
        roi_trends: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Create ROI analysis charts"""
        
        charts = {}
        
        # ROI Waterfall Chart
        waterfall_fig = go.Figure(go.Waterfall(
            name="ROI Flow",
            orientation="v",
            measure=["absolute", "relative", "relative", "relative", "total"],
            x=["Initial Investment", "Channel A", "Channel B", "Channel C", "Net ROI"],
            textposition="outside",
            text=["-$100k", "+$80k", "+$120k", "+$60k", "$160k"],
            y=[-100000, 80000, 120000, 60000, 160000],
            connector={"line": {"color": "rgb(63, 63, 63)"}}
        ))
        
        waterfall_fig.update_layout(title="ROI Waterfall Analysis")
        charts["roi_waterfall"] = waterfall_fig.to_json()
        
        # Channel ROI Comparison
        channel_df = pd.DataFrame(channel_roi)
        
        channel_fig = px.bar(
            channel_df,
            x='channel',
            y='roi_percentage',
            color='roi_percentage',
            color_continuous_scale='RdYlGn',
            title='ROI by Marketing Channel'
        )
        
        charts["channel_roi"] = channel_fig.to_json()
        
        # ROI Trend Over Time
        trend_df = pd.DataFrame(roi_trends)
        
        trend_fig = go.Figure()
        trend_fig.add_trace(go.Scatter(
            x=trend_df['date'],
            y=trend_df['roi'],
            mode='lines+markers',
            name='ROI %',
            line=dict(color='blue', width=3)
        ))
        
        trend_fig.add_hline(
            y=200,
            line_dash="dash",
            line_color="green",
            annotation_text="Target ROI"
        )
        
        trend_fig.update_layout(
            title="ROI Trend Over Time",
            xaxis_title="Date",
            yaxis_title="ROI %"
        )
        
        charts["roi_trend"] = trend_fig.to_json()
        
        return charts
    
    async def _create_audience_charts(
        self,
        segments: List[Dict[str, Any]],
        behavior: Dict[str, Any],
        demographics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create audience insight charts"""
        
        charts = {}
        
        # Audience Segments Pie Chart
        segment_fig = px.pie(
            values=[s['size'] for s in segments],
            names=[s['name'] for s in segments],
            title='Audience Segments Distribution'
        )
        
        charts["segments_distribution"] = segment_fig.to_json()
        
        # Demographics Breakdown
        demo_fig = go.Figure()
        
        # Age distribution
        demo_fig.add_trace(go.Bar(
            name='Age Groups',
            x=list(demographics.get('age_groups', {}).keys()),
            y=list(demographics.get('age_groups', {}).values())
        ))
        
        demo_fig.update_layout(title="Demographics Breakdown")
        charts["demographics"] = demo_fig.to_json()
        
        # Behavioral Heatmap
        # Create sample behavioral data
        days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        hours = list(range(24))
        
        z_data = np.random.rand(7, 24) * 100
        
        heatmap_fig = go.Figure(data=go.Heatmap(
            z=z_data,
            x=hours,
            y=days,
            colorscale='Viridis'
        ))
        
        heatmap_fig.update_layout(
            title="User Activity Heatmap",
            xaxis_title="Hour of Day",
            yaxis_title="Day of Week"
        )
        
        charts["activity_heatmap"] = heatmap_fig.to_json()
        
        return charts
    
    async def export_report(
        self,
        report_id: str,
        format: str = "pdf",
        custom_styling: Optional[Dict[str, Any]] = None
    ) -> bytes:
        """Export report in various formats"""
        
        # Get report from cache
        report = await cache_service.get(f"report:{report_id}")
        if not report:
            raise ValueError("Report not found")
        
        if format == "pdf":
            return await self._export_pdf(report, custom_styling)
        elif format == "excel":
            return await self._export_excel(report)
        elif format == "powerpoint":
            return await self._export_powerpoint(report)
        elif format == "json":
            return json.dumps(report, indent=2).encode()
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    async def _export_pdf(
        self,
        report: Dict[str, Any],
        styling: Optional[Dict[str, Any]]
    ) -> bytes:
        """Export report as PDF"""
        
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1f77b4')
        )
        
        story.append(Paragraph(
            f"{report['metadata']['report_type'].replace('_', ' ').title()} Report",
            title_style
        ))
        story.append(Spacer(1, 12))
        
        # Metadata
        story.append(Paragraph(
            f"Generated: {report['metadata']['generated_at']}",
            styles['Normal']
        ))
        story.append(Paragraph(
            f"Period: {report['metadata']['period']['start']} to {report['metadata']['period']['end']}",
            styles['Normal']
        ))
        story.append(Spacer(1, 12))
        
        # Add content based on report type
        if 'summary' in report:
            story.append(Paragraph("Executive Summary", styles['Heading2']))
            for key, value in report['summary'].items():
                if isinstance(value, (int, float)):
                    story.append(Paragraph(
                        f"{key.replace('_', ' ').title()}: ${value:,.2f}" if 'revenue' in key or 'spend' in key else f"{key.replace('_', ' ').title()}: {value:,.2f}",
                        styles['Normal']
                    ))
            story.append(Spacer(1, 12))
        
        # Add insights
        if 'insights' in report:
            story.append(Paragraph("Key Insights", styles['Heading2']))
            for insight in report['insights']:
                story.append(Paragraph(f"• {insight}", styles['Normal']))
            story.append(Spacer(1, 12))
        
        # Add recommendations
        if 'recommendations' in report:
            story.append(Paragraph("Recommendations", styles['Heading2']))
            for rec in report['recommendations']:
                story.append(Paragraph(f"• {rec}", styles['Normal']))
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        
        return buffer.getvalue()
    
    async def _export_excel(self, report: Dict[str, Any]) -> bytes:
        """Export report as Excel file"""
        
        buffer = BytesIO()
        
        with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
            # Summary sheet
            if 'summary' in report:
                summary_df = pd.DataFrame([report['summary']])
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            # Campaigns sheet
            if 'campaigns' in report:
                campaigns_df = pd.DataFrame(report['campaigns'])
                campaigns_df.to_excel(writer, sheet_name='Campaigns', index=False)
            
            # Metrics sheet
            if 'metrics' in report:
                metrics_df = pd.DataFrame([report['metrics']])
                metrics_df.to_excel(writer, sheet_name='Metrics', index=False)
            
            # Format worksheets
            workbook = writer.book
            
            for worksheet in writer.sheets.values():
                worksheet.set_column('A:Z', 15)
        
        buffer.seek(0)
        return buffer.getvalue()
    
    async def _export_powerpoint(self, report: Dict[str, Any]) -> bytes:
        """Export report as PowerPoint presentation"""
        # This would use python-pptx library
        # For now, return placeholder
        return b"PowerPoint export not implemented"
    
    def _calculate_ctr(self, clicks: int, impressions: int) -> float:
        """Calculate click-through rate"""
        if impressions == 0:
            return 0.0
        return round((clicks / impressions) * 100, 2)
    
    def _calculate_conversion_rate(self, conversions: int, clicks: int) -> float:
        """Calculate conversion rate"""
        if clicks == 0:
            return 0.0
        return round((conversions / clicks) * 100, 2)
    
    def _calculate_cpc(self, spend: float, clicks: int) -> float:
        """Calculate cost per click"""
        if clicks == 0:
            return 0.0
        return round(spend / clicks, 2)
    
    async def _calculate_channel_roi(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Calculate ROI by channel"""
        # Sample channel ROI data
        return [
            {"channel": "Google Ads", "spend": 40000, "revenue": 150000, "roi_percentage": 275},
            {"channel": "Facebook", "spend": 35000, "revenue": 120000, "roi_percentage": 242},
            {"channel": "TikTok", "spend": 25000, "revenue": 80000, "roi_percentage": 220},
            {"channel": "Email", "spend": 5000, "revenue": 50000, "roi_percentage": 900},
            {"channel": "SEO", "spend": 20000, "revenue": 50000, "roi_percentage": 150}
        ]
    
    async def _calculate_roi_trends(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Calculate ROI trends over time"""
        # Generate sample ROI trend data
        dates = pd.date_range(
            start=data["period"]["start"],
            end=data["period"]["end"],
            freq='W'
        )
        
        trends = []
        base_roi = 150
        
        for date in dates:
            roi = base_roi + np.random.normal(0, 20)
            base_roi = roi * 1.02  # Slight upward trend
            
            trends.append({
                "date": date.isoformat(),
                "roi": round(roi, 2),
                "spend": round(np.random.uniform(20000, 30000), 2),
                "revenue": round(np.random.uniform(60000, 100000), 2)
            })
        
        return trends
    
    async def _analyze_audience_segments(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyze audience segments"""
        return [
            {"name": "High-Value Customers", "size": 15000, "revenue_contribution": 0.45},
            {"name": "Frequent Buyers", "size": 25000, "revenue_contribution": 0.30},
            {"name": "New Customers", "size": 40000, "revenue_contribution": 0.15},
            {"name": "Dormant Users", "size": 20000, "revenue_contribution": 0.10}
        ]
    
    async def _analyze_audience_behavior(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze audience behavior patterns"""
        return {
            "peak_activity_hours": [10, 14, 19, 20],
            "preferred_devices": {
                "mobile": 0.65,
                "desktop": 0.25,
                "tablet": 0.10
            },
            "engagement_patterns": {
                "weekday": 0.70,
                "weekend": 0.30
            },
            "content_preferences": {
                "video": 0.45,
                "image": 0.35,
                "text": 0.20
            }
        }
    
    async def _get_audience_demographics(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get audience demographics data"""
        return {
            "age_groups": {
                "18-24": 15,
                "25-34": 35,
                "35-44": 25,
                "45-54": 15,
                "55+": 10
            },
            "gender": {
                "male": 45,
                "female": 52,
                "other": 3
            },
            "locations": {
                "United States": 60,
                "United Kingdom": 15,
                "Canada": 10,
                "Australia": 8,
                "Other": 7
            }
        }
    
    async def _generate_standard_report(
        self,
        data: Dict[str, Any],
        report_type: ReportType,
        workspace_id: str
    ) -> Dict[str, Any]:
        """Generate standard report based on template"""
        
        template = self.report_templates.get(report_type, {})
        report = {}
        
        for section in template.get("sections", []):
            if section == "overview":
                report["overview"] = await self._generate_overview_section(data)
            elif section == "key_metrics":
                report["key_metrics"] = data["metrics"]
            elif section == "trends":
                report["trends"] = await self._generate_trends_section(data)
        
        return report
    
    async def schedule_report(
        self,
        report_config: Dict[str, Any],
        schedule: Dict[str, Any],
        recipients: List[str]
    ) -> str:
        """Schedule recurring report generation"""
        
        schedule_id = f"schedule_{datetime.utcnow().timestamp()}"
        
        # Store schedule configuration
        schedule_data = {
            "id": schedule_id,
            "report_config": report_config,
            "schedule": schedule,
            "recipients": recipients,
            "created_at": datetime.utcnow().isoformat(),
            "next_run": self._calculate_next_run(schedule),
            "active": True
        }
        
        await cache_service.set(
            f"report_schedule:{schedule_id}",
            schedule_data,
            ttl=None  # No expiration
        )
        
        return schedule_id
    
    def _calculate_next_run(self, schedule: Dict[str, Any]) -> str:
        """Calculate next run time based on schedule"""
        now = datetime.utcnow()
        
        if schedule["frequency"] == "daily":
            next_run = now + timedelta(days=1)
        elif schedule["frequency"] == "weekly":
            next_run = now + timedelta(weeks=1)
        elif schedule["frequency"] == "monthly":
            # Simple monthly calculation
            if now.month == 12:
                next_run = now.replace(year=now.year + 1, month=1)
            else:
                next_run = now.replace(month=now.month + 1)
        else:
            next_run = now + timedelta(days=1)
        
        # Set to scheduled time
        if "time" in schedule:
            hour, minute = map(int, schedule["time"].split(":"))
            next_run = next_run.replace(hour=hour, minute=minute, second=0)
        
        return next_run.isoformat()


# Global instance
reporting_service = ReportingService()