"""GHL Pipelines Module.

Handles sales pipeline creation, stage management, velocity tracking, and automation.
Provides comprehensive pipeline management with performance analytics.
"""

import asyncio
from datetime import UTC, datetime
from typing import Any, Dict, List, Optional

import httpx
from langchain_core.tools import tool
from loguru import logger

from core.monitoring import capture_exception, increment_counter

from .base import BaseGHLAgent


class GHLPipelinesAgent(BaseGHLAgent):
    """Pipeline management agent for GHL integration."""

    @tool
    async def create_sales_pipeline(
        self,
        workspace_id: str,
        pipeline_config: dict[str, Any],
        automation_rules: Optional[Dict[str, Any]] = None,
        lead_scoring_integration: bool = True,
        velocity_tracking: bool = True,
    ) -> dict[str, Any]:
        """
        Create complete sales pipeline with stages, automation, and velocity tracking.

        Args:
            workspace_id: Target workspace ID
            pipeline_config: Configuration for pipeline stages and settings
            automation_rules: Rules for automatic stage progression
            lead_scoring_integration: Integrate with lead scoring system
            velocity_tracking: Enable pipeline velocity tracking

        Returns:
            Dict with pipeline creation results, automation setup, and tracking configuration

        """
        try:
            logger.info(f"Creating sales pipeline for workspace {workspace_id}")

            # Validate inputs
            if not pipeline_config:
                return {"success": False, "error": "Pipeline configuration is required"}

            if not self._validate_ghl_credentials():
                return {
                    "success": False,
                    "error": "Invalid GoHighLevel API credentials",
                }

            pipeline_name = pipeline_config.get("name", "Sales Pipeline")
            stages_config = pipeline_config.get(
                "stages",
                self._get_default_pipeline_stages(),
            )

            if not stages_config or len(stages_config) < 2:
                return {
                    "success": False,
                    "error": "Pipeline must have at least 2 stages",
                }

            creation_results = {
                "pipeline_created": False,
                "ghl_pipeline_id": None,
                "stages_created": 0,
                "automation_rules_applied": 0,
                "velocity_tracking_enabled": False,
                "database_record_id": None,
                "webhooks_created": 0,
            }

            # Create pipeline in GHL
            ghl_pipeline_data = {
                "name": pipeline_name,
                "locationId": self.location_id,
                "stages": [],
            }

            # Configure pipeline stages
            for i, stage_config in enumerate(stages_config):
                stage_data = {
                    "name": stage_config.get("name", f"Stage {i + 1}"),
                    "position": i,
                    "color": stage_config.get("color", "#3b82f6"),
                }
                ghl_pipeline_data["stages"].append(stage_data)

            # Create pipeline via GHL API
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.base_url}/pipelines",
                    headers=self.headers,
                    json=ghl_pipeline_data,
                )

                if response.status_code == 429:
                    await asyncio.sleep(60)
                    # Retry once
                    response = await client.post(
                        f"{self.base_url}/pipelines",
                        headers=self.headers,
                        json=ghl_pipeline_data,
                    )

                if not response.is_success:
                    logger.error(f"Failed to create GHL pipeline: {response.text}")
                    return {
                        "success": False,
                        "error": f"GHL pipeline creation failed: {response.text}",
                    }

                pipeline_result = response.json()
                creation_results["ghl_pipeline_id"] = pipeline_result.get(
                    "pipeline",
                    {},
                ).get("id")
                creation_results["pipeline_created"] = True
                creation_results["stages_created"] = len(stages_config)

            # Create database record
            pipeline_record = await self._create_pipeline_database_record(
                workspace_id,
                creation_results["ghl_pipeline_id"],
                pipeline_config,
            )
            creation_results["database_record_id"] = (
                pipeline_record.id if pipeline_record else None
            )

            # Setup automation rules
            if automation_rules:
                automation_setup = await self._setup_pipeline_stage_automation(
                    workspace_id,
                    creation_results["ghl_pipeline_id"],
                    automation_rules,
                )
                creation_results["automation_rules_applied"] = automation_setup.get(
                    "rules_created", 0
                )
                creation_results["webhooks_created"] += automation_setup.get(
                    "webhooks_created",
                    0,
                )

            # Integrate with lead scoring system
            scoring_integration = {}
            if lead_scoring_integration:
                scoring_integration = await self._integrate_pipeline_with_lead_scoring(
                    workspace_id,
                    creation_results["ghl_pipeline_id"],
                    stages_config,
                )
                creation_results["webhooks_created"] += scoring_integration.get(
                    "webhooks_created", 0
                )

            # Setup velocity tracking
            velocity_setup = {}
            if velocity_tracking:
                velocity_setup = await self._setup_pipeline_velocity_tracking(
                    workspace_id,
                    creation_results["ghl_pipeline_id"],
                    stages_config,
                )
                creation_results["velocity_tracking_enabled"] = velocity_setup.get(
                    "success", False
                )
                creation_results["webhooks_created"] += velocity_setup.get(
                    "webhooks_created",
                    0,
                )

            # Create default deals/opportunities for existing qualified leads
            existing_leads_setup = await self._migrate_existing_leads_to_pipeline(
                workspace_id,
                creation_results["ghl_pipeline_id"],
                lead_scoring_integration,
            )

            # Generate pipeline optimization recommendations
            optimization_recommendations = (
                await self._generate_pipeline_optimization_recommendations(
                    pipeline_config,
                    stages_config,
                    automation_rules,
                )
            )

            self.automation_metrics["pipelines_optimized"] += 1
            increment_counter("sales_pipelines_created")

            return {
                "success": True,
                "data": {
                    "workspace_id": workspace_id,
                    "pipeline_id": creation_results["ghl_pipeline_id"],
                    "database_record_id": creation_results["database_record_id"],
                    "pipeline_name": pipeline_name,
                    "creation_summary": {
                        "pipeline_created": creation_results["pipeline_created"],
                        "stages_created": creation_results["stages_created"],
                        "automation_rules_applied": creation_results[
                            "automation_rules_applied"
                        ],
                        "velocity_tracking_enabled": creation_results[
                            "velocity_tracking_enabled"
                        ],
                        "webhooks_created": creation_results["webhooks_created"],
                    },
                    "pipeline_configuration": {
                        "stages": [
                            {"name": s.get("name"), "position": i}
                            for i, s in enumerate(stages_config)
                        ],
                        "automation_enabled": bool(automation_rules),
                        "lead_scoring_integrated": lead_scoring_integration,
                        "velocity_tracking_enabled": velocity_tracking,
                    },
                    "automation_setup": {
                        "rules_created": creation_results["automation_rules_applied"],
                        "webhooks_configured": creation_results["webhooks_created"],
                        "scoring_integration": scoring_integration,
                        "velocity_tracking": velocity_setup,
                    },
                    "existing_leads_migrated": existing_leads_setup,
                    "optimization_recommendations": optimization_recommendations,
                    "estimated_monthly_deals": optimization_recommendations.get(
                        "monthly_deal_projection",
                        0,
                    ),
                    "predicted_conversion_rate": optimization_recommendations.get(
                        "conversion_rate", "15%"
                    ),
                    "setup_timestamp": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error creating sales pipeline: {e}")
            capture_exception(e)
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create sales pipeline",
            }

    @tool
    async def move_leads_between_stages(
        self,
        workspace_id: str,
        pipeline_id: str,
        stage_transitions: list[Dict[str, Any]],
        automation_triggers: Optional[Dict[str, Any]] = None,
        bulk_operations: bool = False,
    ) -> Dict[str, Any]:
        """Automate lead movement between pipeline stages based on triggers and conditions.

        Args:
            workspace_id: Target workspace ID
            pipeline_id: GHL pipeline ID
            stage_transitions: List of stage transition rules and conditions
            automation_triggers: Automated triggers for stage progression
            bulk_operations: Enable bulk stage transitions

        Returns:
            Dict with transition results, automation setup, and movement analytics

        """
        try:
            logger.info(
                f"Setting up automated lead stage transitions for pipeline {pipeline_id}",
            )

            # Validate inputs
            if not stage_transitions:
                return {
                    "success": False,
                    "error": "Stage transition rules are required",
                }

            if not self._validate_ghl_credentials():
                return {
                    "success": False,
                    "error": "Invalid GoHighLevel API credentials",
                }

            transition_results = {
                "automation_rules_created": 0,
                "leads_moved": 0,
                "manual_transitions_processed": 0,
                "bulk_operations_completed": 0,
                "webhooks_created": 0,
                "failed_transitions": 0,
                "transition_analytics": {},
            }

            # Validate pipeline exists
            pipeline_data = await self._get_pipeline_data(pipeline_id)
            if not pipeline_data["success"]:
                return {
                    "success": False,
                    "error": f"Pipeline {pipeline_id} not found or inaccessible",
                }

            pipeline_stages = pipeline_data["stages"]
            stage_map = {stage["name"]: stage["id"] for stage in pipeline_stages}

            # Process each transition rule
            for i, transition_config in enumerate(stage_transitions):
                try:
                    rule_name = transition_config.get(
                        "name",
                        f"Transition Rule {i + 1}",
                    )
                    from_stage = transition_config.get("from_stage")
                    to_stage = transition_config.get("to_stage")
                    conditions = transition_config.get("conditions", {})
                    trigger_type = transition_config.get("trigger_type", "manual")

                    # Validate stage names
                    if from_stage not in stage_map or to_stage not in stage_map:
                        logger.error(
                            f"Invalid stage names in rule '{rule_name}': {from_stage} -> {to_stage}",
                        )
                        transition_results["failed_transitions"] += 1
                        continue

                    from_stage_id = stage_map[from_stage]
                    to_stage_id = stage_map[to_stage]

                    # Get leads in the from_stage
                    leads_in_stage = await self._get_leads_in_pipeline_stage(
                        pipeline_id,
                        from_stage_id,
                    )

                    # Apply transition conditions
                    eligible_leads = []
                    for lead in leads_in_stage:
                        if await self._evaluate_transition_conditions(
                            lead,
                            conditions,
                            workspace_id,
                        ):
                            eligible_leads.append(lead)

                    # Process lead transitions
                    if trigger_type == "automatic" or bulk_operations:
                        # Automatic or bulk transitions
                        for lead in eligible_leads:
                            transition_result = await self._move_lead_to_stage(
                                lead["id"],
                                to_stage_id,
                                pipeline_id,
                                rule_name,
                            )
                            if transition_result["success"]:
                                transition_results["leads_moved"] += 1
                                if bulk_operations:
                                    transition_results["bulk_operations_completed"] += 1
                            else:
                                transition_results["failed_transitions"] += 1

                    # Create automation workflow for future transitions
                    if automation_triggers and trigger_type == "automatic":
                        workflow_result = await self._create_stage_transition_workflow(
                            workspace_id,
                            rule_name,
                            from_stage_id,
                            to_stage_id,
                            conditions,
                            automation_triggers.get(rule_name, {}),
                        )
                        if workflow_result["success"]:
                            transition_results["automation_rules_created"] += 1
                            transition_results["webhooks_created"] += (
                                workflow_result.get("webhooks_created", 0)
                            )

                    # Track transition analytics
                    transition_results["transition_analytics"][rule_name] = {
                        "from_stage": from_stage,
                        "to_stage": to_stage,
                        "eligible_leads": len(eligible_leads),
                        "leads_moved": len(
                            [
                                l
                                for l in eligible_leads
                                if trigger_type == "automatic" or bulk_operations
                            ],
                        ),
                        "trigger_type": trigger_type,
                        "conditions_count": len(conditions),
                    }

                    if trigger_type == "manual":
                        transition_results["manual_transitions_processed"] += 1

                except Exception as transition_error:
                    logger.error(
                        f"Error processing transition rule '{rule_name}': {transition_error}",
                    )
                    transition_results["failed_transitions"] += 1
                    continue

            # Setup real-time monitoring for stage transitions
            monitoring_setup = await self._setup_stage_transition_monitoring(
                workspace_id,
                pipeline_id,
                stage_transitions,
            )

            # Generate transition performance insights
            performance_insights = await self._generate_transition_performance_insights(
                transition_results,
                pipeline_stages,
                stage_transitions,
            )

            # Create database tracking record
            tracking_record = await self._create_stage_transition_tracking_record(
                workspace_id,
                pipeline_id,
                stage_transitions,
                transition_results,
            )

            increment_counter(
                "pipeline_stage_transitions",
                transition_results["leads_moved"],
            )

            return {
                "success": True,
                "data": {
                    "workspace_id": workspace_id,
                    "pipeline_id": pipeline_id,
                    "tracking_record_id": tracking_record.id
                    if tracking_record
                    else None,
                    "transition_summary": {
                        "rules_processed": len(stage_transitions),
                        "automation_rules_created": transition_results[
                            "automation_rules_created"
                        ],
                        "leads_moved": transition_results["leads_moved"],
                        "manual_transitions": transition_results[
                            "manual_transitions_processed"
                        ],
                        "bulk_operations": transition_results[
                            "bulk_operations_completed"
                        ],
                        "failed_transitions": transition_results["failed_transitions"],
                    },
                    "pipeline_stages": [
                        {"name": s["name"], "id": s["id"]} for s in pipeline_stages
                    ],
                    "transition_analytics": transition_results["transition_analytics"],
                    "automation_setup": {
                        "webhooks_created": transition_results["webhooks_created"],
                        "monitoring_enabled": monitoring_setup.get("success", False),
                        "real_time_updates": monitoring_setup.get(
                            "real_time_enabled",
                            False,
                        ),
                    },
                    "performance_insights": performance_insights,
                    "stage_conversion_rates": performance_insights.get(
                        "conversion_rates",
                        {},
                    ),
                    "bottleneck_stages": performance_insights.get("bottlenecks", []),
                    "optimization_recommendations": performance_insights.get(
                        "recommendations",
                        [],
                    ),
                    "setup_timestamp": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error setting up lead stage transitions: {e}")
            capture_exception(e)
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to setup automated lead stage transitions",
            }

    @tool
    async def track_pipeline_velocity(
        self,
        workspace_id: str,
        pipeline_id: str,
        tracking_config: Dict[str, Any] | None = None,
        real_time_monitoring: bool = True,
        historical_analysis_days: int = 90,
    ) -> Dict[str, Any]:
        """Track and analyze pipeline velocity with real-time monitoring and historical analysis.

        Args:
            workspace_id: Target workspace ID
            pipeline_id: GHL pipeline ID to track
            tracking_config: Configuration for velocity tracking metrics
            real_time_monitoring: Enable real-time velocity monitoring
            historical_analysis_days: Days of historical data to analyze

        Returns:
            Dict with velocity metrics, stage analysis, and performance insights

        """
        try:
            logger.info(
                f"Setting up pipeline velocity tracking for pipeline {pipeline_id}",
            )

            if not self._validate_ghl_credentials():
                return {
                    "success": False,
                    "error": "Invalid GoHighLevel API credentials",
                }

            # Get pipeline configuration
            pipeline_data = await self._get_pipeline_data(pipeline_id)
            if not pipeline_data["success"]:
                return {"success": False, "error": f"Pipeline {pipeline_id} not found"}

            pipeline_stages = pipeline_data["stages"]
            tracking_metrics = (
                tracking_config or await self._get_default_velocity_metrics()
            )

            velocity_results = {
                "overall_velocity": {},
                "stage_velocities": {},
                "conversion_rates": {},
                "bottleneck_analysis": {},
                "historical_trends": {},
                "real_time_setup": False,
            }

            # Analyze historical velocity data
            historical_data = await self._analyze_historical_pipeline_velocity(
                pipeline_id,
                historical_analysis_days,
                pipeline_stages,
            )

            # Calculate overall pipeline velocity
            overall_velocity = await self._calculate_overall_pipeline_velocity(
                pipeline_id,
                historical_data,
                pipeline_stages,
            )
            velocity_results["overall_velocity"] = {
                "average_days_to_close": overall_velocity.get("avg_days", 0),
                "median_days_to_close": overall_velocity.get("median_days", 0),
                "fastest_deal_days": overall_velocity.get("fastest", 0),
                "slowest_deal_days": overall_velocity.get("slowest", 0),
                "total_deals_analyzed": overall_velocity.get("total_deals", 0),
            }

            # Calculate stage-specific velocities
            for stage in pipeline_stages:
                stage_id = stage["id"]
                stage_name = stage["name"]

                stage_velocity = await self._calculate_stage_velocity(
                    pipeline_id,
                    stage_id,
                    historical_data,
                )

                velocity_results["stage_velocities"][stage_name] = {
                    "average_time_in_stage_days": stage_velocity.get("avg_days", 0),
                    "median_time_in_stage_days": stage_velocity.get("median_days", 0),
                    "deals_processed": stage_velocity.get("deals_count", 0),
                    "conversion_rate_to_next": stage_velocity.get(
                        "conversion_rate",
                        0.0,
                    ),
                }

                # Calculate conversion rates
                conversion_data = await self._calculate_stage_conversion_rates(
                    pipeline_id,
                    stage_id,
                    historical_data,
                )
                velocity_results["conversion_rates"][stage_name] = conversion_data

            # Identify bottlenecks
            bottleneck_analysis = await self._identify_pipeline_bottlenecks(
                velocity_results["stage_velocities"],
                velocity_results["conversion_rates"],
            )
            velocity_results["bottleneck_analysis"] = bottleneck_analysis

            # Analyze historical trends
            trends_analysis = await self._analyze_velocity_trends(
                pipeline_id,
                historical_analysis_days,
                pipeline_stages,
            )
            velocity_results["historical_trends"] = trends_analysis

            # Setup real-time monitoring
            monitoring_setup = {}
            if real_time_monitoring:
                monitoring_setup = await self._setup_real_time_velocity_monitoring(
                    workspace_id,
                    pipeline_id,
                    tracking_metrics,
                )
                velocity_results["real_time_setup"] = monitoring_setup.get(
                    "success", False
                )

            # Create velocity tracking dashboard
            dashboard_setup = await self._create_velocity_dashboard(
                workspace_id,
                pipeline_id,
                velocity_results,
                tracking_metrics,
            )

            # Generate optimization recommendations
            optimization_recommendations = (
                await self._generate_velocity_optimization_recommendations(
                    velocity_results,
                    bottleneck_analysis,
                    trends_analysis,
                )
            )

            # Create database tracking record
            tracking_record = await self._create_velocity_tracking_record(
                workspace_id,
                pipeline_id,
                velocity_results,
                tracking_config,
            )

            increment_counter("pipeline_velocity_tracking_setups")

            return {
                "success": True,
                "data": {
                    "workspace_id": workspace_id,
                    "pipeline_id": pipeline_id,
                    "tracking_record_id": tracking_record.id
                    if tracking_record
                    else None,
                    "velocity_summary": {
                        "average_deal_days": velocity_results["overall_velocity"].get(
                            "average_days_to_close",
                            0,
                        ),
                        "total_stages": len(pipeline_stages),
                        "deals_analyzed": velocity_results["overall_velocity"].get(
                            "total_deals_analyzed",
                            0,
                        ),
                        "bottlenecks_identified": len(
                            velocity_results["bottleneck_analysis"].get(
                                "bottleneck_stages",
                                [],
                            )
                        ),
                    },
                    "pipeline_stages": [
                        {"name": s["name"], "id": s["id"]} for s in pipeline_stages
                    ],
                    "velocity_metrics": velocity_results,
                    "optimization_recommendations": optimization_recommendations,
                    "dashboard_setup": dashboard_setup,
                    "monitoring_configuration": {
                        "real_time_enabled": velocity_results["real_time_setup"],
                        "historical_analysis_days": historical_analysis_days,
                        "tracking_metrics": list(tracking_metrics.keys())
                        if isinstance(tracking_metrics, dict)
                        else [],
                    },
                    "setup_timestamp": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error tracking pipeline velocity: {e}")
            capture_exception(e)
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to setup pipeline velocity tracking",
            }

    # Pipeline Helper Methods
    async def _get_pipeline_data(self, pipeline_id: str) -> dict[str, Any]:
        """Get pipeline data from GHL API"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/pipelines/{pipeline_id}",
                    headers=self.headers,
                    timeout=30,
                )

                if response.is_success:
                    pipeline_data = response.json()
                    return {
                        "success": True,
                        "stages": pipeline_data.get("stages", []),
                        "name": pipeline_data.get("name", ""),
                        "id": pipeline_data.get("id", pipeline_id),
                    }
                else:
                    return {
                        "success": False,
                        "error": f"Pipeline not found: {response.text}",
                    }
        except Exception as e:
            logger.error(f"Error getting pipeline data: {e}")
            return {"success": False, "error": str(e)}

    async def _get_leads_in_pipeline_stage(
        self,
        pipeline_id: str,
        stage_id: str,
    ) -> List[Dict]:
        """Get leads in a specific pipeline stage"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/opportunities",
                    headers=self.headers,
                    params={
                        "pipelineId": pipeline_id,
                        "stageId": stage_id,
                        "locationId": self.location_id,
                    },
                    timeout=30,
                )

                if response.is_success:
                    opportunities_data = response.json()
                    return opportunities_data.get("opportunities", [])
                return []
        except Exception as e:
            logger.error(f"Error getting leads in stage: {e}")
            return []

    async def _evaluate_transition_conditions(
        self, lead: dict, conditions: Dict, workspace_id: str
    ) -> bool:
        """Evaluate if a lead meets transition conditions"""
        try:
            # Simple condition evaluation - in practice this would be more complex

            # Score-based conditions
            if "min_lead_score" in conditions:
                lead_score = lead.get("lead_score", 0)
                if lead_score < conditions["min_lead_score"]:
                    return False

            # Tag-based conditions
            if "required_tags" in conditions:
                lead_tags = lead.get("tags", [])
                required_tags = conditions["required_tags"]
                if not all(tag in lead_tags for tag in required_tags):
                    return False

            # Time-based conditions
            if "days_in_stage" in conditions:
                days_in_stage = lead.get("days_in_current_stage", 0)
                if days_in_stage < conditions["days_in_stage"]:
                    return False

            return True
        except Exception as e:
            logger.error(f"Error evaluating transition conditions: {e}")
            return False

    async def _move_lead_to_stage(
        self,
        lead_id: str,
        stage_id: str,
        pipeline_id: str,
        rule_name: str,
    ) -> Dict[str, Any]:
        """Move a lead to a different pipeline stage"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.patch(
                    f"{self.base_url}/opportunities/{lead_id}",
                    headers=self.headers,
                    json={"stageId": stage_id, "pipelineId": pipeline_id},
                    timeout=30,
                )

                if response.is_success:
                    logger.info(
                        f"Moved lead {lead_id} to stage {stage_id} via rule '{rule_name}'",
                    )
                    return {
                        "success": True,
                        "lead_id": lead_id,
                        "new_stage_id": stage_id,
                    }
                else:
                    return {"success": False, "error": response.text}
        except Exception as e:
            logger.error(f"Error moving lead to stage: {e}")
            return {"success": False, "error": str(e)}

    async def _get_default_velocity_metrics(self) -> dict[str, Any]:
        """Get default velocity tracking metrics"""
        return {
            "stage_duration": True,
            "conversion_rates": True,
            "deal_velocity": True,
            "bottleneck_detection": True,
            "trend_analysis": True,
            "forecasting": True,
        }
