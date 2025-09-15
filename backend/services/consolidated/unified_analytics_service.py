"""Unified Analytics Service - Replaces all 10 analytics agents.

This single service handles ALL analytics needs (performance, attribution, ROI,
predictions, etc.) through modular analyzers instead of separate agents.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from enum import Enum
import asyncio

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression


class AnalysisType(str, Enum):
    """Types of analysis available."""
    PERFORMANCE = "performance"
    ATTRIBUTION = "attribution"
    ROI = "roi"
    PREDICTION = "prediction"
    CONVERSION = "conversion"
    REVENUE = "revenue"
    COMPETITIVE = "competitive"
    SENTIMENT = "sentiment"
    COHORT = "cohort"
    FUNNEL = "funnel"


class MetricType(str, Enum):
    """Standard metrics across platforms."""
    # Engagement Metrics
    IMPRESSIONS = "impressions"
    CLICKS = "clicks"
    CTR = "ctr"
    ENGAGEMENT_RATE = "engagement_rate"

    # Cost Metrics
    SPEND = "spend"
    CPC = "cpc"
    CPM = "cpm"
    CPA = "cpa"

    # Conversion Metrics
    CONVERSIONS = "conversions"
    CONVERSION_RATE = "conversion_rate"
    COST_PER_CONVERSION = "cost_per_conversion"

    # Revenue Metrics
    REVENUE = "revenue"
    ROI = "roi"
    ROAS = "roas"
    LTV = "ltv"

    # Legal Specific
    LEADS = "leads"
    QUALIFIED_LEADS = "qualified_leads"
    CONSULTATIONS = "consultations"
    RETAINED_CLIENTS = "retained_clients"
    CASE_VALUE = "case_value"


class UnifiedAnalyticsService:
    """
    All analytics and reporting in one service.
    Replaces: PerformanceAnalystAgent, MarketingAnalystAgent, AttributionAnalystAgent,
    ConversionTrackerAgent, RevenueImpactCalculator, PredictiveAnalyticsDashboard,
    LegalDataAnalysisEngine, CaseValuePredictionAI, ROIMaximizerAgent, etc.
    """

    def __init__(self):
        # Initialize analysis modules
        self.analyzers = {
            AnalysisType.PERFORMANCE: self._analyze_performance,
            AnalysisType.ATTRIBUTION: self._analyze_attribution,
            AnalysisType.ROI: self._analyze_roi,
            AnalysisType.PREDICTION: self._analyze_prediction,
            AnalysisType.CONVERSION: self._analyze_conversion,
            AnalysisType.REVENUE: self._analyze_revenue,
            AnalysisType.COMPETITIVE: self._analyze_competitive,
            AnalysisType.SENTIMENT: self._analyze_sentiment,
            AnalysisType.COHORT: self._analyze_cohort,
            AnalysisType.FUNNEL: self._analyze_funnel
        }

        # Metric definitions and calculations
        self.metric_calculations = {
            MetricType.CTR: lambda d: (d['clicks'] / d['impressions']) * 100 if d['impressions'] > 0 else 0,
            MetricType.CPC: lambda d: d['spend'] / d['clicks'] if d['clicks'] > 0 else 0,
            MetricType.CPM: lambda d: (d['spend'] / d['impressions']) * 1000 if d['impressions'] > 0 else 0,
            MetricType.CPA: lambda d: d['spend'] / d['conversions'] if d['conversions'] > 0 else 0,
            MetricType.CONVERSION_RATE: lambda d: (d['conversions'] / d['clicks']) * 100 if d['clicks'] > 0 else 0,
            MetricType.ROI: lambda d: ((d['revenue'] - d['spend']) / d['spend']) * 100 if d['spend'] > 0 else 0,
            MetricType.ROAS: lambda d: d['revenue'] / d['spend'] if d['spend'] > 0 else 0
        }

        # Performance benchmarks by industry
        self.benchmarks = {
            'legal': {
                MetricType.CTR: 3.5,  # Legal industry average CTR
                MetricType.CONVERSION_RATE: 4.5,
                MetricType.CPC: 50.0,  # Average CPC for legal keywords
                MetricType.CPA: 200.0
            },
            'general': {
                MetricType.CTR: 2.0,
                MetricType.CONVERSION_RATE: 2.5,
                MetricType.CPC: 2.5,
                MetricType.CPA: 50.0
            }
        }

        # ML models for predictions
        self.prediction_models = {
            'revenue': None,  # Will be trained on demand
            'conversion': None,
            'ltv': None
        }

    async def analyze(
        self,
        client_id: str,
        analysis_type: AnalysisType,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Universal analytics method for any type of analysis.

        Args:
            client_id: The client/law firm ID
            analysis_type: Type of analysis to perform
            params: Analysis parameters (date range, metrics, etc.)

        Returns:
            Analysis results with insights and recommendations
        """
        params = params or {}

        # 1. Gather data from all sources
        data = await self._gather_data(
            client_id,
            params.get('date_range', self._default_date_range()),
            params.get('platforms', 'all'),
            params.get('campaigns')
        )

        # 2. Run specified analysis
        analyzer = self.analyzers.get(analysis_type)
        if not analyzer:
            raise ValueError(f"Analysis type {analysis_type} not supported")

        results = await analyzer(data, params)

        # 3. Generate insights
        insights = self._generate_insights(analysis_type, results, data)

        # 4. Generate recommendations
        recommendations = self._generate_recommendations(
            analysis_type,
            results,
            insights,
            client_id
        )

        # 5. Compare to benchmarks
        benchmark_comparison = self._compare_to_benchmarks(results, 'legal')

        # 6. Store analysis results
        await self._store_analysis(
            client_id,
            analysis_type,
            results,
            insights,
            recommendations
        )

        return {
            'analysis_type': analysis_type,
            'date_range': params.get('date_range', self._default_date_range()),
            'results': results,
            'insights': insights,
            'recommendations': recommendations,
            'benchmark_comparison': benchmark_comparison,
            'generated_at': datetime.utcnow().isoformat()
        }

    async def get_dashboard_metrics(
        self,
        client_id: str,
        date_range: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Get comprehensive dashboard metrics for client.

        Args:
            client_id: The client/law firm ID
            date_range: Optional date range

        Returns:
            Dashboard metrics and KPIs
        """
        date_range = date_range or self._default_date_range()

        # Gather all metrics in parallel
        tasks = [
            self._get_platform_metrics(client_id, date_range),
            self._get_conversion_metrics(client_id, date_range),
            self._get_revenue_metrics(client_id, date_range),
            self._get_lead_metrics(client_id, date_range)
        ]

        results = await asyncio.gather(*tasks)

        return {
            'platform_metrics': results[0],
            'conversion_metrics': results[1],
            'revenue_metrics': results[2],
            'lead_metrics': results[3],
            'summary': self._calculate_summary_kpis(results)
        }

    async def _analyze_performance(
        self,
        data: pd.DataFrame,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze campaign performance metrics."""
        results = {}

        # Calculate key performance metrics
        for metric in [MetricType.CTR, MetricType.CPC, MetricType.CPA, MetricType.ROAS]:
            results[metric] = self.metric_calculations[metric](data.sum())

        # Performance by platform
        if 'platform' in data.columns:
            platform_performance = {}
            for platform in data['platform'].unique():
                platform_data = data[data['platform'] == platform]
                platform_performance[platform] = {
                    'spend': platform_data['spend'].sum(),
                    'conversions': platform_data['conversions'].sum(),
                    'roi': self.metric_calculations[MetricType.ROI](platform_data.sum())
                }
            results['by_platform'] = platform_performance

        # Performance trends
        if len(data) > 1:
            results['trends'] = {
                'spend_trend': self._calculate_trend(data['spend']),
                'conversion_trend': self._calculate_trend(data['conversions']),
                'cpa_trend': self._calculate_trend(data['spend'] / data['conversions'])
            }

        # Top performing campaigns
        if 'campaign_name' in data.columns:
            top_campaigns = data.nlargest(5, 'conversions')[
                ['campaign_name', 'conversions', 'spend', 'roi']
            ].to_dict('records')
            results['top_campaigns'] = top_campaigns

        return results

    async def _analyze_attribution(
        self,
        data: pd.DataFrame,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze conversion attribution across touchpoints."""
        attribution_model = params.get('model', 'last_click')

        results = {
            'model': attribution_model,
            'touchpoints': {},
            'conversion_paths': []
        }

        if attribution_model == 'last_click':
            # Last click attribution
            last_touch_conversions = data.groupby('last_touchpoint')['conversions'].sum()
            results['touchpoints'] = last_touch_conversions.to_dict()

        elif attribution_model == 'first_click':
            # First click attribution
            first_touch_conversions = data.groupby('first_touchpoint')['conversions'].sum()
            results['touchpoints'] = first_touch_conversions.to_dict()

        elif attribution_model == 'linear':
            # Linear attribution - equal credit to all touchpoints
            # Implementation depends on touchpoint data structure
            pass

        elif attribution_model == 'time_decay':
            # Time decay attribution - more credit to recent touchpoints
            # Implementation depends on touchpoint timestamps
            pass

        # Common conversion paths
        if 'conversion_path' in data.columns:
            path_counts = data['conversion_path'].value_counts().head(10)
            results['conversion_paths'] = [
                {'path': path, 'count': count}
                for path, count in path_counts.items()
            ]

        return results

    async def _analyze_roi(
        self,
        data: pd.DataFrame,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze return on investment."""
        results = {}

        # Overall ROI
        total_spend = data['spend'].sum()
        total_revenue = data['revenue'].sum()
        results['overall_roi'] = ((total_revenue - total_spend) / total_spend * 100) if total_spend > 0 else 0
        results['overall_roas'] = total_revenue / total_spend if total_spend > 0 else 0

        # ROI by time period
        if 'date' in data.columns:
            roi_by_period = []
            for date in data['date'].unique():
                period_data = data[data['date'] == date]
                period_spend = period_data['spend'].sum()
                period_revenue = period_data['revenue'].sum()
                roi_by_period.append({
                    'date': date,
                    'roi': ((period_revenue - period_spend) / period_spend * 100) if period_spend > 0 else 0
                })
            results['roi_trend'] = roi_by_period

        # ROI by channel/platform
        if 'platform' in data.columns:
            roi_by_platform = {}
            for platform in data['platform'].unique():
                platform_data = data[data['platform'] == platform]
                platform_spend = platform_data['spend'].sum()
                platform_revenue = platform_data['revenue'].sum()
                roi_by_platform[platform] = {
                    'spend': platform_spend,
                    'revenue': platform_revenue,
                    'roi': ((platform_revenue - platform_spend) / platform_spend * 100) if platform_spend > 0 else 0,
                    'roas': platform_revenue / platform_spend if platform_spend > 0 else 0
                }
            results['roi_by_platform'] = roi_by_platform

        # Profitability analysis
        results['profit'] = total_revenue - total_spend
        results['profit_margin'] = (results['profit'] / total_revenue * 100) if total_revenue > 0 else 0

        return results

    async def _analyze_prediction(
        self,
        data: pd.DataFrame,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate predictions using ML models."""
        prediction_type = params.get('prediction_type', 'revenue')
        horizon = params.get('horizon_days', 30)

        results = {
            'prediction_type': prediction_type,
            'horizon_days': horizon,
            'predictions': []
        }

        if prediction_type == 'revenue':
            # Revenue prediction
            model = self._get_or_train_model('revenue', data)

            # Prepare features for prediction
            future_features = self._prepare_future_features(data, horizon)

            # Generate predictions
            predictions = model.predict(future_features)

            results['predictions'] = [
                {
                    'date': (datetime.now() + timedelta(days=i)).isoformat(),
                    'predicted_revenue': float(pred),
                    'confidence_interval': self._calculate_confidence_interval(pred)
                }
                for i, pred in enumerate(predictions)
            ]

        elif prediction_type == 'conversions':
            # Conversion prediction
            model = self._get_or_train_model('conversion', data)
            future_features = self._prepare_future_features(data, horizon)
            predictions = model.predict(future_features)

            results['predictions'] = [
                {
                    'date': (datetime.now() + timedelta(days=i)).isoformat(),
                    'predicted_conversions': int(pred),
                    'confidence': self._calculate_prediction_confidence(pred, data)
                }
                for i, pred in enumerate(predictions)
            ]

        # Model accuracy metrics
        if hasattr(model, 'score'):
            results['model_accuracy'] = model.score(
                data[['spend', 'impressions', 'clicks']],
                data[prediction_type]
            )

        return results

    def _get_or_train_model(
        self,
        model_type: str,
        data: pd.DataFrame
    ):
        """Get existing model or train new one."""
        if self.prediction_models[model_type] is None:
            # Train new model
            features = ['spend', 'impressions', 'clicks', 'day_of_week', 'month']
            target = model_type

            # Prepare features
            X = data[features].fillna(0)
            y = data[target].fillna(0)

            # Train model
            model = RandomForestRegressor(n_estimators=100, random_state=42)
            model.fit(X, y)

            self.prediction_models[model_type] = model

        return self.prediction_models[model_type]

    def _generate_insights(
        self,
        analysis_type: AnalysisType,
        results: Dict[str, Any],
        data: pd.DataFrame
    ) -> List[str]:
        """Generate human-readable insights from analysis."""
        insights = []

        if analysis_type == AnalysisType.PERFORMANCE:
            # Performance insights
            if results.get('ctr', 0) < self.benchmarks['legal'][MetricType.CTR]:
                insights.append(
                    f"CTR ({results['ctr']:.2f}%) is below industry average "
                    f"({self.benchmarks['legal'][MetricType.CTR]}%). "
                    "Consider improving ad copy and targeting."
                )

            if 'trends' in results:
                if results['trends']['spend_trend'] > 0.1:
                    insights.append("Spend is increasing significantly. Monitor ROI closely.")
                if results['trends']['conversion_trend'] < -0.1:
                    insights.append("Conversions are declining. Review targeting and landing pages.")

        elif analysis_type == AnalysisType.ROI:
            # ROI insights
            if results['overall_roi'] < 100:
                insights.append(
                    f"Overall ROI ({results['overall_roi']:.1f}%) is below break-even. "
                    "Immediate optimization required."
                )

            if 'roi_by_platform' in results:
                best_platform = max(
                    results['roi_by_platform'].items(),
                    key=lambda x: x[1]['roi']
                )
                insights.append(
                    f"{best_platform[0]} has the best ROI ({best_platform[1]['roi']:.1f}%). "
                    "Consider reallocating budget to this platform."
                )

        return insights

    def _generate_recommendations(
        self,
        analysis_type: AnalysisType,
        results: Dict[str, Any],
        insights: List[str],
        client_id: str
    ) -> List[Dict[str, Any]]:
        """Generate actionable recommendations."""
        recommendations = []

        if analysis_type == AnalysisType.PERFORMANCE:
            if results.get('cpa', 0) > self.benchmarks['legal'][MetricType.CPA]:
                recommendations.append({
                    'priority': 'high',
                    'action': 'Reduce CPA',
                    'details': 'Your cost per acquisition is above industry average. '
                              'Implement negative keywords, refine targeting, '
                              'and test new ad copy.',
                    'expected_impact': 'Reduce CPA by 20-30%'
                })

        elif analysis_type == AnalysisType.ROI:
            if results['overall_roas'] < 3:
                recommendations.append({
                    'priority': 'critical',
                    'action': 'Improve ROAS',
                    'details': 'Return on ad spend is below target. '
                              'Pause underperforming campaigns, '
                              'focus on high-converting keywords, '
                              'and improve landing page conversion rates.',
                    'expected_impact': 'Increase ROAS to 3:1 or higher'
                })

        return recommendations

    def _compare_to_benchmarks(
        self,
        results: Dict[str, Any],
        industry: str = 'legal'
    ) -> Dict[str, Any]:
        """Compare results to industry benchmarks."""
        comparison = {}
        industry_benchmarks = self.benchmarks.get(industry, self.benchmarks['general'])

        for metric, benchmark_value in industry_benchmarks.items():
            if metric.value in results:
                actual_value = results[metric.value]
                comparison[metric.value] = {
                    'actual': actual_value,
                    'benchmark': benchmark_value,
                    'difference': actual_value - benchmark_value,
                    'percentage_diff': ((actual_value - benchmark_value) / benchmark_value * 100) if benchmark_value > 0 else 0,
                    'status': 'above' if actual_value > benchmark_value else 'below'
                }

        return comparison

    def _calculate_trend(self, series: pd.Series) -> float:
        """Calculate trend coefficient."""
        if len(series) < 2:
            return 0.0

        X = np.arange(len(series)).reshape(-1, 1)
        y = series.values

        model = LinearRegression()
        model.fit(X, y)

        return float(model.coef_[0])

    def _default_date_range(self) -> Dict[str, str]:
        """Get default date range (last 30 days)."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)

        return {
            'start': start_date.isoformat(),
            'end': end_date.isoformat()
        }

    # Data gathering methods
    async def _gather_data(
        self,
        client_id: str,
        date_range: Dict[str, str],
        platforms: str,
        campaigns: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """Gather data from all sources."""
        # Implementation depends on your data sources
        pass

    async def _store_analysis(
        self,
        client_id: str,
        analysis_type: AnalysisType,
        results: Dict[str, Any],
        insights: List[str],
        recommendations: List[Dict[str, Any]]
    ):
        """Store analysis results in database."""
        # Implementation depends on your database
        pass