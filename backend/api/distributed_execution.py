"""Distributed Execution API Endpoints

FastAPI endpoints for the distributed execution system.
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime

from backend.core.distributed_execution import (
    submit_distributed_task,
    get_task_result,
    get_system_health,
    scale_system,
    TaskPriority,
    RegionCode
)
from backend.core.monitoring import monitor_endpoint, logger
from backend.core.permissions import require_permission
from backend.models.user import User

router = APIRouter(prefix="/distributed", tags=["Distributed Execution"])


class TaskSubmissionRequest(BaseModel):
    """Request model for task submission"""
    agent_type: str = Field(..., description="Type of agent to execute the task")
    payload: Dict[str, Any] = Field(..., description="Task-specific data and parameters")
    priority: TaskPriority = Field(TaskPriority.MEDIUM, description="Task execution priority")
    region_preference: Optional[RegionCode] = Field(None, description="Preferred execution region")
    data_locality_requirements: List[str] = Field(default_factory=list, description="Required data sources")
    timeout_seconds: int = Field(300, ge=1, le=3600, description="Task timeout in seconds")


class TaskSubmissionResponse(BaseModel):
    """Response model for task submission"""
    task_id: str = Field(..., description="Unique task identifier")
    status: str = Field(..., description="Initial task status")
    estimated_completion: Optional[datetime] = Field(None, description="Estimated completion time")
    assigned_region: Optional[str] = Field(None, description="Assigned execution region")


class TaskStatusResponse(BaseModel):
    """Response model for task status"""
    task_id: str
    status: str
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    assigned_node: Optional[str] = None
    retry_count: int = 0
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class SystemHealthResponse(BaseModel):
    """Response model for system health"""
    status: str
    regions: Dict[str, Any]
    edge_nodes: Dict[str, Any]
    task_queue: Dict[str, int]
    total_capacity: int
    total_load: int


class ScaleRequest(BaseModel):
    """Request model for system scaling"""
    region: RegionCode = Field(..., description="Target region to scale")
    target_capacity: int = Field(..., ge=0, le=1000, description="Desired capacity")


@router.post("/tasks", response_model=TaskSubmissionResponse)
@monitor_endpoint("POST", "/distributed/tasks")
async def submit_task(
    request: TaskSubmissionRequest,
    current_user: User = Depends(require_permission("distributed:execute"))
):
    """Submit a task for distributed execution
    
    Submits a task to the distributed execution system for processing
    across multiple regions with automatic optimization.
    
    **Required Permission:** `distributed:execute`
    """
    try:
        # Validate agent type
        allowed_agent_types = [
            "content_generator", "analytics_processor", "image_optimizer",
            "ml_predictor", "campaign_optimizer", "compliance_checker",
            "sentiment_analyzer", "trend_detector", "audience_segmenter"
        ]
        
        if request.agent_type not in allowed_agent_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid agent_type. Allowed types: {allowed_agent_types}"
            )
        
        # Submit task
        task_id = await submit_distributed_task(
            agent_type=request.agent_type,
            payload=request.payload,
            priority=request.priority,
            region_preference=request.region_preference,
            data_locality_requirements=request.data_locality_requirements
        )
        
        # Log task submission
        logger.info(
            f"Distributed task submitted by user {current_user.id}",
            extra={
                "task_id": task_id,
                "agent_type": request.agent_type,
                "priority": request.priority.value,
                "user_id": current_user.id
            }
        )
        
        return TaskSubmissionResponse(
            task_id=task_id,
            status="submitted",
            assigned_region=request.region_preference.value if request.region_preference else None
        )
        
    except Exception as e:
        logger.error(f"Task submission failed: {e}")
        raise HTTPException(status_code=500, detail=f"Task submission failed: {str(e)}")


@router.get("/tasks/{task_id}", response_model=TaskStatusResponse)
@monitor_endpoint("GET", "/distributed/tasks/{task_id}")
async def get_task_status(
    task_id: str,
    current_user: User = Depends(require_permission("distributed:read"))
):
    """Get task execution status and result
    
    Retrieves the current status, progress, and result of a distributed task.
    
    **Required Permission:** `distributed:read`
    """
    try:
        status = await get_task_result(task_id)
        
        if not status:
            raise HTTPException(status_code=404, detail="Task not found")
        
        return TaskStatusResponse(**status)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get task status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get task status: {str(e)}")


@router.delete("/tasks/{task_id}")
@monitor_endpoint("DELETE", "/distributed/tasks/{task_id}")
async def cancel_task(
    task_id: str,
    current_user: User = Depends(require_permission("distributed:execute"))
):
    """Cancel a pending or running task
    
    Cancels a distributed task if it's still pending or running.
    
    **Required Permission:** `distributed:execute`
    """
    try:
        from backend.core.distributed_execution import get_distributed_system
        
        system = await get_distributed_system()
        success = await system.cancel_task(task_id)
        
        if not success:
            raise HTTPException(status_code=400, detail="Task cannot be cancelled")
        
        logger.info(
            f"Task {task_id} cancelled by user {current_user.id}",
            extra={"task_id": task_id, "user_id": current_user.id}
        )
        
        return {"message": "Task cancelled successfully", "task_id": task_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to cancel task: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to cancel task: {str(e)}")


@router.get("/health", response_model=SystemHealthResponse)
@monitor_endpoint("GET", "/distributed/health")
async def get_distributed_health(
    current_user: User = Depends(require_permission("distributed:read"))
):
    """Get distributed system health status
    
    Returns comprehensive health information including regional metrics,
    node status, and queue information.
    
    **Required Permission:** `distributed:read`
    """
    try:
        health = await get_system_health()
        
        # Calculate totals
        total_capacity = 0
        total_load = 0
        
        for region_data in health.get("regions", {}).values():
            for node in region_data.get("nodes", []):
                total_capacity += node.get("capacity", 0)
                total_load += node.get("current_load", 0)
        
        return SystemHealthResponse(
            status=health["status"],
            regions=health.get("regions", {}),
            edge_nodes=health.get("edge_nodes", {}),
            task_queue=health.get("task_queue", {}),
            total_capacity=total_capacity,
            total_load=total_load
        )
        
    except Exception as e:
        logger.error(f"Failed to get system health: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get system health: {str(e)}")


@router.post("/scale")
@monitor_endpoint("POST", "/distributed/scale") 
async def scale_distributed_system(
    request: ScaleRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_permission("distributed:admin"))
):
    """Scale distributed system capacity
    
    Scales the distributed execution system capacity in a specific region.
    This operation runs in the background.
    
    **Required Permission:** `distributed:admin`
    """
    try:
        # Add scaling task to background
        background_tasks.add_task(
            scale_system,
            request.region,
            request.target_capacity
        )
        
        logger.info(
            f"System scaling initiated by user {current_user.id}",
            extra={
                "region": request.region.value,
                "target_capacity": request.target_capacity,
                "user_id": current_user.id
            }
        )
        
        return {
            "message": "Scaling operation initiated",
            "region": request.region.value,
            "target_capacity": request.target_capacity
        }
        
    except Exception as e:
        logger.error(f"Failed to initiate scaling: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to initiate scaling: {str(e)}")


@router.get("/metrics")
@monitor_endpoint("GET", "/distributed/metrics")
async def get_distributed_metrics(
    current_user: User = Depends(require_permission("distributed:read"))
):
    """Get distributed system metrics
    
    Returns Prometheus-style metrics for monitoring and alerting.
    
    **Required Permission:** `distributed:read`
    """
    try:
        from backend.core.distributed_execution import (
            distributed_tasks_total,
            agent_migrations_total,
            region_latency,
            active_agents_per_region
        )
        
        # In production, this would return proper Prometheus metrics
        # For now, return basic metric information
        return {
            "metrics_available": [
                "distributed_tasks_total",
                "agent_migrations_total", 
                "region_latency",
                "active_agents_per_region",
                "circuit_breaker_state"
            ],
            "export_endpoint": "/distributed/metrics/export",
            "grafana_dashboard": "/grafana/d/distributed-execution"
        }
        
    except Exception as e:
        logger.error(f"Failed to get metrics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get metrics: {str(e)}")


@router.get("/regions")
@monitor_endpoint("GET", "/distributed/regions")
async def get_available_regions(
    current_user: User = Depends(require_permission("distributed:read"))
):
    """Get available execution regions
    
    Returns list of available regions with their current status and capabilities.
    
    **Required Permission:** `distributed:read`
    """
    try:
        regions = []
        
        for region in RegionCode:
            regions.append({
                "code": region.value,
                "name": region.name,
                "available": True,  # In production, check actual availability
                "capabilities": [
                    "content_generation",
                    "analytics", 
                    "optimization",
                    "reporting"
                ]
            })
        
        return {
            "regions": regions,
            "total_regions": len(regions),
            "default_region": RegionCode.US_EAST.value
        }
        
    except Exception as e:
        logger.error(f"Failed to get regions: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get regions: {str(e)}")


@router.get("/agent-types")
@monitor_endpoint("GET", "/distributed/agent-types")
async def get_agent_types(
    current_user: User = Depends(require_permission("distributed:read"))
):
    """Get available agent types
    
    Returns list of supported agent types with their capabilities and requirements.
    
    **Required Permission:** `distributed:read`
    """
    try:
        agent_types = [
            {
                "type": "content_generator",
                "description": "Generate marketing content and copy",
                "capabilities": ["text_generation", "seo_optimization"],
                "average_duration": "30-60 seconds",
                "resource_requirements": "medium"
            },
            {
                "type": "analytics_processor", 
                "description": "Process and analyze marketing data",
                "capabilities": ["data_analysis", "reporting"],
                "average_duration": "60-120 seconds",
                "resource_requirements": "high"
            },
            {
                "type": "image_optimizer",
                "description": "Optimize and process marketing images",
                "capabilities": ["image_processing", "compression"],
                "average_duration": "15-30 seconds", 
                "resource_requirements": "medium"
            },
            {
                "type": "ml_predictor",
                "description": "Machine learning predictions and insights",
                "capabilities": ["prediction", "classification"],
                "average_duration": "30-90 seconds",
                "resource_requirements": "high"
            },
            {
                "type": "campaign_optimizer",
                "description": "Optimize marketing campaign performance",
                "capabilities": ["optimization", "bidding"],
                "average_duration": "45-75 seconds",
                "resource_requirements": "medium"
            }
        ]
        
        return {
            "agent_types": agent_types,
            "total_types": len(agent_types)
        }
        
    except Exception as e:
        logger.error(f"Failed to get agent types: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get agent types: {str(e)}")


# Export router
__all__ = ["router"]