"""Base Automation Agent - Foundation for workflow automation agents.

This module contains the BaseAutomationAgent class which extends
BaseMarketingAgent with automation-specific functionality like workflow
management, trigger handling, and action execution.
"""

from datetime import UTC, datetime
from typing import Any, Optional

# Optional dependencies with fallbacks
try:
    from loguru import logger
except ImportError:
    import logging

    logger = logging.getLogger(__name__)

from .base_marketing_agent import BaseMarketingAgent


class BaseAutomationAgent(BaseMarketingAgent):
    """Base class for automation and workflow agents."""

    def __init__(
        self,
        name: str,
        specialty: str,
        tools: list | None = None,
        temperature: float = 0.2,  # Low temperature for consistent automation
        session: Optional = None,
    ):
        """Initialize the base automation agent.

        Args:
            name: Agent name
            specialty: Agent specialization description
            tools: List of tools for the agent
            temperature: LLM temperature setting
            session: Database session

        """
        super().__init__(
            name=name,
            specialty=specialty,
            tools=tools,
            temperature=temperature,
            agent_category="automation",
            session=session,
        )

        # Automation-specific metrics
        self.automation_metrics = {
            "workflows_created": 0,
            "workflows_executed": 0,
            "triggers_activated": 0,
            "actions_performed": 0,
            "success_rate": 1.0,
            "avg_execution_time": 0.0,
            "automation_errors": 0,
        }

        # Workflow management
        self.active_workflows = {}
        self.workflow_templates = {}
        self.trigger_handlers = {}

        # Supported trigger types
        self.trigger_types = {
            "time_based": "Schedule-based triggers",
            "event_based": "Event-driven triggers",
            "condition_based": "Condition-based triggers",
            "webhook": "Webhook triggers",
            "manual": "Manual triggers",
        }

        # Supported action types
        self.action_types = {
            "send_email": "Send email action",
            "send_sms": "Send SMS action",
            "update_record": "Update database record",
            "create_task": "Create task/reminder",
            "api_call": "Make API call",
            "tag_contact": "Add/remove tags",
            "move_stage": "Move through pipeline stages",
            "conditional": "Conditional logic action",
        }

        logger.info("Automation agent %s initialized", name)

    async def create_workflow(
        self,
        workflow_name: str,
        triggers: list[dict[str, Any]],
        actions: list[dict[str, Any]],
        conditions: dict[str, Any] | None = None,
        active: bool = True,
    ) -> dict[str, Any]:
        """Create a new automation workflow.

        Args:
            workflow_name: Name of the workflow
            triggers: List of trigger configurations
            actions: List of actions to execute
            conditions: Optional conditions for workflow execution
            active: Whether workflow should be active

        Returns:
            Created workflow configuration

        """
        try:
            # Validate triggers
            trigger_validation = self._validate_triggers(triggers)
            if not trigger_validation["valid"]:
                return self.create_error_response(
                    f"Invalid triggers: {trigger_validation['errors']}",
                    "workflow_creation",
                )

            # Validate actions
            action_validation = self._validate_actions(actions)
            if not action_validation["valid"]:
                return self.create_error_response(
                    f"Invalid actions: {action_validation['errors']}",
                    "workflow_creation",
                )

            # Create workflow ID
            workflow_id = f"workflow_{datetime.now(UTC).timestamp()}"

            # Create workflow configuration
            workflow_config = {
                "id": workflow_id,
                "name": workflow_name,
                "triggers": triggers,
                "actions": actions,
                "conditions": conditions or {},
                "active": active,
                "created_at": datetime.now(UTC).isoformat(),
                "last_executed": None,
                "execution_count": 0,
                "success_count": 0,
                "error_count": 0,
            }

            # Store workflow
            self.active_workflows[workflow_id] = workflow_config

            # Register triggers
            for trigger in triggers:
                await self._register_trigger(workflow_id, trigger)

            self.update_metrics("workflows_created")

            return self.create_success_response(
                {
                    "workflow_id": workflow_id,
                    "workflow": workflow_config,
                    "status": "created",
                },
                f"Workflow '{workflow_name}' created successfully",
            )

        except Exception as e:
            return await self.handle_error(e, "create_workflow")

    async def execute_workflow(
        self,
        workflow_id: str,
        trigger_data: dict | None = None,
    ) -> dict[str, Any]:
        """Execute a specific workflow.

        Args:
            workflow_id: ID of workflow to execute
            trigger_data: Optional data from trigger

        Returns:
            Execution results

        """
        try:
            # Validate workflow exists and is active
            workflow = await self._validate_workflow_for_execution(workflow_id)
            if isinstance(workflow, dict) and not workflow.get("success", True):
                return workflow

            # Check workflow conditions
            conditions_result = await self._check_workflow_conditions(
                workflow,
                workflow_id,
                trigger_data,
            )
            if conditions_result:
                return conditions_result

            # Execute workflow actions
            execution_start = datetime.now(UTC)
            execution_results = await self._execute_workflow_actions(
                workflow["actions"],
                trigger_data,
            )

            # Update workflow statistics and return results
            return await self._finalize_workflow_execution(
                workflow,
                workflow_id,
                execution_start,
                execution_results,
            )

        except Exception as e:
            return await self.handle_error(e, f"execute_workflow/{workflow_id}")

    async def _validate_workflow_for_execution(
        self,
        workflow_id: str,
    ) -> dict[str, Any]:
        """Validate workflow exists and is ready for execution.

        Args:
            workflow_id: ID of workflow to validate

        Returns:
            Workflow dict or error response

        """
        workflow = self.active_workflows.get(workflow_id)
        if not workflow:
            return self.create_error_response(
                f"Workflow {workflow_id} not found",
                "workflow_execution",
            )

        if not workflow["active"]:
            return self.create_error_response(
                f"Workflow {workflow_id} is inactive",
                "workflow_execution",
            )

        return workflow

    async def _check_workflow_conditions(
        self,
        workflow: dict[str, Any],
        workflow_id: str,
        trigger_data: dict | None,
    ) -> dict[str, Any] | None:
        """Check if workflow conditions are met.

        Args:
            workflow: Workflow configuration
            workflow_id: ID of workflow
            trigger_data: Trigger data

        Returns:
            Skip response if conditions not met, None if should continue

        """
        if not (
            workflow.get("conditions")
            and not await self._check_conditions(workflow["conditions"], trigger_data)
        ):
            return None

        return self.create_success_response(
            {
                "workflow_id": workflow_id,
                "status": "skipped",
                "reason": "Conditions not met",
            },
        )

    async def _execute_workflow_actions(
        self,
        actions: list[dict[str, Any]],
        trigger_data: dict | None,
    ) -> list[dict[str, Any]]:
        """Execute all actions in workflow sequence.

        Args:
            actions: List of actions to execute
            trigger_data: Trigger data

        Returns:
            List of execution results

        """
        execution_results = []

        for i, action in enumerate(actions):
            try:
                action_result = await self._execute_action(action, trigger_data)
                result_entry = {
                    "action_index": i,
                    "action_type": action.get("type"),
                    "status": "success" if action_result.get("success") else "failed",
                    "result": action_result,
                }
                execution_results.append(result_entry)

                # Stop on failure unless continue_on_error is set
                if not action_result.get("success") and not action.get(
                    "continue_on_error",
                    False,
                ):
                    break

            except Exception as action_error:
                execution_results.append(
                    {
                        "action_index": i,
                        "action_type": action.get("type"),
                        "status": "error",
                        "error": str(action_error),
                    },
                )
                break

        return execution_results

    async def _finalize_workflow_execution(
        self,
        workflow: dict[str, Any],
        workflow_id: str,
        execution_start: datetime,
        execution_results: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Finalize workflow execution with stats and metrics.

        Args:
            workflow: Workflow configuration
            workflow_id: ID of workflow
            execution_start: Start time of execution
            execution_results: Results from action execution

        Returns:
            Final execution response

        """
        execution_time = (datetime.now(UTC) - execution_start).total_seconds()
        workflow["execution_count"] += 1
        workflow["last_executed"] = datetime.now(UTC).isoformat()

        success = all(result["status"] == "success" for result in execution_results)
        if success:
            workflow["success_count"] += 1
        else:
            workflow["error_count"] += 1

        # Update metrics
        self.update_metrics("workflows_executed")
        self.update_metrics("actions_performed", len(execution_results))
        if not success:
            self.update_metrics("automation_errors")

        return self.create_success_response(
            {
                "workflow_id": workflow_id,
                "execution_time": execution_time,
                "actions_executed": len(execution_results),
                "success": success,
                "results": execution_results,
            },
        )

    def _validate_triggers(self, triggers: list[dict[str, Any]]) -> dict[str, Any]:
        """Validate trigger configurations.

        Args:
            triggers: List of trigger configurations

        Returns:
            Validation result

        """
        errors = []

        for i, trigger in enumerate(triggers):
            trigger_type = trigger.get("type")
            if not trigger_type:
                errors.append(f"Trigger {i}: Missing trigger type")
                continue

            if trigger_type not in self.trigger_types:
                errors.append(f"Trigger {i}: Invalid trigger type '{trigger_type}'")

            # Type-specific validation
            if trigger_type == "time_based":
                if not trigger.get("schedule"):
                    errors.append(
                        f"Trigger {i}: Missing schedule for time-based trigger",
                    )
            elif trigger_type == "event_based":
                if not trigger.get("event"):
                    errors.append(f"Trigger {i}: Missing event for event-based trigger")
            elif trigger_type == "condition_based":
                if not trigger.get("condition"):
                    errors.append(
                        f"Trigger {i}: Missing condition for condition-based trigger",
                    )

        return {"valid": len(errors) == 0, "errors": errors}

    def _validate_actions(self, actions: list[dict[str, Any]]) -> dict[str, Any]:
        """Validate action configurations.

        Args:
            actions: List of action configurations

        Returns:
            Validation result

        """
        errors = []

        for i, action in enumerate(actions):
            action_type = action.get("type")
            if not action_type:
                errors.append(f"Action {i}: Missing action type")
                continue

            if action_type not in self.action_types:
                errors.append(f"Action {i}: Invalid action type '{action_type}'")

            # Type-specific validation
            if action_type in ["send_email", "send_sms"]:
                if not action.get("message"):
                    errors.append(f"Action {i}: Missing message for {action_type}")
            elif action_type == "api_call" and not action.get("url"):
                errors.append(f"Action {i}: Missing URL for API call")

        return {"valid": len(errors) == 0, "errors": errors}

    async def _register_trigger(
        self,
        workflow_id: str,
        trigger: dict[str, Any],
    ) -> None:
        """Register a trigger for a workflow.

        Args:
            workflow_id: ID of workflow
            trigger: Trigger configuration

        """
        trigger_type = trigger.get("type")
        if trigger_type not in self.trigger_handlers:
            self.trigger_handlers[trigger_type] = []

        self.trigger_handlers[trigger_type].append(
            {"workflow_id": workflow_id, "trigger_config": trigger},
        )

    async def _check_conditions(
        self,
        conditions: dict[str, Any],
        trigger_data: dict | None = None,
    ) -> bool:
        """Check if conditions are met for workflow execution.

        Args:
            conditions: Conditions to check
            trigger_data: Data from trigger

        Returns:
            True if conditions are met

        """
        # Simple condition checking - could be extended
        if not conditions:
            return True

        # Example condition checks
        if "field_equals" in conditions:
            field_name = conditions["field_equals"]["field"]
            expected_value = conditions["field_equals"]["value"]
            actual_value = trigger_data.get(field_name) if trigger_data else None
            return actual_value == expected_value

        return True

    async def _execute_action(
        self,
        action: dict[str, Any],
        trigger_data: dict | None = None,
    ) -> dict[str, Any]:
        """Execute a single action.

        Args:
            action: Action configuration
            trigger_data: Data from trigger

        Returns:
            Action execution result

        """
        try:
            action_type = action.get("type")

            if action_type == "send_email":
                return await self._send_email_action(action, trigger_data)
            elif action_type == "send_sms":
                return await self._send_sms_action(action, trigger_data)
            elif action_type == "update_record":
                return await self._update_record_action(action, trigger_data)
            elif action_type == "tag_contact":
                return await self._tag_contact_action(action, trigger_data)
            elif action_type == "api_call":
                return await self._api_call_action(action, trigger_data)
            else:
                return self.create_error_response(
                    f"Unknown action type: {action_type}",
                    "action_execution",
                )

        except Exception as e:
            return self.create_error_response(str(e), "action_execution")

    async def _send_email_action(
        self,
        action: dict[str, Any],
        trigger_data: dict | None = None,
    ) -> dict[str, Any]:
        """Execute send email action.

        Args:
            action: Email action configuration
            trigger_data: Trigger data

        Returns:
            Execution result

        """
        # Mock implementation - would integrate with actual email service
        return self.create_success_response(
            {"action": "email_sent", "recipient": action.get("recipient", "unknown")},
            "Email sent successfully",
        )

    async def _send_sms_action(
        self,
        action: dict[str, Any],
        trigger_data: dict | None = None,
    ) -> dict[str, Any]:
        """Execute send SMS action.

        Args:
            action: SMS action configuration
            trigger_data: Trigger data

        Returns:
            Execution result

        """
        # Mock implementation - would integrate with actual SMS service
        return self.create_success_response(
            {"action": "sms_sent", "recipient": action.get("recipient", "unknown")},
            "SMS sent successfully",
        )

    async def _update_record_action(
        self,
        action: dict[str, Any],
        trigger_data: dict | None = None,
    ) -> dict[str, Any]:
        """Execute update record action.

        Args:
            action: Update action configuration
            trigger_data: Trigger data

        Returns:
            Execution result

        """
        # Mock implementation - would update actual database records
        return self.create_success_response(
            {"action": "record_updated", "record_id": action.get("record_id")},
            "Record updated successfully",
        )

    async def _tag_contact_action(
        self,
        action: dict[str, Any],
        trigger_data: dict | None = None,
    ) -> dict[str, Any]:
        """Execute tag contact action.

        Args:
            action: Tag action configuration
            trigger_data: Trigger data

        Returns:
            Execution result

        """
        # Mock implementation - would add/remove tags from contact
        return self.create_success_response(
            {
                "action": "contact_tagged",
                "contact_id": action.get("contact_id"),
                "tags": action.get("tags", []),
            },
            "Contact tagged successfully",
        )

    async def _api_call_action(
        self,
        action: dict[str, Any],
        trigger_data: dict | None = None,
    ) -> dict[str, Any]:
        """Execute API call action.

        Args:
            action: API call configuration
            trigger_data: Trigger data

        Returns:
            Execution result

        """
        # Mock implementation - would make actual API call
        return self.create_success_response(
            {"action": "api_call_made", "url": action.get("url")},
            "API call completed successfully",
        )

    def get_automation_metrics(self) -> dict[str, Any]:
        """Get automation-specific metrics.

        Returns:
            Automation metrics dictionary

        """
        return {
            **self.get_performance_summary(),
            "automation_metrics": dict(self.automation_metrics),
            "active_workflows": len(self.active_workflows),
            "trigger_types_supported": list(self.trigger_types.keys()),
            "action_types_supported": list(self.action_types.keys()),
        }
