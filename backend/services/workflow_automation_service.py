"""
Advanced Workflow Automation Builder Service
Provides visual workflow creation and execution for marketing automation
"""

import asyncio
import json
from typing import Dict, Any, List, Optional, Union, Callable
from datetime import datetime, timedelta
from enum import Enum
import uuid
from dataclasses import dataclass, field
import networkx as nx

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_
from loguru import logger
import yaml

from core.config import settings
from core.cache import cache_service
from models import Campaign, User, Workspace
from services.crewai_service import CrewAIService


class NodeType(str, Enum):
    """Types of workflow nodes"""
    # Triggers
    TRIGGER_TIME = "trigger_time"
    TRIGGER_EVENT = "trigger_event"
    TRIGGER_WEBHOOK = "trigger_webhook"
    TRIGGER_DATA_CHANGE = "trigger_data_change"
    
    # Actions
    ACTION_CREATE_CAMPAIGN = "action_create_campaign"
    ACTION_UPDATE_CAMPAIGN = "action_update_campaign"
    ACTION_PAUSE_CAMPAIGN = "action_pause_campaign"
    ACTION_SEND_EMAIL = "action_send_email"
    ACTION_SEND_NOTIFICATION = "action_send_notification"
    ACTION_GENERATE_CONTENT = "action_generate_content"
    ACTION_OPTIMIZE_BUDGET = "action_optimize_budget"
    ACTION_EXPORT_DATA = "action_export_data"
    ACTION_WEBHOOK = "action_webhook"
    ACTION_AI_ANALYSIS = "action_ai_analysis"
    
    # Conditions
    CONDITION_IF = "condition_if"
    CONDITION_SWITCH = "condition_switch"
    CONDITION_LOOP = "condition_loop"
    
    # Data Operations
    DATA_TRANSFORM = "data_transform"
    DATA_AGGREGATE = "data_aggregate"
    DATA_FILTER = "data_filter"
    DATA_JOIN = "data_join"
    
    # Flow Control
    FLOW_DELAY = "flow_delay"
    FLOW_PARALLEL = "flow_parallel"
    FLOW_MERGE = "flow_merge"
    FLOW_END = "flow_end"


class WorkflowStatus(str, Enum):
    """Workflow execution status"""
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class WorkflowNode:
    """Represents a node in the workflow"""
    id: str
    type: NodeType
    name: str
    config: Dict[str, Any]
    position: Dict[str, float] = field(default_factory=dict)  # x, y coordinates
    inputs: List[str] = field(default_factory=list)  # IDs of input nodes
    outputs: List[str] = field(default_factory=list)  # IDs of output nodes


@dataclass
class WorkflowExecution:
    """Tracks workflow execution state"""
    id: str
    workflow_id: str
    status: WorkflowStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    current_node: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)
    results: Dict[str, Any] = field(default_factory=dict)
    errors: List[Dict[str, Any]] = field(default_factory=list)


