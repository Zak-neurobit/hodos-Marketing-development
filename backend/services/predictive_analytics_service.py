"""Predictive Analytics Service for HODOS Law Firm Platform.

Advanced ML-powered prediction engines for case value, settlement forecasting,
campaign optimization, client journey orchestration, and resource allocation.
"""

import logging
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sqlalchemy.ext.asyncio import AsyncSession

from models.law_firm import (
    Client,
    LawFirm,
    LegalCampaign,
    Matter,
    MatterStatus,
    PracticeArea,
    TimeEntry,
)
from models.predictive_analytics import (
    CampaignOptimizationPrediction,
    CaseValuePrediction,
    ClientJourneyPrediction,
    MarketIntelligencePrediction,
    ModelAccuracy,
    OptimizationStrategy,
    PredictionStatus,
    PredictiveModelRegistry,
    ResourceAllocationOptimization,
)

logger = logging.getLogger(__name__)


class PredictiveAnalyticsService:
    """Core service for all predictive analytics and ML operations."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.models = {}
        self.scalers = {}

    # Case Value Prediction System
    async def predict_case_value(
        self,
        firm_id: UUID,
        matter_id: UUID,
        features: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        """Predict case value and settlement outcomes using ML models."""
        try:
            # Get matter and related data
            matter_data = await self._get_matter_features(firm_id, matter_id)

            if not matter_data:
                raise ValueError("Matter data not found or insufficient")

            # Combine with provided features
            if features:
                matter_data.update(features)

            # Load or train case value model
            model = await self._get_or_train_case_value_model(firm_id)

            # Make predictions
            predictions = await self._predict_case_outcomes(model, matter_data)

            # Calculate confidence and risk scores
            confidence = await self._calculate_prediction_confidence(
                model,
                matter_data,
                predictions,
            )

            # Get similar cases for context
            similar_cases = await self._find_similar_cases(firm_id, matter_data)

            # Store prediction in database
            prediction_record = await self._store_case_value_prediction(
                firm_id,
                matter_id,
                predictions,
                confidence,
                similar_cases,
            )

            return {
                "prediction_id": prediction_record.id,
                "predicted_settlement_value": predictions["settlement_value"],
                "predicted_judgment_value": predictions["judgment_value"],
                "confidence_score": confidence["overall"],
                "prediction_range": {
                    "low": predictions["range_low"],
                    "high": predictions["range_high"],
                },
                "timeline_estimates": {
                    "settlement_days": predictions["settlement_timeline"],
                    "trial_days": predictions["trial_timeline"],
                },
                "risk_assessment": {
                    "win_probability": predictions["win_probability"],
                    "settlement_probability": predictions["settlement_probability"],
                    "risk_score": predictions["risk_score"],
                },
                "key_factors": predictions["key_factors"],
                "similar_cases_analyzed": len(similar_cases),
                "roi_estimates": {
                    "estimated_fees": predictions["estimated_fees"],
                    "estimated_costs": predictions["estimated_costs"],
                    "predicted_net_recovery": predictions["net_recovery"],
                    "predicted_roi": predictions["roi"],
                },
            }

        except Exception as e:
            logger.error(f"Error predicting case value: {e}")
            raise

    async def _get_matter_features(
        self,
        firm_id: UUID,
        matter_id: UUID,
    ) -> Optional[Dict[str, Any]]:
        """Extract features from matter data for ML prediction."""
        result = await self.db.execute(
            """
            SELECT
                m.*,
                c.client_type,
                c.lead_source,
                c.estimated_case_value as client_estimated_value,
                f.practice_areas as firm_practice_areas,
                f.size as firm_size,
                COUNT(t.id) as time_entries_count,
                SUM(t.hours) as total_hours_logged,
                AVG(t.hourly_rate) as avg_hourly_rate,
                COUNT(DISTINCT ma.attorney_id) as attorney_count
            FROM matters m
            JOIN clients c ON m.client_id = c.id
            JOIN law_firms f ON m.firm_id = f.id
            LEFT JOIN time_entries t ON m.id = t.matter_id
            LEFT JOIN matter_attorneys ma ON m.id = ma.matter_id
            WHERE m.firm_id = :firm_id AND m.id = :matter_id
            GROUP BY m.id, c.id, f.id
            """,
            {"firm_id": firm_id, "matter_id": matter_id},
        )

        row = result.fetchone()
        if not row:
            return None

        # Convert to feature dictionary
        features = {
            "practice_area": row.practice_area,
            "matter_type": row.matter_type,
            "case_complexity": self._encode_complexity(row.case_complexity),
            "estimated_value": float(row.estimated_value or 0),
            "client_type": row.client_type,
            "lead_source": row.lead_source,
            "days_since_opened": (date.today() - row.opened_date).days,
            "firm_size": row.firm_size,
            "attorney_count": row.attorney_count or 1,
            "total_hours_logged": float(row.total_hours_logged or 0),
            "avg_hourly_rate": float(row.avg_hourly_rate or 0),
            "has_opposing_counsel": len(row.opposing_counsel or []) > 0,
            "has_court_case": bool(row.case_number),
            "jurisdiction": self._encode_jurisdiction(row.jurisdiction),
            "priority_level": row.priority_level,
        }

        return features

    async def _get_or_train_case_value_model(self, firm_id: UUID):
        """Get existing model or train new case value prediction model."""
        # Check if we have a recent model for this firm
        model_query = await self.db.execute(
            """
            SELECT model_file_path, model_name, accuracy_score
            FROM predictive_model_registry
            WHERE model_type = 'case_value'
            AND is_active = true
            AND training_date > NOW() - INTERVAL '30 days'
            ORDER BY accuracy_score DESC
            LIMIT 1
            """,
        )

        existing_model = model_query.fetchone()

        if existing_model and existing_model.accuracy_score > 0.7:
            # Load existing model
            return await self._load_model(existing_model.model_file_path)

        # Train new model
        return await self._train_case_value_model(firm_id)

    async def _train_case_value_model(self, firm_id: UUID):
        """Train a new case value prediction model."""
        logger.info(f"Training new case value model for firm {firm_id}")

        # Get historical case data
        training_data = await self._get_training_data(firm_id)

        if len(training_data) < 50:
            logger.warning("Insufficient training data, using industry model")
            return await self._load_industry_model("case_value")

        # Prepare features and targets
        X, y = await self._prepare_case_value_training_data(training_data)

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=0.2,
            random_state=42,
        )

        # Train ensemble model
        model = GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.1,
            max_depth=6,
            random_state=42,
        )

        model.fit(X_train, y_train)

        # Evaluate model
        predictions = model.predict(X_test)
        accuracy = r2_score(y_test, predictions)
        mae = mean_absolute_error(y_test, predictions)

        logger.info(f"Model accuracy: {accuracy:.3f}, MAE: {mae:.2f}")

        # Store model
        model_path = await self._save_model(model, f"case_value_{firm_id}")

        # Register model
        await self._register_model(
            model_name=f"case_value_{firm_id}",
            model_type="case_value",
            accuracy_score=accuracy,
            model_file_path=model_path,
            training_data_size=len(training_data),
            features_used=list(X.columns),
        )

        return model

    # Campaign Optimization Engine
    async def optimize_campaign_performance(
        self,
        firm_id: UUID,
        campaign_id: UUID,
        optimization_strategy: str = "maximize_roi",
    ) -> dict[str, Any]:
        """Optimize campaign performance using predictive analytics."""
        try:
            # Get campaign data and history
            campaign_data = await self._get_campaign_features(firm_id, campaign_id)

            # Load campaign optimization model
            model = await self._get_or_train_campaign_model(firm_id)

            # Predict performance scenarios
            scenarios = await self._predict_campaign_scenarios(
                model,
                campaign_data,
                optimization_strategy,
            )

            # Generate optimization recommendations
            recommendations = await self._generate_campaign_recommendations(
                campaign_data,
                scenarios,
                optimization_strategy,
            )

            # Calculate A/B testing suggestions
            ab_tests = await self._suggest_ab_tests(campaign_data, scenarios)

            # Store optimization prediction
            prediction_record = await self._store_campaign_optimization(
                firm_id,
                campaign_id,
                scenarios,
                recommendations,
            )

            return {
                "prediction_id": prediction_record.id,
                "current_performance": campaign_data["current_metrics"],
                "predicted_performance": scenarios["optimal"],
                "optimization_recommendations": recommendations,
                "budget_recommendations": {
                    "current_daily": campaign_data["daily_budget"],
                    "recommended_daily": recommendations["daily_budget"],
                    "budget_reallocation": recommendations["budget_reallocation"],
                },
                "targeting_recommendations": recommendations["targeting_changes"],
                "creative_recommendations": recommendations["creative_changes"],
                "ab_testing_suggestions": ab_tests,
                "expected_improvements": {
                    "roi_improvement": scenarios["roi_improvement"],
                    "cost_per_lead_reduction": scenarios["cpl_improvement"],
                    "lead_volume_increase": scenarios["lead_increase"],
                },
                "confidence_score": scenarios["confidence"],
            }

        except Exception as e:
            logger.error(f"Error optimizing campaign: {e}")
            raise

    # Client Journey Orchestration
    async def predict_client_journey(
        self,
        firm_id: UUID,
        client_id: UUID,
    ) -> Dict[str, Any]:
        """Predict client journey and lifetime value."""
        try:
            # Get client data and history
            client_data = await self._get_client_features(firm_id, client_id)

            # Load client journey model
            model = await self._get_or_train_client_journey_model(firm_id)

            # Predict lifecycle metrics
            predictions = await self._predict_client_lifecycle(model, client_data)

            # Generate intervention recommendations
            interventions = await self._recommend_client_interventions(
                client_data,
                predictions,
            )

            # Store prediction
            prediction_record = await self._store_client_journey_prediction(
                firm_id,
                client_id,
                predictions,
                interventions,
            )

            return {
                "prediction_id": prediction_record.id,
                "lifetime_value_prediction": {
                    "predicted_ltv": predictions["lifetime_value"],
                    "confidence": predictions["ltv_confidence"],
                    "time_horizon": "24_months",
                },
                "retention_analysis": {
                    "retention_probability": predictions["retention_probability"],
                    "churn_risk_score": predictions["churn_risk"],
                    "satisfaction_prediction": predictions["satisfaction_score"],
                },
                "opportunity_analysis": {
                    "cross_selling_opportunities": predictions["cross_sell_prob"],
                    "upselling_potential": predictions["upsell_opportunities"],
                    "referral_likelihood": predictions["referral_probability"],
                },
                "communication_optimization": {
                    "preferred_channel": predictions["preferred_channel"],
                    "optimal_frequency": predictions["contact_frequency"],
                    "best_contact_times": predictions["optimal_times"],
                },
                "intervention_recommendations": interventions,
                "risk_factors": predictions["risk_factors"],
            }

        except Exception as e:
            logger.error(f"Error predicting client journey: {e}")
            raise

    # Market Intelligence System
    async def analyze_market_intelligence(
        self, firm_id: UUID, geographic_scope: list[str], practice_areas: List[str]
    ) -> Dict[str, Any]:
        """Analyze market trends and competitive intelligence."""
        try:
            # Gather market data
            market_data = await self._collect_market_data(
                firm_id,
                geographic_scope,
                practice_areas,
            )

            # Analyze trends
            trend_analysis = await self._analyze_market_trends(market_data)

            # Competitive analysis
            competitive_analysis = await self._analyze_competition(
                firm_id,
                geographic_scope,
                practice_areas,
            )

            # Generate recommendations
            recommendations = await self._generate_market_recommendations(
                market_data,
                trend_analysis,
                competitive_analysis,
            )

            # Store analysis
            analysis_record = await self._store_market_intelligence(
                firm_id,
                market_data,
                trend_analysis,
                competitive_analysis,
                recommendations,
            )

            return {
                "analysis_id": analysis_record.id,
                "market_overview": {
                    "overall_trend": trend_analysis["overall_trend"],
                    "growth_rate": trend_analysis["growth_rate"],
                    "market_size": trend_analysis["market_size"],
                },
                "practice_area_analysis": trend_analysis["practice_area_trends"],
                "competitive_landscape": competitive_analysis,
                "opportunities": {
                    "high_opportunity_areas": recommendations["opportunities"],
                    "expansion_markets": recommendations["expansion"],
                    "emerging_specializations": recommendations["emerging_areas"],
                },
                "threats": {
                    "declining_areas": recommendations["declining_areas"],
                    "competitive_threats": recommendations["threats"],
                    "market_risks": recommendations["risks"],
                },
                "strategic_recommendations": recommendations["strategic"],
                "investment_priorities": recommendations["investments"],
                "confidence_score": trend_analysis["confidence"],
            }

        except Exception as e:
            logger.error(f"Error analyzing market intelligence: {e}")
            raise

    # Resource Allocation AI
    async def optimize_resource_allocation(
        self,
        firm_id: UUID,
        optimization_strategy: str = "maximize_roi",
        time_horizon_days: int = 90,
    ) -> dict[str, Any]:
        """Optimize resource allocation across the firm."""
        try:
            # Get current resource utilization
            current_allocation = await self._get_current_resource_allocation(firm_id)

            # Analyze efficiency and bottlenecks
            efficiency_analysis = await self._analyze_resource_efficiency(
                firm_id,
                current_allocation,
            )

            # Generate optimization recommendations
            optimization = await self._optimize_resource_distribution(
                current_allocation,
                efficiency_analysis,
                optimization_strategy,
            )

            # Calculate impact projections
            impact_projections = await self._project_optimization_impact(
                current_allocation,
                optimization,
            )

            # Store optimization
            optimization_record = await self._store_resource_optimization(
                firm_id,
                current_allocation,
                optimization,
                impact_projections,
            )

            return {
                "optimization_id": optimization_record.id,
                "current_efficiency_score": efficiency_analysis["current_score"],
                "projected_efficiency_score": impact_projections["projected_score"],
                "resource_recommendations": {
                    "attorney_optimization": optimization["attorney_allocation"],
                    "case_load_balancing": optimization["case_distribution"],
                    "marketing_budget_optimization": optimization["marketing_budget"],
                },
                "capacity_planning": {
                    "hiring_recommendations": optimization["hiring_plan"],
                    "skill_development_priorities": optimization["training_needs"],
                    "technology_investments": optimization["tech_investments"],
                },
                "financial_impact": {
                    "projected_cost_savings": impact_projections["cost_savings"],
                    "revenue_improvement": impact_projections["revenue_increase"],
                    "roi_improvement": impact_projections["roi_improvement"],
                },
                "implementation_plan": optimization["implementation_timeline"],
                "confidence_score": optimization["confidence"],
            }

        except Exception as e:
            logger.error(f"Error optimizing resource allocation: {e}")
            raise

    # Automation Workflow Engine
    async def execute_automation_workflows(self, firm_id: UUID) -> dict[str, Any]:
        """Execute automated workflows based on triggers and conditions."""
        try:
            # Get active workflows for the firm
            workflows = await self._get_active_workflows(firm_id)

            execution_results = {}

            for workflow in workflows:
                # Check if workflow should be triggered
                should_execute = await self._evaluate_workflow_triggers(workflow)

                if should_execute:
                    # Execute workflow
                    result = await self._execute_workflow(workflow)
                    execution_results[workflow.id] = result

                    # Log execution
                    await self._log_workflow_execution(workflow, result)

            return {
                "workflows_evaluated": len(workflows),
                "workflows_executed": len(execution_results),
                "execution_results": execution_results,
                "next_evaluation": datetime.utcnow() + timedelta(hours=1),
            }

        except Exception as e:
            logger.error(f"Error executing automation workflows: {e}")
            raise

    # Helper Methods
    async def _encode_complexity(self, complexity: str) -> float:
        """Encode case complexity as numerical value."""
        mapping = {"Simple": 1.0, "Moderate": 2.0, "Complex": 3.0}
        return mapping.get(complexity, 2.0)

    async def _encode_jurisdiction(self, jurisdiction: str) -> float:
        """Encode jurisdiction as numerical value based on favorability."""
        # This would be based on historical data analysis
        # Placeholder implementation
        return 1.0 if jurisdiction else 0.0

    async def _calculate_prediction_confidence(
        self, model, features: dict[str, Any], predictions: Dict[str, Any]
    ) -> Dict[str, float]:
        """Calculate confidence scores for predictions."""
        # Implementation would use model uncertainty quantification
        # Placeholder implementation
        return {
            "overall": 0.85,
            "settlement_value": 0.82,
            "timeline": 0.78,
            "risk_assessment": 0.80,
        }

    async def _find_similar_cases(
        self, firm_id: UUID, matter_features: dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Find similar historical cases for context."""
        # Implementation would use similarity metrics
        # Placeholder implementation
        return []

    async def _store_case_value_prediction(
        self,
        firm_id: UUID,
        matter_id: UUID,
        predictions: dict[str, Any],
        confidence: Dict[str, float],
        similar_cases: List[Dict[str, Any]],
    ):
        """Store case value prediction in database."""
        prediction = CaseValuePrediction(
            firm_id=firm_id,
            matter_id=matter_id,
            model_version="1.0",
            predicted_settlement_value=Decimal(
                str(predictions.get("settlement_value", 0)),
            ),
            predicted_judgment_value=Decimal(str(predictions.get("judgment_value", 0))),
            confidence_score=confidence["overall"],
            prediction_range_low=Decimal(str(predictions.get("range_low", 0))),
            prediction_range_high=Decimal(str(predictions.get("range_high", 0))),
            estimated_settlement_days=predictions.get("settlement_timeline"),
            estimated_trial_days=predictions.get("trial_timeline"),
            win_probability=predictions.get("win_probability"),
            settlement_probability=predictions.get("settlement_probability"),
            risk_score=predictions.get("risk_score"),
            key_factors=predictions.get("key_factors", {}),
            similar_cases_analyzed=len(similar_cases),
            predicted_roi=predictions.get("roi"),
            status=PredictionStatus.COMPLETED,
        )

        self.db.add(prediction)
        await self.db.commit()
        await self.db.refresh(prediction)

        return prediction

    async def _predict_case_outcomes(
        self, model, features: dict[str, Any]
    ) -> Dict[str, Any]:
        """Make case outcome predictions using ML model."""
        # This would use the trained ML model to make predictions
        # Placeholder implementation
        estimated_value = features.get("estimated_value", 0)

        return {
            "settlement_value": estimated_value * 1.2,
            "judgment_value": estimated_value * 0.8,
            "range_low": estimated_value * 0.7,
            "range_high": estimated_value * 1.8,
            "settlement_timeline": 180,
            "trial_timeline": 540,
            "win_probability": 0.75,
            "settlement_probability": 0.85,
            "risk_score": 3.5,
            "key_factors": ["practice_area", "attorney_experience", "jurisdiction"],
            "estimated_fees": estimated_value * 0.4,
            "estimated_costs": estimated_value * 0.1,
            "net_recovery": estimated_value * 0.7,
            "roi": 2.5,
        }

    # Additional helper methods would be implemented here
    # This is a comprehensive foundation for the predictive analytics system

    async def get_firm_analytics_dashboard(self, firm_id: UUID) -> dict[str, Any]:
        """Get comprehensive analytics dashboard data for a firm."""
        try:
            # Get all recent predictions and optimizations
            case_predictions = await self._get_recent_case_predictions(firm_id)
            campaign_optimizations = await self._get_recent_campaign_optimizations(
                firm_id,
            )
            client_journey_insights = await self._get_client_journey_summary(firm_id)
            market_intelligence = await self._get_latest_market_analysis(firm_id)
            resource_optimization = await self._get_latest_resource_optimization(
                firm_id,
            )

            # Calculate key performance indicators
            kpis = await self._calculate_firm_kpis(firm_id)

            return {
                "firm_id": firm_id,
                "dashboard_data": {
                    "kpis": kpis,
                    "case_value_predictions": case_predictions,
                    "campaign_performance": campaign_optimizations,
                    "client_insights": client_journey_insights,
                    "market_analysis": market_intelligence,
                    "resource_efficiency": resource_optimization,
                },
                "last_updated": datetime.utcnow(),
                "refresh_interval_minutes": 15,
            }

        except Exception as e:
            logger.error(f"Error generating analytics dashboard: {e}")
            raise
