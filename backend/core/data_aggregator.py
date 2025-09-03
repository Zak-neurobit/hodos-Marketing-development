"""Data Aggregation System for HODOS Marketing Analytics.

Provides time-series data processing, anomaly detection, trend analysis,
and export capabilities for marketing analytics.
"""

import csv
import io
import json
from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np
import pandas as pd
from pydantic import BaseModel
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from sqlalchemy.ext.asyncio import AsyncSession

from core.cache import cache


class TimeSeriesPoint(BaseModel):
    """Time series data point."""

    timestamp: datetime
    value: float
    metadata: dict[str, Any] = {}


class TrendAnalysis(BaseModel):
    """Trend analysis results."""

    trend_direction: str  # 'increasing', 'decreasing', 'stable'
    trend_strength: float  # 0.0 to 1.0
    seasonal_pattern: bool
    volatility: float
    confidence_score: float


class AnomalyDetection(BaseModel):
    """Anomaly detection result."""

    timestamp: datetime
    value: float
    expected_value: float
    anomaly_score: float
    severity: str  # 'low', 'medium', 'high'
    type: str  # 'spike', 'drop', 'shift'


class HeatmapData(BaseModel):
    """Activity heatmap data structure."""

    time_periods: list[str]
    metrics: list[dict[str, Any]]
    intensity_matrix: list[list[float]]
    peak_hours: list[str]
    recommendations: list[str]


