"""GHL Lead Management Module

Handles lead tagging, scoring, segmentation, and behavioral analysis.
Provides comprehensive lead management with ML-based scoring and automation.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx
from langchain_core.tools import tool
from loguru import logger
from sqlalchemy import and_, desc, select

from core.config import settings
from core.monitoring import capture_exception, increment_counter
from models.ghl_integration import GHLContact, GHLMessage

from .base import (
    BaseGHLAgent, LeadBehavior, TagRule, LeadScore, SegmentConfiguration,
    LeadScoringCriteria, ML_AVAILABLE
)


class GHLLeadsAgent(BaseGHLAgent):
    """Lead management agent for GHL integration"""

    @tool
    async def auto_tag_based_on_behavior(
        self,
        workspace_id: str,
        behavior_tracking_config: Dict[str, Any],
        real_time_processing: bool = True,
        batch_processing: bool = True,
        time_window_hours: int = 24
    ) -> Dict[str, Any]:
        """
        Automatically tag leads based on their behavioral actions and engagement patterns.
        
        Args:
            workspace_id: Target workspace ID
            behavior_tracking_config: Configuration for behavior tracking and tagging rules
            real_time_processing: Enable real-time behavior processing
            batch_processing: Enable batch processing of historical behaviors
            time_window_hours: Time window for behavior analysis (hours)
            
        Returns:
            Dict with tagging results, behaviors processed, and automation status
        """
        try:
            logger.info(f"Setting up auto-tagging based on behavior for workspace {workspace_id}")
            
            # Validate inputs
            if not behavior_tracking_config:
                return {
                    "success": False,
                    "error": "Behavior tracking configuration is required"
                }
            
            if not self._validate_ghl_credentials():
                return {
                    "success": False,
                    "error": "Invalid GoHighLevel API credentials"
                }
            
            tagging_rules = behavior_tracking_config.get("tagging_rules", [])
            if not tagging_rules:
                return {
                    "success": False,
                    "error": "At least one tagging rule must be configured"
                }
            
            processing_results = {
                "contacts_processed": 0,
                "tags_applied": 0,
                "behaviors_analyzed": 0,
                "rules_processed": len(tagging_rules),
                "automation_actions": [],
                "errors": []
            }
            
            # Process batch behaviors if enabled
            if batch_processing:
                batch_results = await self._process_historical_behaviors(
                    workspace_id, tagging_rules, time_window_hours
                )
                processing_results["contacts_processed"] += batch_results["contacts_processed"]
                processing_results["tags_applied"] += batch_results["tags_applied"]
                processing_results["behaviors_analyzed"] += batch_results["behaviors_analyzed"]
                processing_results["automation_actions"].extend(batch_results["actions"])
            
            # Setup real-time behavior processing
            if real_time_processing:
                realtime_setup = await self._setup_realtime_behavior_tagging(
                    workspace_id, tagging_rules
                )
                processing_results["automation_actions"].extend(realtime_setup.get("webhooks_created", []))
            
            # Apply tagging rules to existing contacts
            for rule_config in tagging_rules:
                try:
                    rule_name = rule_config.get("name", "Unnamed Rule")
                    behavior_triggers = rule_config.get("behavior_triggers", [])
                    tag_to_apply = rule_config.get("tag_to_apply")
                    conditions = rule_config.get("conditions", {})
                    
                    if not tag_to_apply:
                        processing_results["errors"].append(f"Rule '{rule_name}': No tag specified")
                        continue
                    
                    # Process contacts matching behavior criteria
                    matching_contacts = await self._find_contacts_by_behavior(
                        workspace_id, behavior_triggers, conditions, time_window_hours
                    )
                    
                    # Apply tags to matching contacts
                    for contact in matching_contacts:
                        try:
                            contact_id = contact.get("id")
                            if not contact_id:
                                continue
                            
                            # Check if contact already has this tag
                            existing_tags = contact.get("tags", [])
                            if tag_to_apply in existing_tags:
                                continue
                            
                            # Apply tag via GHL API
                            tag_result = await self._apply_contact_tag(contact_id, tag_to_apply)
                            if tag_result["success"]:
                                processing_results["tags_applied"] += 1
                                processing_results["automation_actions"].append(
                                    f"Applied tag '{tag_to_apply}' to contact {contact_id} via rule '{rule_name}'"
                                )
                            else:
                                processing_results["errors"].append(
                                    f"Failed to apply tag to contact {contact_id}: {tag_result.get('error')}"
                                )
                                
                        except Exception as contact_error:
                            processing_results["errors"].append(
                                f"Error processing contact {contact.get('id', 'unknown')}: {str(contact_error)}"
                            )
                            continue
                    
                    processing_results["contacts_processed"] += len(matching_contacts)
                    
                except Exception as rule_error:
                    logger.error(f"Error processing tagging rule '{rule_name}': {rule_error}")
                    processing_results["errors"].append(f"Rule '{rule_name}' error: {str(rule_error)}")
                    continue
            
            # Create database tracking record
            tracking_record = await self._create_behavior_tracking_record(
                workspace_id, behavior_tracking_config, processing_results
            )
            
            # Setup performance monitoring
            monitoring_setup = await self._setup_behavior_monitoring(
                workspace_id, tagging_rules, real_time_processing
            )
            
            # Generate insights and recommendations
            behavior_insights = await self._generate_behavior_insights(
                workspace_id, processing_results, time_window_hours
            )
            
            increment_counter("behavior_based_tags_applied", processing_results["tags_applied"])
            
            return {
                "success": True,
                "data": {
                    "workspace_id": workspace_id,
                    "tracking_record_id": tracking_record.id if tracking_record else None,
                    "processing_summary": {
                        "contacts_processed": processing_results["contacts_processed"],
                        "tags_applied": processing_results["tags_applied"],
                        "behaviors_analyzed": processing_results["behaviors_analyzed"],
                        "rules_processed": processing_results["rules_processed"],
                        "errors_encountered": len(processing_results["errors"])
                    },
                    "configuration": {
                        "real_time_processing": real_time_processing,
                        "batch_processing": batch_processing,
                        "time_window_hours": time_window_hours,
                        "tagging_rules_count": len(tagging_rules)
                    },
                    "automation_actions": processing_results["automation_actions"][:50],  # Limit output
                    "monitoring_setup": monitoring_setup,
                    "behavior_insights": behavior_insights,
                    "performance_metrics": {
                        "tagging_success_rate": (processing_results["tags_applied"] / max(1, processing_results["contacts_processed"])) * 100,
                        "error_rate": (len(processing_results["errors"]) / max(1, processing_results["contacts_processed"])) * 100,
                        "processing_efficiency": processing_results["behaviors_analyzed"] / max(1, processing_results["contacts_processed"])
                    },
                    "errors": processing_results["errors"][:10],  # Limit error details
                    "setup_timestamp": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error in auto-tagging based on behavior: {e}")
            capture_exception(e)
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to setup behavior-based auto-tagging"
            }

    @tool
    async def create_dynamic_tag_rules(
        self,
        workspace_id: str,
        tag_rules: List[Dict[str, Any]],
        priority_system: bool = True,
        conflict_resolution: str = "highest_priority",
        auto_activation: bool = True
    ) -> Dict[str, Any]:
        """
        Create dynamic tag rules that automatically apply tags based on complex conditions and behaviors.
        
        Args:
            workspace_id: Target workspace ID
            tag_rules: List of tag rule configurations
            priority_system: Enable priority-based rule execution
            conflict_resolution: How to handle conflicting rules (highest_priority/all_apply/first_match)
            auto_activation: Automatically activate rules after creation
            
        Returns:
            Dict with rule creation results, validation status, and activation details
        """
        try:
            logger.info(f"Creating dynamic tag rules for workspace {workspace_id}")
            
            # Validate inputs
            if not tag_rules or len(tag_rules) == 0:
                return {
                    "success": False,
                    "error": "At least one tag rule must be provided"
                }
            
            if not self._validate_ghl_credentials():
                return {
                    "success": False,
                    "error": "Invalid GoHighLevel API credentials"
                }
            
            rule_creation_results = {
                "rules_created": 0,
                "rules_activated": 0,
                "rules_failed": 0,
                "validation_errors": [],
                "ghl_workflows_created": [],
                "database_records": [],
                "priority_conflicts": 0
            }
            
            # Validate and process each rule
            validated_rules = []
            for i, rule_config in enumerate(tag_rules):
                try:
                    # Validate rule configuration
                    validation_result = await self._validate_tag_rule(rule_config)
                    if not validation_result["valid"]:
                        rule_creation_results["validation_errors"].extend(validation_result["errors"])
                        rule_creation_results["rules_failed"] += 1
                        continue
                    
                    # Create TagRule object
                    tag_rule = TagRule(
                        name=rule_config.get("name", f"Rule {i+1}"),
                        behavior_triggers=[LeadBehavior(b) for b in rule_config.get("behavior_triggers", [])],
                        conditions=rule_config.get("conditions", {}),
                        tag_to_apply=rule_config.get("tag_to_apply"),
                        priority=rule_config.get("priority", 1),
                        active=auto_activation
                    )
                    
                    validated_rules.append(tag_rule)
                    
                except Exception as validation_error:
                    logger.error(f"Rule validation failed for rule {i+1}: {validation_error}")
                    rule_creation_results["validation_errors"].append(f"Rule {i+1}: {str(validation_error)}")
                    rule_creation_results["rules_failed"] += 1
                    continue
            
            if not validated_rules:
                return {
                    "success": False,
                    "error": "No valid rules to create",
                    "validation_errors": rule_creation_results["validation_errors"]
                }
            
            # Handle priority conflicts if enabled
            if priority_system:
                conflict_analysis = await self._analyze_rule_conflicts(validated_rules, conflict_resolution)
                rule_creation_results["priority_conflicts"] = conflict_analysis["conflicts_found"]
                validated_rules = conflict_analysis["resolved_rules"]
            
            # Create GHL workflows for each rule
            for tag_rule in validated_rules:
                try:
                    # Create GHL workflow for the rule
                    workflow_result = await self._create_tag_rule_workflow(workspace_id, tag_rule)
                    
                    if workflow_result["success"]:
                        ghl_workflow_id = workflow_result["workflow_id"]
                        rule_creation_results["ghl_workflows_created"].append({
                            "rule_name": tag_rule.name,
                            "workflow_id": ghl_workflow_id,
                            "tag": tag_rule.tag_to_apply
                        })
                        
                        # Create database record
                        db_record = await self._create_tag_rule_database_record(
                            workspace_id, tag_rule, ghl_workflow_id
                        )
                        
                        if db_record:
                            rule_creation_results["database_records"].append(db_record.id)
                            rule_creation_results["rules_created"] += 1
                            
                            if tag_rule.active:
                                rule_creation_results["rules_activated"] += 1
                        else:
                            rule_creation_results["rules_failed"] += 1
                    else:
                        logger.error(f"Failed to create GHL workflow for rule '{tag_rule.name}': {workflow_result.get('error')}")
                        rule_creation_results["rules_failed"] += 1
                        rule_creation_results["validation_errors"].append(
                            f"Workflow creation failed for rule '{tag_rule.name}': {workflow_result.get('error')}"
                        )
                        
                except Exception as rule_error:
                    logger.error(f"Error creating rule '{tag_rule.name}': {rule_error}")
                    rule_creation_results["rules_failed"] += 1
                    rule_creation_results["validation_errors"].append(f"Rule '{tag_rule.name}': {str(rule_error)}")
                    continue
            
            # Setup rule monitoring and analytics
            monitoring_setup = await self._setup_tag_rule_monitoring(workspace_id, validated_rules)
            
            # Generate rule performance predictions
            performance_predictions = await self._predict_tag_rule_performance(validated_rules, workspace_id)
            
            increment_counter("dynamic_tag_rules_created", rule_creation_results["rules_created"])
            
            return {
                "success": True,
                "data": {
                    "workspace_id": workspace_id,
                    "rule_creation_summary": {
                        "total_rules_submitted": len(tag_rules),
                        "rules_created": rule_creation_results["rules_created"],
                        "rules_activated": rule_creation_results["rules_activated"],
                        "rules_failed": rule_creation_results["rules_failed"],
                        "validation_errors": len(rule_creation_results["validation_errors"])
                    },
                    "configuration": {
                        "priority_system_enabled": priority_system,
                        "conflict_resolution_strategy": conflict_resolution,
                        "auto_activation_enabled": auto_activation,
                        "priority_conflicts_resolved": rule_creation_results["priority_conflicts"]
                    },
                    "created_workflows": rule_creation_results["ghl_workflows_created"],
                    "database_record_ids": rule_creation_results["database_records"],
                    "monitoring_setup": monitoring_setup,
                    "performance_predictions": performance_predictions,
                    "estimated_monthly_tags": performance_predictions.get("monthly_tag_applications", 0),
                    "predicted_accuracy": performance_predictions.get("accuracy_rate", "85%"),
                    "validation_errors": rule_creation_results["validation_errors"][:20],  # Limit output
                    "setup_timestamp": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error creating dynamic tag rules: {e}")
            capture_exception(e)
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create dynamic tag rules"
            }

    @tool
    async def segment_contacts_by_behavior(
        self,
        workspace_id: str,
        segmentation_config: Dict[str, Any],
        real_time_updates: bool = True,
        historical_analysis_days: int = 90,
        create_ghl_segments: bool = True
    ) -> Dict[str, Any]:
        """
        Create dynamic contact segments based on behavioral patterns and engagement data.
        
        Args:
            workspace_id: Target workspace ID
            segmentation_config: Configuration for behavioral segmentation rules
            real_time_updates: Enable real-time segment updates
            historical_analysis_days: Days of historical data to analyze
            create_ghl_segments: Create actual segments in GHL CRM
            
        Returns:
            Dict with segmentation results, segment analytics, and automation setup
        """
        try:
            logger.info(f"Segmenting contacts by behavior for workspace {workspace_id}")
            
            # Validate inputs
            if not segmentation_config:
                return {
                    "success": False,
                    "error": "Segmentation configuration is required"
                }
            
            if not self._validate_ghl_credentials():
                return {
                    "success": False,
                    "error": "Invalid GoHighLevel API credentials"
                }
            
            segment_definitions = segmentation_config.get("segments", [])
            if not segment_definitions:
                return {
                    "success": False,
                    "error": "At least one segment definition must be provided"
                }
            
            segmentation_results = {
                "segments_created": 0,
                "total_contacts_segmented": 0,
                "segment_distributions": {},
                "behavioral_patterns_found": 0,
                "automation_rules_created": 0,
                "ghl_segments": []
            }
            
            # Analyze historical behavioral data
            historical_analysis = await self._analyze_historical_behavior_patterns(
                workspace_id, historical_analysis_days
            )
            
            # Process each segment definition
            for segment_config in segment_definitions:
                try:
                    segment_name = segment_config.get("name", "Unnamed Segment")
                    behavior_criteria = segment_config.get("behavior_criteria", {})
                    
                    # Create SegmentConfiguration object
                    segment_obj = SegmentConfiguration(
                        name=segment_name,
                        criteria=behavior_criteria,
                        score_threshold=segment_config.get("score_threshold"),
                        behavior_requirements=[LeadBehavior(b) for b in segment_config.get("required_behaviors", [])],
                        time_window_days=segment_config.get("time_window_days", 30),
                        auto_update=real_time_updates
                    )
                    
                    # Find contacts matching segment criteria
                    matching_contacts = await self._find_contacts_by_segment_criteria(
                        workspace_id, segment_obj, historical_analysis
                    )
                    
                    # Create segment in GHL if requested
                    ghl_segment_id = None
                    if create_ghl_segments and matching_contacts:
                        ghl_result = await self._create_ghl_contact_segment(
                            segment_name, matching_contacts, segment_obj.criteria
                        )
                        if ghl_result["success"]:
                            ghl_segment_id = ghl_result["segment_id"]
                            segmentation_results["ghl_segments"].append({
                                "name": segment_name,
                                "segment_id": ghl_segment_id,
                                "contact_count": len(matching_contacts)
                            })
                    
                    # Apply segment tags to contacts
                    segment_tag = f"segment_{segment_name.lower().replace(' ', '_')}"
                    tags_applied = 0
                    for contact in matching_contacts:
                        contact_id = contact.get("id")
                        if contact_id:
                            tag_result = await self._apply_contact_tag(contact_id, segment_tag)
                            if tag_result["success"]:
                                tags_applied += 1
                    
                    # Create database record for segment
                    segment_record = await self._create_segment_database_record(
                        workspace_id, segment_obj, ghl_segment_id, len(matching_contacts)
                    )
                    
                    # Setup automation for segment updates
                    if real_time_updates:
                        automation_result = await self._setup_segment_automation(
                            workspace_id, segment_obj, ghl_segment_id
                        )
                        if automation_result["success"]:
                            segmentation_results["automation_rules_created"] += 1
                    
                    segmentation_results["segments_created"] += 1
                    segmentation_results["total_contacts_segmented"] += len(matching_contacts)
                    segmentation_results["segment_distributions"][segment_name] = {
                        "contact_count": len(matching_contacts),
                        "percentage": (len(matching_contacts) / max(1, historical_analysis.get("total_contacts", 1))) * 100,
                        "tags_applied": tags_applied,
                        "ghl_segment_id": ghl_segment_id
                    }
                    
                except Exception as segment_error:
                    logger.error(f"Error processing segment '{segment_name}': {segment_error}")
                    continue
            
            # Identify behavioral patterns across segments
            pattern_analysis = await self._identify_cross_segment_patterns(
                workspace_id, segment_definitions, historical_analysis
            )
            segmentation_results["behavioral_patterns_found"] = len(pattern_analysis.get("patterns", []))
            
            # Generate segmentation insights and recommendations
            insights = await self._generate_segmentation_insights(
                segmentation_results, pattern_analysis, historical_analysis
            )
            
            increment_counter("behavioral_segments_created", segmentation_results["segments_created"])
            
            return {
                "success": True,
                "data": {
                    "workspace_id": workspace_id,
                    "segmentation_summary": {
                        "segments_created": segmentation_results["segments_created"],
                        "total_contacts_segmented": segmentation_results["total_contacts_segmented"],
                        "behavioral_patterns_identified": segmentation_results["behavioral_patterns_found"],
                        "automation_rules_created": segmentation_results["automation_rules_created"]
                    },
                    "segment_distributions": segmentation_results["segment_distributions"],
                    "ghl_segments_created": segmentation_results["ghl_segments"],
                    "historical_analysis": {
                        "analysis_period_days": historical_analysis_days,
                        "total_contacts_analyzed": historical_analysis.get("total_contacts", 0),
                        "behavioral_events_processed": historical_analysis.get("events_processed", 0),
                        "top_behaviors": historical_analysis.get("top_behaviors", [])
                    },
                    "configuration": {
                        "real_time_updates_enabled": real_time_updates,
                        "ghl_segments_created": create_ghl_segments,
                        "historical_analysis_days": historical_analysis_days
                    },
                    "pattern_analysis": pattern_analysis,
                    "insights_and_recommendations": insights,
                    "setup_timestamp": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error in behavioral segmentation: {e}")
            capture_exception(e)
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to segment contacts by behavior"
            }

    @tool
    async def implement_lead_scoring(
        self,
        workspace_id: str,
        scoring_config: Dict[str, Any],
        use_machine_learning: bool = True,
        real_time_scoring: bool = True,
        historical_training_days: int = 180
    ) -> Dict[str, Any]:
        """
        Implement intelligent lead scoring system using machine learning and behavioral analysis.
        
        Args:
            workspace_id: Target workspace ID
            scoring_config: Configuration for lead scoring criteria and weights
            use_machine_learning: Enable ML-based predictive scoring
            real_time_scoring: Enable real-time score updates
            historical_training_days: Days of historical data for ML training
            
        Returns:
            Dict with scoring implementation results, model performance, and automation setup
        """
        try:
            logger.info(f"Implementing lead scoring system for workspace {workspace_id}")
            
            # Validate inputs
            if not scoring_config:
                return {
                    "success": False,
                    "error": "Lead scoring configuration is required"
                }
            
            if not self._validate_ghl_credentials():
                return {
                    "success": False,
                    "error": "Invalid GoHighLevel API credentials"
                }
            
            scoring_criteria = scoring_config.get("scoring_criteria", {})
            if not scoring_criteria:
                return {
                    "success": False,
                    "error": "Scoring criteria must be defined"
                }
            
            implementation_results = {
                "contacts_scored": 0,
                "ml_model_trained": False,
                "scoring_rules_created": 0,
                "automation_workflows_created": 0,
                "average_score": 0.0,
                "score_distribution": {},
                "model_accuracy": 0.0
            }
            
            # Prepare training data for ML model
            training_data = None
            if use_machine_learning and self.lead_scoring_model is not None:
                training_data = await self._prepare_lead_scoring_training_data(
                    workspace_id, historical_training_days
                )
                
                if training_data and len(training_data["features"]) > 100:  # Minimum data requirement
                    # Train the ML model
                    ml_results = await self._train_lead_scoring_model(
                        training_data["features"], 
                        training_data["labels"],
                        training_data["feature_names"]
                    )
                    implementation_results["ml_model_trained"] = ml_results["success"]
                    implementation_results["model_accuracy"] = ml_results.get("accuracy", 0.0)
                else:
                    logger.warning("Insufficient training data for ML model, using rule-based scoring")
                    use_machine_learning = False
            
            # Get all contacts for scoring
            contacts = await self._get_all_workspace_contacts(workspace_id)
            total_scores = 0
            score_ranges = {"0-20": 0, "21-40": 0, "41-60": 0, "61-80": 0, "81-100": 0}
            
            # Score each contact
            for contact in contacts:
                try:
                    contact_id = contact.get("id")
                    if not contact_id:
                        continue
                    
                    # Calculate lead score
                    if use_machine_learning and implementation_results["ml_model_trained"]:
                        score_result = await self._calculate_ml_lead_score(contact, training_data["feature_names"])
                    else:
                        score_result = await self._calculate_rule_based_lead_score(contact, scoring_criteria)
                    
                    if score_result["success"]:
                        total_score = score_result["score"]
                        score_breakdown = score_result["breakdown"]
                        
                        # Create LeadScore object
                        lead_score = LeadScore(
                            contact_id=contact_id,
                            total_score=total_score,
                            demographic_score=score_breakdown.get("demographic", 0.0),
                            behavioral_score=score_breakdown.get("behavioral", 0.0),
                            engagement_score=score_breakdown.get("engagement", 0.0),
                            created_at=datetime.now(UTC),
                            factors=score_breakdown.get("factors", {})
                        )
                        
                        # Store score in database
                        await self._store_lead_score(workspace_id, lead_score)
                        
                        # Update contact in GHL with score
                        await self._update_contact_lead_score(contact_id, total_score)
                        
                        # Apply score-based tags
                        await self._apply_score_based_tags(contact_id, total_score, scoring_config)
                        
                        implementation_results["contacts_scored"] += 1
                        total_scores += total_score
                        
                        # Update score distribution
                        if total_score <= 20:
                            score_ranges["0-20"] += 1
                        elif total_score <= 40:
                            score_ranges["21-40"] += 1
                        elif total_score <= 60:
                            score_ranges["41-60"] += 1
                        elif total_score <= 80:
                            score_ranges["61-80"] += 1
                        else:
                            score_ranges["81-100"] += 1
                    
                except Exception as contact_error:
                    logger.error(f"Error scoring contact {contact_id}: {contact_error}")
                    continue
            
            # Calculate average score
            if implementation_results["contacts_scored"] > 0:
                implementation_results["average_score"] = total_scores / implementation_results["contacts_scored"]
            
            implementation_results["score_distribution"] = score_ranges
            
            # Create scoring automation workflows
            if real_time_scoring:
                automation_results = await self._setup_real_time_lead_scoring(
                    workspace_id, scoring_criteria, use_machine_learning
                )
                implementation_results["automation_workflows_created"] = automation_results.get("workflows_created", 0)
            
            # Create scoring rules in database
            scoring_rules_created = await self._create_lead_scoring_rules(
                workspace_id, scoring_config, use_machine_learning
            )
            implementation_results["scoring_rules_created"] = scoring_rules_created
            
            # Generate scoring insights and recommendations
            scoring_insights = await self._generate_lead_scoring_insights(
                implementation_results, scoring_criteria, contacts
            )
            
            increment_counter("lead_scores_calculated", implementation_results["contacts_scored"])
            
            return {
                "success": True,
                "data": {
                    "workspace_id": workspace_id,
                    "implementation_summary": {
                        "contacts_scored": implementation_results["contacts_scored"],
                        "average_lead_score": round(implementation_results["average_score"], 2),
                        "ml_model_trained": implementation_results["ml_model_trained"],
                        "model_accuracy": f"{implementation_results['model_accuracy']:.1%}" if implementation_results["ml_model_trained"] else "N/A",
                        "scoring_rules_created": implementation_results["scoring_rules_created"],
                        "automation_workflows": implementation_results["automation_workflows_created"]
                    },
                    "score_distribution": implementation_results["score_distribution"],
                    "configuration": {
                        "machine_learning_enabled": use_machine_learning,
                        "real_time_scoring_enabled": real_time_scoring,
                        "historical_training_days": historical_training_days,
                        "scoring_criteria_count": len(scoring_criteria)
                    },
                    "model_performance": {
                        "accuracy": implementation_results["model_accuracy"],
                        "training_data_size": len(training_data["features"]) if training_data else 0,
                        "feature_count": len(training_data["feature_names"]) if training_data else 0
                    } if use_machine_learning else {},
                    "scoring_insights": scoring_insights,
                    "top_scoring_factors": scoring_insights.get("top_factors", []),
                    "recommendations": scoring_insights.get("recommendations", []),
                    "setup_timestamp": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error implementing lead scoring: {e}")
            capture_exception(e)
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to implement lead scoring system"
            }

    # Lead Management Helper Methods
    async def _process_historical_behaviors(self, workspace_id: str, tagging_rules: List[Dict], time_window_hours: int) -> Dict[str, Any]:
        """Process historical behavioral data for tagging"""
        try:
            results = {"contacts_processed": 0, "tags_applied": 0, "behaviors_analyzed": 0, "actions": []}
            
            # Query historical behavioral data from database
            cutoff_time = datetime.now(UTC) - timedelta(hours=time_window_hours)
            
            # This would typically query from a behavioral events table
            # For now, simulate with basic contact activity analysis
            contacts = await self._get_all_workspace_contacts(workspace_id)
            
            for contact in contacts:
                contact_id = contact.get("id")
                if not contact_id:
                    continue
                
                # Analyze contact behaviors (simplified)
                behaviors = await self._analyze_contact_behaviors(contact_id, cutoff_time)
                results["behaviors_analyzed"] += len(behaviors)
                
                # Apply matching tagging rules
                for rule in tagging_rules:
                    if await self._contact_matches_rule(contact, behaviors, rule):
                        tag_result = await self._apply_contact_tag(contact_id, rule["tag_to_apply"])
                        if tag_result["success"]:
                            results["tags_applied"] += 1
                            results["actions"].append(f"Applied tag '{rule['tag_to_apply']}' to contact {contact_id}")
                
                results["contacts_processed"] += 1
            
            return results
            
        except Exception as e:
            logger.error(f"Error processing historical behaviors: {e}")
            return {"contacts_processed": 0, "tags_applied": 0, "behaviors_analyzed": 0, "actions": []}

    async def _apply_contact_tag(self, contact_id: str, tag: str) -> Dict[str, Any]:
        """Apply contact tag to a specific contact"""
        try:
            # Apply tag via GHL API
            success = await self._add_contact_tag(contact_id, tag)
            return {"success": success, "tag": tag, "contact_id": contact_id}
        except Exception as e:
            logger.error(f"Error applying tag {tag} to contact {contact_id}: {e}")
            return {"success": False, "error": str(e)}

    async def _get_all_workspace_contacts(self, workspace_id: str) -> List[Dict]:
        """Get all contacts for a workspace from GHL"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/contacts",
                    headers=self.headers,
                    params={
                        "locationId": self.location_id,
                        "limit": 1000  # Adjust as needed
                    },
                    timeout=30
                )
                
                if response.is_success:
                    return response.json().get("contacts", [])
                return []
        except Exception as e:
            logger.error(f"Failed to get workspace contacts: {e}")
            return []

    async def _analyze_contact_behaviors(self, contact_id: str, cutoff_time: datetime) -> List[Dict]:
        """Analyze contact behaviors since cutoff time"""
        try:
            # Get contact details to check tags (simplified behavior analysis)
            contact = await self._get_contact_details(contact_id)
            behaviors = []
            
            if contact:
                tags = contact.get("tags", [])
                if "email_opened" in tags:
                    behaviors.append({"type": "email_opened", "timestamp": datetime.now(UTC)})
                if "sms_replied" in tags:
                    behaviors.append({"type": "sms_replied", "timestamp": datetime.now(UTC)})
                if "website_visited" in tags:
                    behaviors.append({"type": "website_visited", "timestamp": datetime.now(UTC)})
            
            return behaviors
        except Exception as e:
            logger.error(f"Error analyzing contact behaviors: {e}")
            return []

    async def _contact_matches_rule(self, contact: Dict, behaviors: List[Dict], rule: Dict) -> bool:
        """Check if contact matches tagging rule criteria"""
        try:
            behavior_triggers = rule.get("behavior_triggers", [])
            conditions = rule.get("conditions", {})
            
            # Check if contact has performed required behaviors
            contact_behaviors = [b["type"] for b in behaviors]
            required_behaviors_met = all(
                behavior in contact_behaviors for behavior in behavior_triggers
            )
            
            # Check additional conditions
            return self._evaluate_behavior_conditions(contact, behaviors, behavior_triggers, conditions)
        except Exception as e:
            logger.error(f"Error checking rule match: {e}")
            return False