class WorkflowAutomationService:
    """Service for workflow automation"""
    
    def __init__(self):
        self.crewai = CrewAIService()
        self.node_handlers: Dict[NodeType, Callable] = {}
        self._register_node_handlers()
        self.active_executions: Dict[str, WorkflowExecution] = {}
        
    def _register_node_handlers(self):
        """Register handlers for each node type"""
        # Triggers
        self.node_handlers[NodeType.TRIGGER_TIME] = self._handle_time_trigger
        self.node_handlers[NodeType.TRIGGER_EVENT] = self._handle_event_trigger
        self.node_handlers[NodeType.TRIGGER_WEBHOOK] = self._handle_webhook_trigger
        self.node_handlers[NodeType.TRIGGER_DATA_CHANGE] = self._handle_data_change_trigger
        
        # Actions
        self.node_handlers[NodeType.ACTION_CREATE_CAMPAIGN] = self._handle_create_campaign
        self.node_handlers[NodeType.ACTION_UPDATE_CAMPAIGN] = self._handle_update_campaign
        self.node_handlers[NodeType.ACTION_SEND_EMAIL] = self._handle_send_email
        self.node_handlers[NodeType.ACTION_GENERATE_CONTENT] = self._handle_generate_content
        self.node_handlers[NodeType.ACTION_AI_ANALYSIS] = self._handle_ai_analysis
        
        # Conditions
        self.node_handlers[NodeType.CONDITION_IF] = self._handle_if_condition
        self.node_handlers[NodeType.CONDITION_SWITCH] = self._handle_switch_condition
        
        # Flow Control
        self.node_handlers[NodeType.FLOW_DELAY] = self._handle_delay
        self.node_handlers[NodeType.FLOW_PARALLEL] = self._handle_parallel
        
    async def create_workflow(
        self,
        name: str,
        description: str,
        nodes: List[Dict[str, Any]],
        connections: List[Dict[str, str]],
        workspace_id: str,
        created_by: str,
        config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create a new workflow"""
        
        workflow_id = str(uuid.uuid4())
        
        # Validate workflow structure
        validation_result = await self._validate_workflow(nodes, connections)
        if not validation_result["valid"]:
            raise ValueError(f"Invalid workflow: {validation_result['errors']}")
        
        # Convert to graph for analysis
        graph = self._build_workflow_graph(nodes, connections)
        
        # Check for cycles (except in loops)
        if not nx.is_directed_acyclic_graph(graph):
            cycles = list(nx.simple_cycles(graph))
            # Allow cycles only if they contain loop nodes
            invalid_cycles = []
            for cycle in cycles:
                has_loop = any(
                    nodes[i]["type"] == NodeType.CONDITION_LOOP 
                    for i, node in enumerate(nodes) 
                    if node["id"] in cycle
                )
                if not has_loop:
                    invalid_cycles.append(cycle)
            
            if invalid_cycles:
                raise ValueError(f"Workflow contains invalid cycles: {invalid_cycles}")
        
        # Store workflow
        workflow_data = {
            "id": workflow_id,
            "name": name,
            "description": description,
            "workspace_id": workspace_id,
            "created_by": created_by,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "nodes": nodes,
            "connections": connections,
            "config": config or {},
            "status": WorkflowStatus.DRAFT.value,
            "version": 1,
            "statistics": {
                "node_count": len(nodes),
                "connection_count": len(connections),
                "estimated_duration": self._estimate_workflow_duration(nodes)
            }
        }
        
        await cache_service.set(
            f"workflow:{workflow_id}",
            workflow_data,
            ttl=None  # Permanent storage
        )
        
        # Use CrewAI to analyze workflow
        ai_analysis = await self.crewai.process_request(
            agent_type="workflow_optimizer",
            request={
                "action": "analyze_workflow",
                "nodes": nodes,
                "connections": connections,
                "purpose": description
            }
        )
        
        workflow_data["ai_insights"] = ai_analysis.get("insights", [])
        workflow_data["optimization_suggestions"] = ai_analysis.get("suggestions", [])
        
        return workflow_data
    
    async def execute_workflow(
        self,
        workflow_id: str,
        trigger_data: Optional[Dict[str, Any]] = None,
        execution_context: Optional[Dict[str, Any]] = None,
        db: Optional[AsyncSession] = None
    ) -> str:
        """Execute a workflow"""
        
        # Get workflow
        workflow_data = await cache_service.get(f"workflow:{workflow_id}")
        if not workflow_data:
            raise ValueError("Workflow not found")
        
        workflow = json.loads(workflow_data) if isinstance(workflow_data, str) else workflow_data
        
        # Create execution instance
        execution_id = str(uuid.uuid4())
        execution = WorkflowExecution(
            id=execution_id,
            workflow_id=workflow_id,
            status=WorkflowStatus.ACTIVE,
            started_at=datetime.utcnow(),
            context=execution_context or {},
            results={}
        )
        
        # Add trigger data to context
        if trigger_data:
            execution.context["trigger"] = trigger_data
        
        # Store execution
        self.active_executions[execution_id] = execution
        await self._store_execution(execution)
        
        # Start execution in background
        asyncio.create_task(
            self._execute_workflow_async(workflow, execution, db)
        )
        
        return execution_id
    
    async def _execute_workflow_async(
        self,
        workflow: Dict[str, Any],
        execution: WorkflowExecution,
        db: Optional[AsyncSession]
    ):
        """Execute workflow asynchronously"""
        
        try:
            # Build node map
            nodes = {node["id"]: WorkflowNode(**node) for node in workflow["nodes"]}
            
            # Find start nodes (nodes with no inputs)
            start_nodes = [
                node_id for node_id, node in nodes.items()
                if not node.inputs or node.type.startswith("trigger_")
            ]
            
            # Execute from start nodes
            for start_node_id in start_nodes:
                await self._execute_node(
                    nodes[start_node_id],
                    nodes,
                    execution,
                    db
                )
            
            # Mark as completed
            execution.status = WorkflowStatus.COMPLETED
            execution.completed_at = datetime.utcnow()
            
        except Exception as e:
            logger.error(f"Workflow execution failed: {str(e)}")
            execution.status = WorkflowStatus.FAILED
            execution.errors.append({
                "error": str(e),
                "node": execution.current_node,
                "timestamp": datetime.utcnow().isoformat()
            })
        
        finally:
            # Update execution status
            await self._store_execution(execution)
            
            # Clean up
            if execution.id in self.active_executions:
                del self.active_executions[execution.id]
    
    async def _execute_node(
        self,
        node: WorkflowNode,
        all_nodes: Dict[str, WorkflowNode],
        execution: WorkflowExecution,
        db: Optional[AsyncSession]
    ) -> Any:
        """Execute a single node"""
        
        execution.current_node = node.id
        logger.info(f"Executing node {node.id} ({node.type})")
        
        # Get handler for node type
        handler = self.node_handlers.get(node.type)
        if not handler:
            raise ValueError(f"No handler for node type: {node.type}")
        
        try:
            # Execute node
            result = await handler(node, execution, db)
            
            # Store result
            execution.results[node.id] = {
                "result": result,
                "executed_at": datetime.utcnow().isoformat()
            }
            
            # Execute output nodes
            for output_id in node.outputs:
                if output_id in all_nodes:
                    await self._execute_node(
                        all_nodes[output_id],
                        all_nodes,
                        execution,
                        db
                    )
            
            return result
            
        except Exception as e:
            logger.error(f"Node execution failed: {str(e)}")
            execution.errors.append({
                "node_id": node.id,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            })
            raise
    
    # Node Handlers
    
    async def _handle_time_trigger(
        self,
        node: WorkflowNode,
        execution: WorkflowExecution,
        db: Optional[AsyncSession]
    ) -> Dict[str, Any]:
        """Handle time-based trigger"""
        config = node.config
        
        # For scheduled triggers, this would be called by a scheduler
        # For now, just return trigger info
        return {
            "triggered_at": datetime.utcnow().isoformat(),
            "schedule": config.get("schedule", "manual"),
            "timezone": config.get("timezone", "UTC")
        }
    
    async def _handle_event_trigger(
        self,
        node: WorkflowNode,
        execution: WorkflowExecution,
        db: Optional[AsyncSession]
    ) -> Dict[str, Any]:
        """Handle event-based trigger"""
        config = node.config
        event_type = config.get("event_type")
        
        # Get event data from execution context
        event_data = execution.context.get("trigger", {})
        
        return {
            "event_type": event_type,
            "event_data": event_data,
            "triggered_at": datetime.utcnow().isoformat()
        }
    
    async def _handle_create_campaign(
        self,
        node: WorkflowNode,
        execution: WorkflowExecution,
        db: Optional[AsyncSession]
    ) -> Dict[str, Any]:
        """Create a new campaign"""
        config = node.config
        
        # Get campaign data from config or context
        campaign_data = config.get("campaign_data", {})
        
        # Merge with dynamic data from context
        if "campaign_template" in execution.context:
            campaign_data.update(execution.context["campaign_template"])
        
        # Use CrewAI to optimize campaign settings
        if config.get("ai_optimize", True):
            optimization = await self.crewai.process_request(
                agent_type="campaign_creator",
                request={
                    "action": "optimize_campaign_settings",
                    "campaign_data": campaign_data,
                    "context": execution.context
                }
            )
            campaign_data.update(optimization.get("optimized_settings", {}))
        
        # Create campaign (simulation for now)
        campaign_id = str(uuid.uuid4())
        
        return {
            "campaign_id": campaign_id,
            "campaign_data": campaign_data,
            "created_at": datetime.utcnow().isoformat()
        }
    
    async def _handle_update_campaign(
        self,
        node: WorkflowNode,
        execution: WorkflowExecution,
        db: Optional[AsyncSession]
    ) -> Dict[str, Any]:
        """Update existing campaign"""
        config = node.config
        
        campaign_id = config.get("campaign_id") or execution.context.get("campaign_id")
        updates = config.get("updates", {})
        
        if not campaign_id:
            raise ValueError("Campaign ID not provided")
        
        # Apply updates (simulation)
        return {
            "campaign_id": campaign_id,
            "updates_applied": updates,
            "updated_at": datetime.utcnow().isoformat()
        }
    
    async def _handle_send_email(
        self,
        node: WorkflowNode,
        execution: WorkflowExecution,
        db: Optional[AsyncSession]
    ) -> Dict[str, Any]:
        """Send email notification"""
        config = node.config
        
        recipients = config.get("recipients", [])
        template = config.get("template", "default")
        subject = config.get("subject", "Workflow Notification")
        
        # Format email content with context data
        content = config.get("content", "")
        for key, value in execution.context.items():
            content = content.replace(f"{{{{{key}}}}}", str(value))
        
        # Send email (simulation)
        return {
            "recipients": recipients,
            "subject": subject,
            "sent_at": datetime.utcnow().isoformat(),
            "template": template
        }
    
    async def _handle_generate_content(
        self,
        node: WorkflowNode,
        execution: WorkflowExecution,
        db: Optional[AsyncSession]
    ) -> Dict[str, Any]:
        """Generate AI content"""
        config = node.config
        
        content_type = config.get("content_type", "ad_copy")
        parameters = config.get("parameters", {})
        
        # Merge with context data
        for key, value in execution.context.items():
            if key in parameters:
                parameters[key] = value
        
        # Generate content using AI
        content = await self.crewai.process_request(
            agent_type="content_creator",
            request={
                "action": "generate_content",
                "content_type": content_type,
                "parameters": parameters
            }
        )
        
        return {
            "content_type": content_type,
            "generated_content": content.get("content", {}),
            "generated_at": datetime.utcnow().isoformat()
        }
    
    async def _handle_ai_analysis(
        self,
        node: WorkflowNode,
        execution: WorkflowExecution,
        db: Optional[AsyncSession]
    ) -> Dict[str, Any]:
        """Perform AI analysis"""
        config = node.config
        
        analysis_type = config.get("analysis_type", "performance")
        data_source = config.get("data_source", "execution_context")
        
        # Get data for analysis
        if data_source == "execution_context":
            data = execution.context
        elif data_source == "previous_results":
            data = execution.results
        else:
            data = config.get("data", {})
        
        # Perform AI analysis
        analysis = await self.crewai.process_request(
            agent_type="data_analyst",
            request={
                "action": f"analyze_{analysis_type}",
                "data": data
            }
        )
        
        return {
            "analysis_type": analysis_type,
            "insights": analysis.get("insights", []),
            "recommendations": analysis.get("recommendations", []),
            "metrics": analysis.get("metrics", {}),
            "analyzed_at": datetime.utcnow().isoformat()
        }
    
    async def _handle_if_condition(
        self,
        node: WorkflowNode,
        execution: WorkflowExecution,
        db: Optional[AsyncSession]
    ) -> Dict[str, Any]:
        """Handle if/else condition"""
        config = node.config
        
        condition = config.get("condition", {})
        
        # Evaluate condition
        result = await self._evaluate_condition(condition, execution.context)
        
        # Determine which branch to execute
        if result:
            next_node = config.get("true_branch")
        else:
            next_node = config.get("false_branch")
        
        return {
            "condition_result": result,
            "next_node": next_node,
            "evaluated_at": datetime.utcnow().isoformat()
        }
    
    async def _handle_switch_condition(
        self,
        node: WorkflowNode,
        execution: WorkflowExecution,
        db: Optional[AsyncSession]
    ) -> Dict[str, Any]:
        """Handle switch/case condition"""
        config = node.config
        
        switch_value = config.get("switch_on")
        cases = config.get("cases", {})
        default_case = config.get("default")
        
        # Get switch value from context
        value = execution.context.get(switch_value)
        
        # Find matching case
        next_node = cases.get(str(value), default_case)
        
        return {
            "switch_value": value,
            "matched_case": str(value) if str(value) in cases else "default",
            "next_node": next_node,
            "evaluated_at": datetime.utcnow().isoformat()
        }
    
    async def _handle_delay(
        self,
        node: WorkflowNode,
        execution: WorkflowExecution,
        db: Optional[AsyncSession]
    ) -> Dict[str, Any]:
        """Handle delay node"""
        config = node.config
        
        delay_seconds = config.get("delay_seconds", 60)
        delay_type = config.get("delay_type", "fixed")
        
        if delay_type == "dynamic":
            # Get delay from context
            delay_seconds = execution.context.get(config.get("delay_key", "delay"), delay_seconds)
        
        # Sleep for specified duration
        await asyncio.sleep(min(delay_seconds, 3600))  # Max 1 hour
        
        return {
            "delayed_seconds": delay_seconds,
            "resumed_at": datetime.utcnow().isoformat()
        }
    
    async def _handle_parallel(
        self,
        node: WorkflowNode,
        execution: WorkflowExecution,
        db: Optional[AsyncSession]
    ) -> Dict[str, Any]:
        """Handle parallel execution"""
        config = node.config
        
        branches = config.get("branches", [])
        
        # Execute branches in parallel
        tasks = []
        for branch in branches:
            # Each branch would execute its nodes
            # For now, just simulate
            tasks.append(asyncio.create_task(asyncio.sleep(0.1)))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        return {
            "branches_executed": len(branches),
            "parallel_results": results,
            "completed_at": datetime.utcnow().isoformat()
        }
    
    async def _validate_workflow(
        self,
        nodes: List[Dict[str, Any]],
        connections: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """Validate workflow structure"""
        
        errors = []
        warnings = []
        
        # Check for required fields in nodes
        for node in nodes:
            if "id" not in node:
                errors.append("Node missing required field: id")
            if "type" not in node:
                errors.append(f"Node {node.get('id', 'unknown')} missing required field: type")
            if "name" not in node:
                warnings.append(f"Node {node.get('id', 'unknown')} missing name")
        
        # Check connections reference valid nodes
        node_ids = {node["id"] for node in nodes}
        for conn in connections:
            if conn.get("from") not in node_ids:
                errors.append(f"Connection references invalid source node: {conn.get('from')}")
            if conn.get("to") not in node_ids:
                errors.append(f"Connection references invalid target node: {conn.get('to')}")
        
        # Check for orphaned nodes
        connected_nodes = set()
        for conn in connections:
            connected_nodes.add(conn.get("from"))
            connected_nodes.add(conn.get("to"))
        
        orphaned = node_ids - connected_nodes
        if orphaned and len(nodes) > 1:
            warnings.append(f"Orphaned nodes found: {orphaned}")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    def _build_workflow_graph(
        self,
        nodes: List[Dict[str, Any]],
        connections: List[Dict[str, str]]
    ) -> nx.DiGraph:
        """Build NetworkX graph from workflow"""
        
        graph = nx.DiGraph()
        
        # Add nodes
        for node in nodes:
            graph.add_node(node["id"], **node)
        
        # Add edges
        for conn in connections:
            graph.add_edge(conn["from"], conn["to"])
        
        return graph
    
    def _estimate_workflow_duration(self, nodes: List[Dict[str, Any]]) -> int:
        """Estimate workflow execution duration in seconds"""
        
        total_duration = 0
        
        for node in nodes:
            node_type = node.get("type")
            
            # Estimate based on node type
            if node_type == NodeType.FLOW_DELAY:
                total_duration += node.get("config", {}).get("delay_seconds", 60)
            elif node_type == NodeType.ACTION_GENERATE_CONTENT:
                total_duration += 30  # AI generation
            elif node_type == NodeType.ACTION_AI_ANALYSIS:
                total_duration += 20  # AI analysis
            elif node_type in [NodeType.ACTION_CREATE_CAMPAIGN, NodeType.ACTION_UPDATE_CAMPAIGN]:
                total_duration += 5  # API calls
            else:
                total_duration += 1  # Default
        
        return total_duration
    
    async def _evaluate_condition(
        self,
        condition: Dict[str, Any],
        context: Dict[str, Any]
    ) -> bool:
        """Evaluate a condition"""
        
        operator = condition.get("operator", "equals")
        left = condition.get("left")
        right = condition.get("right")
        
        # Get values from context
        if isinstance(left, str) and left.startswith("$"):
            left_value = context.get(left[1:])
        else:
            left_value = left
        
        if isinstance(right, str) and right.startswith("$"):
            right_value = context.get(right[1:])
        else:
            right_value = right
        
        # Evaluate based on operator
        if operator == "equals":
            return left_value == right_value
        elif operator == "not_equals":
            return left_value != right_value
        elif operator == "greater_than":
            return float(left_value) > float(right_value)
        elif operator == "less_than":
            return float(left_value) < float(right_value)
        elif operator == "contains":
            return str(right_value) in str(left_value)
        elif operator == "is_empty":
            return not bool(left_value)
        else:
            return False
    
    async def _store_execution(self, execution: WorkflowExecution):
        """Store execution state"""
        
        await cache_service.set(
            f"workflow_execution:{execution.id}",
            {
                "id": execution.id,
                "workflow_id": execution.workflow_id,
                "status": execution.status.value,
                "started_at": execution.started_at.isoformat(),
                "completed_at": execution.completed_at.isoformat() if execution.completed_at else None,
                "current_node": execution.current_node,
                "context": execution.context,
                "results": execution.results,
                "errors": execution.errors
            },
            ttl=86400 * 7  # 7 days
        )
    
    async def get_workflow_templates(self) -> List[Dict[str, Any]]:
        """Get pre-built workflow templates"""
        
        templates = [
            {
                "id": "campaign_lifecycle",
                "name": "Campaign Lifecycle Automation",
                "description": "Automate campaign creation, monitoring, and optimization",
                "category": "campaign_management",
                "nodes": [
                    {
                        "id": "trigger",
                        "type": NodeType.TRIGGER_TIME,
                        "name": "Daily Schedule",
                        "config": {"schedule": "0 9 * * *"}
                    },
                    {
                        "id": "analyze",
                        "type": NodeType.ACTION_AI_ANALYSIS,
                        "name": "Analyze Performance",
                        "config": {"analysis_type": "campaign_performance"}
                    },
                    {
                        "id": "condition",
                        "type": NodeType.CONDITION_IF,
                        "name": "Check Performance",
                        "config": {
                            "condition": {
                                "operator": "less_than",
                                "left": "$performance_score",
                                "right": 0.7
                            }
                        }
                    },
                    {
                        "id": "optimize",
                        "type": NodeType.ACTION_UPDATE_CAMPAIGN,
                        "name": "Optimize Campaign",
                        "config": {"updates": {"auto_optimize": True}}
                    }
                ]
            },
            {
                "id": "content_generation",
                "name": "Automated Content Generation",
                "description": "Generate and publish content based on performance data",
                "category": "content_automation",
                "nodes": [
                    {
                        "id": "trigger",
                        "type": NodeType.TRIGGER_EVENT,
                        "name": "Low Content Alert",
                        "config": {"event_type": "content_threshold"}
                    },
                    {
                        "id": "generate",
                        "type": NodeType.ACTION_GENERATE_CONTENT,
                        "name": "Generate Ad Copy",
                        "config": {"content_type": "ad_copy"}
                    },
                    {
                        "id": "moderate",
                        "type": NodeType.ACTION_AI_ANALYSIS,
                        "name": "Content Moderation",
                        "config": {"analysis_type": "content_moderation"}
                    },
                    {
                        "id": "publish",
                        "type": NodeType.ACTION_CREATE_CAMPAIGN,
                        "name": "Publish Campaign",
                        "config": {"auto_publish": True}
                    }
                ]
            },
            {
                "id": "budget_optimization",
                "name": "Budget Optimization Workflow",
                "description": "Automatically redistribute budget based on performance",
                "category": "optimization",
                "nodes": [
                    {
                        "id": "trigger",
                        "type": NodeType.TRIGGER_TIME,
                        "name": "Hourly Check",
                        "config": {"schedule": "0 * * * *"}
                    },
                    {
                        "id": "analyze",
                        "type": NodeType.ACTION_AI_ANALYSIS,
                        "name": "Analyze ROI",
                        "config": {"analysis_type": "roi_analysis"}
                    },
                    {
                        "id": "optimize",
                        "type": NodeType.ACTION_OPTIMIZE_BUDGET,
                        "name": "Redistribute Budget",
                        "config": {"optimization_goal": "maximize_roi"}
                    },
                    {
                        "id": "notify",
                        "type": NodeType.ACTION_SEND_EMAIL,
                        "name": "Send Report",
                        "config": {
                            "recipients": ["manager@company.com"],
                            "template": "budget_optimization_report"
                        }
                    }
                ]
            }
        ]
        
        return templates
    
    async def export_workflow(
        self,
        workflow_id: str,
        format: str = "json"
    ) -> bytes:
        """Export workflow definition"""
        
        workflow_data = await cache_service.get(f"workflow:{workflow_id}")
        if not workflow_data:
            raise ValueError("Workflow not found")
        
        workflow = json.loads(workflow_data) if isinstance(workflow_data, str) else workflow_data
        
        if format == "json":
            return json.dumps(workflow, indent=2).encode()
        elif format == "yaml":
            return yaml.dump(workflow, default_flow_style=False).encode()
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    async def import_workflow(
        self,
        workflow_data: bytes,
        format: str = "json",
        workspace_id: str = None,
        created_by: str = None
    ) -> Dict[str, Any]:
        """Import workflow from file"""
        
        if format == "json":
            workflow = json.loads(workflow_data.decode())
        elif format == "yaml":
            workflow = yaml.safe_load(workflow_data.decode())
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        # Update workspace and creator if provided
        if workspace_id:
            workflow["workspace_id"] = workspace_id
        if created_by:
            workflow["created_by"] = created_by
        
        # Create new workflow with imported data
        return await self.create_workflow(
            name=workflow.get("name", "Imported Workflow"),
            description=workflow.get("description", ""),
            nodes=workflow.get("nodes", []),
            connections=workflow.get("connections", []),
            workspace_id=workflow["workspace_id"],
            created_by=workflow["created_by"],
            config=workflow.get("config", {})
        )


# Global instance
workflow_automation_service = WorkflowAutomationService()