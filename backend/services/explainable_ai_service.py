"""Explainable AI Service for HODOS Law Firm Platform.

Provides comprehensive explanations for ML predictions to ensure legal compliance,
transparency, and trust in AI-powered legal decision support systems.
"""

import logging
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from models.predictive_analytics import (
    CampaignOptimizationPrediction,
    CaseValuePrediction,
    ClientJourneyPrediction,
)

logger = logging.getLogger(__name__)


class ExplainableAIService:
    """Service for generating comprehensive AI explanations for legal professionals."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.feature_names = {
            "case_value": [
                "Practice Area",
                "Case Complexity",
                "Estimated Value",
                "Client Type",
                "Attorney Experience",
                "Firm Size",
                "Historical Performance",
                "Documentation Quality",
                "Jurisdiction",
                "Timeline Factors",
            ],
            "campaign": [
                "Campaign Type",
                "Practice Area Focus",
                "Geographic Targeting",
                "Budget Allocation",
                "Historical Performance",
                "Market Conditions",
                "Competitive Landscape",
                "Seasonal Factors",
            ],
            "client_journey": [
                "Client Demographics",
                "Service History",
                "Communication Preferences",
                "Satisfaction Indicators",
                "Engagement Metrics",
                "Financial Profile",
                "Referral Patterns",
            ],
        }

    async def explain_case_value_prediction(
        self,
        prediction: CaseValuePrediction,
        explanation_depth: str = "detailed",
        include_feature_importance: bool = True,
        include_similar_cases: bool = True,
    ) -> dict[str, Any]:
        """Generate comprehensive explanation for case value prediction."""
        try:
            logger.info(f"Explaining case value prediction {prediction.id}")

            explanation = {
                "prediction_summary": {
                    "prediction_id": str(prediction.id),
                    "prediction_type": "Case Value Prediction",
                    "confidence_score": float(prediction.confidence_score),
                    "predicted_settlement": float(
                        prediction.predicted_settlement_value,
                    ),
                    "prediction_date": prediction.prediction_date.isoformat(),
                },
                "methodology": await self._explain_case_value_methodology(),
                "key_insights": await self._generate_case_value_insights(prediction),
            }

            if explanation_depth in ["detailed", "comprehensive"]:
                explanation.update(
                    {
                        "factor_analysis": await self._analyze_case_value_factors(
                            prediction,
                        ),
                        "risk_assessment": await self._explain_case_risk_factors(
                            prediction
                        ),
                        "timeline_analysis": await self._explain_timeline_predictions(
                            prediction,
                        ),
                    }
                )

            if include_feature_importance and prediction.key_factors:
                explanation[
                    "feature_importance"
                ] = await self._explain_feature_importance(
                    prediction.key_factors,
                    "case_value",
                )

            if include_similar_cases:
                explanation[
                    "similar_cases"
                ] = await self._get_similar_case_explanations(prediction)

            if explanation_depth == "comprehensive":
                explanation.update(
                    {
                        "model_validation": await self._explain_model_validation(
                            prediction,
                        ),
                        "uncertainty_analysis": await self._analyze_prediction_uncertainty(
                            prediction
                        ),
                        "legal_considerations": await self._provide_legal_context(
                            prediction,
                        ),
                    }
                )

            return explanation

        except Exception as e:
            logger.error(f"Error explaining case value prediction: {e}")
            raise

    async def explain_campaign_optimization(
        self,
        prediction: CampaignOptimizationPrediction,
        explanation_depth: str = "detailed",
    ) -> dict[str, Any]:
        """Generate comprehensive explanation for campaign optimization."""
        try:
            logger.info(f"Explaining campaign optimization {prediction.id}")

            explanation = {
                "optimization_summary": {
                    "prediction_id": str(prediction.id),
                    "optimization_type": "Campaign Performance Optimization",
                    "confidence_score": float(prediction.prediction_confidence),
                    "expected_roi_improvement": prediction.predicted_roi,
                    "prediction_date": prediction.prediction_date.isoformat(),
                },
                "methodology": await self._explain_campaign_optimization_methodology(),
                "key_recommendations": await self._generate_campaign_insights(
                    prediction,
                ),
            }

            if explanation_depth in ["detailed", "comprehensive"]:
                explanation.update(
                    {
                        "performance_analysis": await self._analyze_campaign_performance(
                            prediction,
                        ),
                        "budget_optimization": await self._explain_budget_recommendations(
                            prediction
                        ),
                        "targeting_analysis": await self._explain_targeting_changes(
                            prediction,
                        ),
                    }
                )

            if explanation_depth == "comprehensive":
                explanation.update(
                    {
                        "market_context": await self._provide_market_context(
                            prediction,
                        ),
                        "implementation_guidance": (
                            await self._provide_implementation_guidance(prediction)
                        ),
                        "risk_mitigation": await self._explain_campaign_risks(
                            prediction,
                        ),
                    }
                )

            return explanation

        except Exception as e:
            logger.error(f"Error explaining campaign optimization: {e}")
            raise

    async def explain_client_journey(
        self,
        prediction: ClientJourneyPrediction,
        explanation_depth: str = "detailed",
    ) -> dict[str, Any]:
        """Generate comprehensive explanation for client journey prediction."""
        try:
            logger.info(f"Explaining client journey prediction {prediction.id}")

            explanation = {
                "journey_summary": {
                    "prediction_id": str(prediction.id),
                    "prediction_type": "Client Journey & Lifetime Value",
                    "confidence_score": float(prediction.confidence_score),
                    "predicted_ltv": float(prediction.predicted_lifetime_value),
                    "retention_probability": float(prediction.retention_probability),
                    "prediction_date": prediction.prediction_date.isoformat(),
                },
                "methodology": await self._explain_client_journey_methodology(),
                "key_insights": await self._generate_client_journey_insights(
                    prediction,
                ),
            }

            if explanation_depth in ["detailed", "comprehensive"]:
                explanation.update(
                    {
                        "behavior_analysis": await self._analyze_client_behavior(
                            prediction,
                        ),
                        "retention_factors": await self._explain_retention_factors(
                            prediction
                        ),
                        "intervention_strategy": (
                            await self._explain_intervention_recommendations(prediction)
                        ),
                    },
                )

            if explanation_depth == "comprehensive":
                explanation.update(
                    {
                        "lifecycle_modeling": await self._explain_lifecycle_model(
                            prediction,
                        ),
                        "value_attribution": await self._explain_value_attribution(
                            prediction
                        ),
                        "communication_strategy": (
                            await self._explain_communication_optimization(prediction)
                        ),
                    },
                )

            return explanation

        except Exception as e:
            logger.error(f"Error explaining client journey: {e}")
            raise

    async def generate_prediction_report(
        self,
        prediction_id: UUID,
        report_type: str = "executive_summary",
    ) -> dict[str, Any]:
        """Generate comprehensive prediction report for stakeholders."""
        try:
            # Get prediction record
            prediction = await self._get_prediction_record(prediction_id)
            if not prediction:
                raise ValueError(f"Prediction {prediction_id} not found")

            if isinstance(prediction, CaseValuePrediction):
                return await self._generate_case_value_report(prediction, report_type)
            elif isinstance(prediction, CampaignOptimizationPrediction):
                return await self._generate_campaign_report(prediction, report_type)
            elif isinstance(prediction, ClientJourneyPrediction):
                return await self._generate_client_report(prediction, report_type)
            else:
                raise ValueError("Unsupported prediction type for reporting")

        except Exception as e:
            logger.error(f"Error generating prediction report: {e}")
            raise

    # Private helper methods for explanations

    async def _explain_case_value_methodology(self) -> dict[str, Any]:
        """Explain the methodology used for case value prediction."""
        return {
            "approach": "Ensemble Machine Learning",
            "models_used": [
                "Firm-specific Random Forest Regressor",
                "Practice Area Gradient Boosting Model",
                "Industry Benchmark Linear Model",
            ],
            "data_sources": [
                "Historical case outcomes",
                "Attorney performance metrics",
                "Market and jurisdiction factors",
                "Case complexity indicators",
            ],
            "validation_method": "Cross-validation with temporal splits",
            "accuracy_metrics": {
                "r2_score": "Coefficient of determination",
                "mean_absolute_error": "Average prediction error",
                "confidence_intervals": "95% prediction intervals",
            },
        }

    async def _generate_case_value_insights(
        self,
        prediction: CaseValuePrediction,
    ) -> list[str]:
        """Generate key insights for case value prediction."""
        insights = []

        # Confidence-based insights
        if prediction.confidence_score > 0.8:
            insights.append(
                "High confidence prediction based on strong historical data patterns",
            )
        elif prediction.confidence_score > 0.6:
            insights.append(
                "Moderate confidence - consider additional case evaluation factors",
            )
        else:
            insights.append(
                "Lower confidence - prediction should be used cautiously with expert review",
            )

        # Value range insights
        value_range = float(prediction.prediction_range_high) - float(
            prediction.prediction_range_low,
        )
        if value_range > float(prediction.predicted_settlement_value):
            insights.append("Wide prediction range indicates higher uncertainty")
        else:
            insights.append("Narrow prediction range suggests stable outcome estimate")

        # Risk assessment insights
        if prediction.risk_score > 7:
            insights.append("High risk case requiring careful resource allocation")
        elif prediction.risk_score > 4:
            insights.append("Moderate risk with standard case management approach")
        else:
            insights.append("Low risk case with favorable outcome probability")

        return insights

    async def _analyze_case_value_factors(
        self,
        prediction: CaseValuePrediction,
    ) -> dict[str, Any]:
        """Analyze the key factors influencing case value prediction."""
        return {
            "primary_factors": prediction.key_factors or {},
            "practice_area_influence": prediction.practice_area_factors or {},
            "jurisdiction_impact": {
                "favorability_score": "Based on historical outcomes in jurisdiction",
                "judge_tendency": "Judicial patterns from similar cases",
                "venue_considerations": "Geographic and procedural factors",
            },
            "complexity_analysis": {
                "case_complexity_score": prediction.case_complexity_factor,
                "documentation_quality": "Impact of case preparation on outcomes",
                "expert_requirements": "Need for expert witnesses and reports",
            },
        }

    async def _explain_case_risk_factors(
        self,
        prediction: CaseValuePrediction,
    ) -> dict[str, Any]:
        """Explain risk factors in case value prediction."""
        return {
            "overall_risk_score": float(prediction.risk_score),
            "win_probability": float(prediction.win_probability),
            "settlement_likelihood": float(prediction.settlement_probability),
            "risk_components": {
                "legal_risk": "Probability of adverse legal outcome",
                "valuation_risk": "Uncertainty in damages assessment",
                "procedural_risk": "Litigation process complications",
                "timing_risk": "Delays and extended timeline impact",
            },
            "mitigation_strategies": [
                "Thorough case preparation and documentation",
                "Expert witness engagement early in process",
                "Proactive settlement negotiations when appropriate",
                "Regular case assessment and strategy adjustment",
            ],
        }

    async def _explain_timeline_predictions(
        self,
        prediction: CaseValuePrediction,
    ) -> dict[str, Any]:
        """Explain timeline prediction components."""
        return {
            "settlement_timeline": {
                "estimated_days": prediction.estimated_settlement_days,
                "confidence": float(prediction.timeline_confidence),
                "factors": [
                    "Case complexity and discovery requirements",
                    "Court scheduling and procedural timelines",
                    "Settlement negotiation dynamics",
                ],
            },
            "trial_timeline": {
                "estimated_days": prediction.estimated_trial_days,
                "preparation_phase": "Case preparation and discovery",
                "court_phase": "Trial proceedings and verdict",
                "factors": [
                    "Court calendar availability",
                    "Case complexity and witness requirements",
                    "Appeals potential and post-trial motions",
                ],
            },
        }

    async def _explain_feature_importance(
        self,
        key_factors: dict[str, Any],
        prediction_type: str,
    ) -> dict[str, Any]:
        """Explain feature importance in human-readable terms."""
        feature_names = self.feature_names.get(prediction_type, [])

        explanations = {}
        for i, factor in enumerate(key_factors):
            if i < len(feature_names):
                explanations[feature_names[i]] = {
                    "importance": factor,
                    "explanation": self._get_factor_explanation(
                        feature_names[i],
                        prediction_type,
                    ),
                }

        return {
            "importance_scores": explanations,
            "methodology": "Feature importance calculated using permutation importance",
            "interpretation": "Higher scores indicate greater influence on prediction",
        }

    def _get_factor_explanation(self, factor_name: str, prediction_type: str) -> str:
        """Get human-readable explanation for each factor."""
        explanations = {
            "Practice Area": "The specific area of law significantly impacts case values and outcomes",
            "Case Complexity": "More complex cases typically require more resources and have higher values",
            "Attorney Experience": "Experienced attorneys generally achieve better outcomes",
            "Firm Size": "Larger firms may have more resources for complex cases",
            "Jurisdiction": "Different courts and regions have varying outcome patterns",
            "Client Type": "Individual vs corporate clients affect case dynamics",
        }
        return explanations.get(
            factor_name,
            "Factor contributes to prediction accuracy",
        )

    async def _get_similar_case_explanations(
        self,
        prediction: CaseValuePrediction,
    ) -> dict[str, Any]:
        """Get explanations based on similar historical cases."""
        try:
            # Query similar cases from database
            query = text("""
                SELECT
                    COUNT(*) as similar_cases_count,
                    AVG(actual_value) as avg_similar_value,
                    MIN(actual_value) as min_similar_value,
                    MAX(actual_value) as max_similar_value,
                    AVG(CASE WHEN status IN ('closed_won', 'settled') THEN 1 ELSE 0 END) as success_rate
                FROM matters m
                JOIN case_value_predictions cvp ON m.id = cvp.matter_id
                WHERE m.firm_id = :firm_id
                  AND m.practice_area = (
                      SELECT practice_area FROM matters WHERE id = :matter_id
                  )
                  AND m.id != :matter_id
                  AND m.status IN ('closed_won', 'closed_lost', 'settled')
            """)

            result = await self.db.execute(
                query,
                {
                    "firm_id": prediction.firm_id,
                    "matter_id": prediction.matter_id,
                },
            )
            row = result.fetchone()

            if row and row.similar_cases_count > 0:
                return {
                    "analysis_basis": f"{row.similar_cases_count} similar cases analyzed",
                    "historical_range": {
                        "average_value": float(row.avg_similar_value or 0),
                        "minimum_value": float(row.min_similar_value or 0),
                        "maximum_value": float(row.max_similar_value or 0),
                    },
                    "success_rate": float(row.success_rate or 0),
                    "confidence_rationale": "Prediction confidence based on similarity to historical outcomes",
                }
            else:
                return {
                    "analysis_basis": "Limited historical data available",
                    "confidence_rationale": "Prediction based on industry benchmarks and model training",
                    "recommendation": "Consider seeking expert legal opinion for unique case factors",
                }

        except Exception as e:
            logger.error(f"Error analyzing similar cases: {e}")
            return {
                "analysis_basis": "Similar case analysis unavailable",
                "recommendation": "Use prediction with appropriate professional judgment",
            }

    # Additional helper methods for other prediction types...

    async def _explain_campaign_optimization_methodology(self) -> dict[str, Any]:
        """Explain campaign optimization methodology."""
        return {
            "approach": "Multi-objective Optimization with Machine Learning",
            "optimization_targets": [
                "ROI maximization",
                "Cost efficiency",
                "Lead quality",
            ],
            "data_sources": [
                "Historical campaign performance",
                "Market trend analysis",
                "Competitive intelligence",
                "Client conversion patterns",
            ],
            "models_used": [
                "Performance prediction models",
                "Budget allocation optimization",
                "Audience targeting refinement",
            ],
        }

    async def _generate_campaign_insights(
        self,
        prediction: CampaignOptimizationPrediction,
    ) -> list[str]:
        """Generate key insights for campaign optimization."""
        return [
            f"Predicted ROI improvement: {prediction.predicted_roi:.1f}%",
            "Optimization focuses on highest-performing channels",
            "Recommendations based on similar successful campaigns",
            "Implementation timeline considers market conditions",
        ]

    async def _explain_client_journey_methodology(self) -> dict[str, Any]:
        """Explain client journey prediction methodology."""
        return {
            "approach": "Behavioral Analytics with Predictive Modeling",
            "prediction_targets": [
                "Lifetime value",
                "Retention probability",
                "Engagement patterns",
            ],
            "data_sources": [
                "Client interaction history",
                "Service utilization patterns",
                "Communication preferences",
                "Satisfaction indicators",
            ],
            "models_used": [
                "Survival analysis for retention",
                "Regression models for value prediction",
                "Classification for behavior segmentation",
            ],
        }

    async def _generate_client_journey_insights(
        self,
        prediction: ClientJourneyPrediction,
    ) -> list[str]:
        """Generate key insights for client journey prediction."""
        return [
            f"Predicted lifetime value: ${prediction.predicted_lifetime_value:,.2f}",
            f"Retention probability: {prediction.retention_probability:.1%}",
            "Personalized intervention strategies recommended",
            "Communication optimization based on preferences",
        ]

    # Placeholder methods for comprehensive explanations
    async def _analyze_campaign_performance(self, prediction) -> dict[str, Any]:
        """Analyze campaign performance factors."""
        return {"performance_metrics": "Detailed performance analysis"}

    async def _explain_budget_recommendations(self, prediction) -> dict[str, Any]:
        """Explain budget optimization recommendations."""
        return {"budget_analysis": "Budget allocation recommendations"}

    async def _analyze_client_behavior(self, prediction) -> dict[str, Any]:
        """Analyze client behavior patterns."""
        return {"behavior_insights": "Client behavior analysis"}

    async def _get_prediction_record(self, prediction_id: UUID):
        """Get prediction record from database."""
        # Implementation would query appropriate table based on prediction type
        return None

    # Additional helper methods would be implemented here...


# Export
__all__ = ["ExplainableAIService"]