class DataAggregator:
    """Advanced data aggregation and analysis system."""

    def __init__(self):
        self.cache_ttl = 600  # 10 minutes default cache
        self.anomaly_threshold = 2.0  # Standard deviations for anomaly detection
        self.trend_window = 30  # Days for trend analysis

        # Time constants
        self.BUSINESS_HOUR_START = 9
        self.BUSINESS_HOUR_END = 17
        self.EVENING_HOUR_START = 19
        self.EVENING_HOUR_END = 22
        self.MIN_DATA_POINTS = 7
        self.HOURS_PER_DAY = 24

    async def get_hourly_trends(
        self,
        campaign_id: str,
        start_date: datetime,
        end_date: datetime,
        db: AsyncSession,  # noqa: ARG002
    ) -> list[dict[str, Any]]:
        """Get hourly trends for campaign metrics."""
        cache_key = f"hourly_trends:{campaign_id}:{start_date.date()}:{end_date.date()}"

        async def compute_trends():
            # Simulate hourly data - in production, query from database
            hourly_data = []
            current_time = start_date.replace(minute=0, second=0, microsecond=0)

            while current_time <= end_date:
                # Simulate realistic hourly patterns
                hour = current_time.hour
                base_impressions = 1000

                # Higher activity during business hours
                if 9 <= hour <= 17:
                    multiplier = 1.5
                elif 19 <= hour <= 22:
                    multiplier = 1.2
                else:
                    multiplier = 0.6

                # Add some randomness
                import random

                impressions = int(
                    base_impressions * multiplier * (1 + random.uniform(-0.3, 0.3)),
                )
                clicks = int(impressions * 0.05 * (1 + random.uniform(-0.2, 0.2)))
                conversions = int(clicks * 0.08 * (1 + random.uniform(-0.4, 0.4)))

                hourly_data.append(
                    {
                        "timestamp": current_time.isoformat(),
                        "hour": hour,
                        "impressions": impressions,
                        "clicks": clicks,
                        "conversions": conversions,
                        "ctr": round(clicks / impressions * 100, 2)
                        if impressions > 0
                        else 0,
                    },
                )

                current_time += timedelta(hours=1)

            return hourly_data

        return await cache.get_or_set(
            cache_key,
            compute_trends,
            ttl=self.cache_ttl,
        )

    async def analyze_time_series(
        self,
        data_points: list[TimeSeriesPoint],
        metric_name: str,
    ) -> TrendAnalysis:
        """Analyze time series data for trends and patterns."""
        if len(data_points) < 7:  # Need at least a week of data
            return TrendAnalysis(
                trend_direction="stable",
                trend_strength=0.0,
                seasonal_pattern=False,
                volatility=0.0,
                confidence_score=0.0,
            )

        # Convert to pandas for easier analysis
        df = pd.DataFrame(
            [{"timestamp": p.timestamp, "value": p.value} for p in data_points],
        )
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.set_index("timestamp").sort_index()

        # Calculate moving averages
        df["ma_7"] = df["value"].rolling(window=min(7, len(df))).mean()
        df["ma_14"] = df["value"].rolling(window=min(14, len(df))).mean()

        # Determine trend direction
        recent_avg = df["value"].tail(7).mean()
        older_avg = df["value"].head(7).mean()

        if recent_avg > older_avg * 1.05:
            trend_direction = "increasing"
            trend_strength = min((recent_avg - older_avg) / older_avg, 1.0)
        elif recent_avg < older_avg * 0.95:
            trend_direction = "decreasing"
            trend_strength = min((older_avg - recent_avg) / older_avg, 1.0)
        else:
            trend_direction = "stable"
            trend_strength = 0.0

        # Calculate volatility
        volatility = (
            float(df["value"].std() / df["value"].mean())
            if df["value"].mean() > 0
            else 0.0
        )

        # Detect seasonal patterns (simplified)
        seasonal_pattern = False
        if len(df) >= 14:  # Need at least 2 weeks
            # Check for weekly patterns
            df["day_of_week"] = df.index.dayofweek
            daily_means = df.groupby("day_of_week")["value"].mean()
            cv = daily_means.std() / daily_means.mean()
            seasonal_pattern = cv > 0.2  # Coefficient of variation threshold

        # Calculate confidence score
        confidence_score = min(
            len(data_points) / 30.0,
            1.0,
        )  # More data = higher confidence

        return TrendAnalysis(
            trend_direction=trend_direction,
            trend_strength=round(trend_strength, 3),
            seasonal_pattern=seasonal_pattern,
            volatility=round(volatility, 3),
            confidence_score=round(confidence_score, 3),
        )

    async def detect_anomalies(
        self,
        data_points: list[TimeSeriesPoint],
        method: str = "statistical",
    ) -> list[AnomalyDetection]:
        """Detect anomalies in time series data."""
        if len(data_points) < 10:  # Need sufficient data for anomaly detection
            return []

        values = [p.value for p in data_points]
        timestamps = [p.timestamp for p in data_points]

        anomalies = []

        if method == "statistical":
            # Statistical method using z-score
            mean_val = np.mean(values)
            std_val = np.std(values)

            for _i, (timestamp, value) in enumerate(
                zip(timestamps, values, strict=False)
            ):
                if std_val > 0:
                    z_score = abs(value - mean_val) / std_val

                    if z_score > self.anomaly_threshold:
                        # Determine severity
                        if z_score > 3.0:
                            severity = "high"
                        elif z_score > 2.5:
                            severity = "medium"
                        else:
                            severity = "low"

                        # Determine type
                        anomaly_type = "spike" if value > mean_val else "drop"

                        anomalies.append(
                            AnomalyDetection(
                                timestamp=timestamp,
                                value=value,
                                expected_value=round(mean_val, 2),
                                anomaly_score=round(z_score, 2),
                                severity=severity,
                                type=anomaly_type,
                            ),
                        )

        elif method == "isolation_forest":
            # Machine learning method (simplified implementation)
            # In production, use sklearn.ensemble.IsolationForest
            np.array(values).reshape(-1, 1)
            median_val = np.median(values)

            # Simple isolation-like scoring
            for _i, (timestamp, value) in enumerate(
                zip(timestamps, values, strict=False)
            ):
                deviation = abs(value - median_val) / (np.std(values) + 1e-6)

                if deviation > 1.5:  # Threshold for isolation
                    severity = "high" if deviation > 2.5 else "medium"
                    anomaly_type = "spike" if value > median_val else "drop"

                    anomalies.append(
                        AnomalyDetection(
                            timestamp=timestamp,
                            value=value,
                            expected_value=round(median_val, 2),
                            anomaly_score=round(deviation, 2),
                            severity=severity,
                            type=anomaly_type,
                        ),
                    )

        # Sort by anomaly score (highest first)
        anomalies.sort(key=lambda x: x.anomaly_score, reverse=True)

        return anomalies[:10]  # Return top 10 anomalies

    async def generate_activity_heatmap(
        self,
        workspace_id: str,
        metric: str,
        period: str,
        db: AsyncSession,
    ) -> HeatmapData:
        """Generate activity heatmap for time-based analysis."""
        cache_key = f"heatmap:{workspace_id}:{metric}:{period}"

        async def compute_heatmap():
            # Calculate date range
            days = {"7d": 7, "30d": 30}[period]
            end_date = datetime.now(UTC)
            end_date - timedelta(days=days)

            # Generate time periods (hours of day)
            time_periods = [f"{hour:02d}:00" for hour in range(24)]

            # Simulate heatmap data matrix
            intensity_matrix = []
            peak_values = []

            import random

            # Base values for different metrics
            base_values = {
                "impressions": 1000,
                "clicks": 50,
                "conversions": 2,
                "spend": 100,
            }

            base_value = base_values.get(metric, 100)

            # Generate intensity matrix (days x hours)
            for _day in range(days):
                day_values = []
                for hour in range(24):
                    # Business hours pattern
                    if 9 <= hour <= 17:
                        intensity = base_value * random.uniform(0.8, 1.5)
                    elif 19 <= hour <= 22:
                        intensity = base_value * random.uniform(0.6, 1.2)
                    else:
                        intensity = base_value * random.uniform(0.2, 0.8)

                    day_values.append(round(intensity, 2))
                    peak_values.append(intensity)

                intensity_matrix.append(day_values)

            # Normalize for visualization (0-1 scale)
            max_value = max(max(row) for row in intensity_matrix)
            normalized_matrix = [
                [value / max_value for value in row] for row in intensity_matrix
            ]

            # Find peak hours
            hourly_totals = [
                sum(intensity_matrix[day][hour] for day in range(days))
                for hour in range(24)
            ]
            peak_hours_indices = sorted(
                range(24),
                key=lambda x: hourly_totals[x],
                reverse=True,
            )[:3]
            peak_hours = [time_periods[i] for i in peak_hours_indices]

            # Generate metrics summary
            metrics = [
                {
                    "name": metric,
                    "total": sum(sum(row) for row in intensity_matrix),
                    "average": sum(sum(row) for row in intensity_matrix) / (days * 24),
                    "peak_hour": peak_hours[0],
                    "lowest_hour": time_periods[
                        min(range(24), key=lambda x: hourly_totals[x])
                    ],
                },
            ]

            # Generate recommendations
            recommendations = self._generate_heatmap_recommendations(
                peak_hours,
                hourly_totals,
                metric,
            )

            return HeatmapData(
                time_periods=time_periods,
                metrics=metrics,
                intensity_matrix=normalized_matrix,
                peak_hours=peak_hours,
                recommendations=recommendations,
            )

        return await cache.get_or_set(
            cache_key,
            compute_heatmap,
            ttl=self.cache_ttl,
        )

    def _generate_heatmap_recommendations(
        self,
        peak_hours: list[str],
        hourly_totals: list[float],
        metric: str,
    ) -> list[str]:
        """Generate recommendations based on heatmap analysis."""
        recommendations = []

        # Analyze peak performance times
        peak_hour = peak_hours[0]
        peak_hour_num = int(peak_hour.split(":")[0])

        if 9 <= peak_hour_num <= 17:
            recommendations.append(
                f"Peak {metric} occurs during business hours ({peak_hour}). "
                "Consider increasing budget allocation during this time.",
            )
        elif 19 <= peak_hour_num <= 22:
            recommendations.append(
                f"Evening hours show strong {metric} performance ({peak_hour}). "
                "Consider extending campaign hours to capture this audience.",
            )
        else:
            recommendations.append(
                f"Unusual peak {metric} time detected ({peak_hour}). "
                "Investigate audience behavior and consider time-based targeting.",
            )

        # Analyze low-performance times
        min_hour = min(range(24), key=lambda x: hourly_totals[x])
        if hourly_totals[min_hour] < max(hourly_totals) * 0.3:
            recommendations.append(
                f"Low {metric} activity at {min_hour:02d}:00. "
                "Consider reducing bids or pausing campaigns during this hour.",
            )

        # Analyze consistency
        cv = (
            np.std(hourly_totals) / np.mean(hourly_totals)
            if np.mean(hourly_totals) > 0
            else 0
        )
        if cv > 0.5:
            recommendations.append(
                f"High variability in {metric} throughout the day. "
                "Consider implementing dayparting strategies for better efficiency.",
            )

        return recommendations[:3]  # Return top 3 recommendations

    async def export_analytics_data(
        self,
        workspace_id: str,
        start_date: datetime,
        end_date: datetime,
        format: str,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Export analytics data in specified format."""
        # Get data from analytics engine
        from core.analytics_engine import analytics_engine

        metrics = await analytics_engine.calculate_workspace_metrics(
            workspace_id,
            start_date,
            end_date,
            db,
        )

        funnel_data = await analytics_engine.analyze_conversion_funnel(
            workspace_id,
            start_date,
            end_date,
            db,
        )

        data = {
            "export_date": datetime.now(UTC).isoformat(),
            "period": f"{start_date.date()} to {end_date.date()}",
            "workspace_id": workspace_id,
            "summary_metrics": metrics.model_dump(),
            "funnel_analysis": [stage.model_dump() for stage in funnel_data],
        }

        if format == "json":
            return {
                "content_type": "application/json",
                "filename": f"analytics_export_{workspace_id}_{start_date.date()}.json",
                "data": json.dumps(data, indent=2),
            }

        elif format == "csv":
            # Convert to CSV format
            csv_buffer = io.StringIO()
            writer = csv.writer(csv_buffer)

            # Write header
            writer.writerow(["Metric", "Value"])

            # Write summary metrics
            for key, value in metrics.model_dump().items():
                writer.writerow([key.replace("_", " ").title(), value])

            # Write funnel data
            writer.writerow([])  # Empty row
            writer.writerow(
                ["Funnel Stage", "Users", "Conversion Rate", "Drop Off Rate"],
            )

            for stage in funnel_data:
                writer.writerow(
                    [
                        stage.stage,
                        stage.users,
                        f"{stage.conversion_rate}%",
                        f"{stage.drop_off_rate}%",
                    ],
                )

            return {
                "content_type": "text/csv",
                "filename": f"analytics_export_{workspace_id}_{start_date.date()}.csv",
                "data": csv_buffer.getvalue(),
            }

        elif format == "pdf":
            # Generate PDF report
            pdf_buffer = io.BytesIO()
            doc = SimpleDocTemplate(pdf_buffer, pagesize=letter)
            elements = []

            # Create metrics table
            metrics_data = [["Metric", "Value"]]
            for key, value in metrics.model_dump().items():
                metrics_data.append([key.replace("_", " ").title(), str(value)])

            metrics_table = Table(metrics_data)
            metrics_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, 0), 14),
                        ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                        ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
                        ("GRID", (0, 0), (-1, -1), 1, colors.black),
                    ],
                ),
            )
            elements.append(metrics_table)

            doc.build(elements)
            pdf_data = pdf_buffer.getvalue()

            return {
                "content_type": "application/pdf",
                "filename": f"analytics_export_{workspace_id}_{start_date.date()}.pdf",
                "data": pdf_data,
            }

        else:
            raise ValueError(f"Unsupported export format: {format}")

    async def calculate_moving_averages(
        self,
        data_points: list[TimeSeriesPoint],
        windows: list[int],
    ) -> dict[str, list[float]]:
        """Calculate moving averages for different time windows."""
        if not data_points:
            return {}

        values = [p.value for p in data_points]
        moving_averages = {}

        for window in windows:
            if len(values) >= window:
                ma_values = []
                for i in range(len(values)):
                    if i >= window - 1:
                        window_values = values[i - window + 1 : i + 1]
                        ma_values.append(sum(window_values) / len(window_values))
                    else:
                        ma_values.append(None)  # Not enough data for MA

                moving_averages[f"ma_{window}"] = ma_values

        return moving_averages

    async def detect_seasonality(
        self,
        data_points: list[TimeSeriesPoint],
        period: int = 7,  # Weekly seasonality by default
    ) -> dict[str, Any]:
        """Detect seasonal patterns in time series data."""
        if len(data_points) < period * 2:  # Need at least 2 full periods
            return {"seasonal": False, "strength": 0.0, "period": period}

        # Convert to pandas for easier analysis
        df = pd.DataFrame(
            [{"timestamp": p.timestamp, "value": p.value} for p in data_points],
        )
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.set_index("timestamp").sort_index()

        # Add period identifiers (day of week for weekly seasonality)
        df["period_id"] = df.index.dayofweek if period == 7 else df.index.day % period

        # Calculate seasonal strength
        period_means = df.groupby("period_id")["value"].mean()
        df["value"].mean()

        # Coefficient of variation of period means
        seasonal_strength = (
            period_means.std() / period_means.mean() if period_means.mean() > 0 else 0.0
        )

        # Determine if seasonal pattern exists
        is_seasonal = seasonal_strength > 0.2  # Threshold for seasonality

        return {
            "seasonal": is_seasonal,
            "strength": round(seasonal_strength, 3),
            "period": period,
            "period_means": period_means.to_dict(),
            "peak_period": int(period_means.idxmax()),
            "low_period": int(period_means.idxmin()),
        }


# Global data aggregator instance
data_aggregator = DataAggregator()

# Export
__all__ = [
    "AnomalyDetection",
    "DataAggregator",
    "HeatmapData",
    "TimeSeriesPoint",
    "TrendAnalysis",
    "data_aggregator",
]
