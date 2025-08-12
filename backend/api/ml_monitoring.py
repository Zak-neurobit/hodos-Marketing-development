"""
ML Model Monitoring API endpoints
Monitor and manage machine learning model performance and drift
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import pandas as pd
import numpy as np
import json

from core.database import get_db
from core.auth import get_current_user
from core.rate_limiter import rate_limit
from core.permissions import Permission, PermissionChecker
from models import User
from services.ml_drift_detection_service import (
    ml_drift_detection_service,
    DriftType,
    DriftSeverity
)


router = APIRouter(prefix="/api/v1/ml-monitoring")


@router.post("/monitor/{model_name}")
@rate_limit(tier="premium")
async def monitor_model(
    model_name: str,
    data: Dict[str, Any],
    predictions: List[float],
    actual_outcomes: Optional[List[float]] = None,
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.SYSTEM_ADMIN])),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Monitor a specific ML model for drift
    Submit current data and predictions for drift detection
    """
    
    try:
        # Convert data to DataFrame
        df = pd.DataFrame(data)
        predictions_array = np.array(predictions)
        outcomes_array = np.array(actual_outcomes) if actual_outcomes else None
        
        # Monitor model
        results = await ml_drift_detection_service.monitor_model(
            model_name=model_name,
            current_data=df,
            current_predictions=predictions_array,
            actual_outcomes=outcomes_array,
            db=db
        )
        
        return {
            "status": "success",
            "data": results
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Model monitoring failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Model monitoring failed")


@router.post("/monitor/batch/{model_name}")
@rate_limit(tier="premium")
async def monitor_model_batch(
    model_name: str,
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.SYSTEM_ADMIN])),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Monitor model with batch data upload
    Upload CSV file with data, predictions, and optionally actual outcomes
    """
    
    # Validate file type
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")
    
    try:
        # Read CSV file
        contents = await file.read()
        df = pd.read_csv(pd.io.common.BytesIO(contents))
        
        # Extract predictions and outcomes
        if 'predictions' not in df.columns:
            raise HTTPException(status_code=400, detail="CSV must contain 'predictions' column")
        
        predictions = df['predictions'].values
        actual_outcomes = df['actual'].values if 'actual' in df.columns else None
        
        # Remove prediction/outcome columns from features
        feature_cols = [col for col in df.columns if col not in ['predictions', 'actual']]
        feature_data = df[feature_cols]
        
        # Schedule background monitoring
        background_tasks.add_task(
            ml_drift_detection_service.monitor_model,
            model_name=model_name,
            current_data=feature_data,
            current_predictions=predictions,
            actual_outcomes=actual_outcomes,
            db=db
        )
        
        return {
            "status": "success",
            "message": f"Batch monitoring scheduled for {len(df)} samples",
            "data": {
                "model_name": model_name,
                "sample_count": len(df),
                "feature_count": len(feature_cols),
                "has_actual_outcomes": actual_outcomes is not None
            }
        }
        
    except Exception as e:
        logger.error(f"Batch monitoring failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to process file: {str(e)}")


@router.get("/health")
@rate_limit(tier="standard")
async def get_model_health(
    model_name: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.ANALYTICS_VIEW]))
) -> Dict[str, Any]:
    """
    Get health status of ML models
    Monitor overall health and drift status of models
    """
    
    health_status = await ml_drift_detection_service.get_model_health_status(
        model_name=model_name
    )
    
    # Calculate summary statistics
    total_models = len(health_status)
    healthy_models = sum(1 for m in health_status.values() if m["status"] == "healthy")
    drift_detected = sum(1 for m in health_status.values() if m["drift_detected"])
    
    return {
        "status": "success",
        "data": {
            "summary": {
                "total_models": total_models,
                "healthy_models": healthy_models,
                "unhealthy_models": total_models - healthy_models,
                "drift_detected": drift_detected,
                "health_percentage": (healthy_models / total_models * 100) if total_models > 0 else 100
            },
            "models": health_status
        }
    }


@router.get("/drift/history")
@rate_limit(tier="standard")
async def get_drift_history(
    model_name: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    severity: Optional[DriftSeverity] = None,
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.ANALYTICS_VIEW]))
) -> Dict[str, Any]:
    """
    Get drift detection history
    View historical drift events and patterns
    """
    
    history = await ml_drift_detection_service.get_drift_history(
        model_name=model_name,
        start_date=start_date,
        end_date=end_date,
        severity_filter=severity
    )
    
    # Limit results
    history = history[:limit]
    
    # Calculate statistics
    if history:
        drift_types_count = {}
        severity_count = {}
        
        for event in history:
            drift_results = event["drift_results"]
            
            # Count drift types
            for drift_type in drift_results.get("drift_types", []):
                drift_types_count[drift_type] = drift_types_count.get(drift_type, 0) + 1
            
            # Count severity
            severity_level = drift_results.get("severity", "minimal")
            severity_count[severity_level] = severity_count.get(severity_level, 0) + 1
        
        statistics = {
            "total_events": len(history),
            "drift_types": drift_types_count,
            "severity_distribution": severity_count
        }
    else:
        statistics = {
            "total_events": 0,
            "drift_types": {},
            "severity_distribution": {}
        }
    
    return {
        "status": "success",
        "data": {
            "history": history,
            "statistics": statistics,
            "filters": {
                "model_name": model_name,
                "start_date": start_date.isoformat() if start_date else None,
                "end_date": end_date.isoformat() if end_date else None,
                "severity": severity.value if severity else None
            }
        }
    }


@router.get("/alerts")
@rate_limit(tier="standard")
async def get_drift_alerts(
    status: str = Query("active", regex="^(active|resolved|all)$"),
    severity: Optional[DriftSeverity] = None,
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.ANALYTICS_VIEW]))
) -> Dict[str, Any]:
    """
    Get active drift alerts
    View and manage ML model drift alerts
    """
    
    from core.cache import cache_service
    
    # Get all drift alerts
    pattern = "ml_drift_alert:*"
    alert_keys = await cache_service.keys(pattern)
    
    alerts = []
    for key in alert_keys[:limit * 2]:  # Get extra to account for filtering
        alert_data = await cache_service.get(key)
        if alert_data:
            alert = json.loads(alert_data) if isinstance(alert_data, str) else alert_data
            
            # Apply filters
            if status != "all" and alert.get("status", "active") != status:
                continue
            
            if severity and alert.get("severity") != severity.value:
                continue
            
            alerts.append(alert)
    
    # Sort by creation date
    alerts.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    alerts = alerts[:limit]
    
    # Count by status
    active_count = sum(1 for a in alerts if a.get("status") == "active")
    resolved_count = sum(1 for a in alerts if a.get("status") == "resolved")
    
    return {
        "status": "success",
        "data": {
            "alerts": alerts,
            "total": len(alerts),
            "active_count": active_count,
            "resolved_count": resolved_count,
            "filters": {
                "status": status,
                "severity": severity.value if severity else None
            }
        }
    }


@router.put("/alerts/{alert_id}/resolve")
@rate_limit(tier="standard")
async def resolve_drift_alert(
    alert_id: str,
    resolution_notes: str,
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.SYSTEM_ADMIN])),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Resolve a drift alert
    Mark drift alert as resolved with notes
    """
    
    from core.cache import cache_service
    from core.audit_logger import audit_logger
    
    # Find alert
    alert_key = None
    pattern = f"ml_drift_alert:*:{alert_id}"
    keys = await cache_service.keys(pattern)
    
    if not keys:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    alert_key = keys[0]
    alert_data = await cache_service.get(alert_key)
    
    if not alert_data:
        raise HTTPException(status_code=404, detail="Alert data not found")
    
    alert = json.loads(alert_data) if isinstance(alert_data, str) else alert_data
    
    # Update alert status
    alert["status"] = "resolved"
    alert["resolved_at"] = datetime.utcnow().isoformat()
    alert["resolved_by"] = str(current_user.id)
    alert["resolution_notes"] = resolution_notes
    
    # Save updated alert
    await cache_service.set(alert_key, alert, ttl=86400 * 30)  # Keep for 30 days
    
    # Log audit event
    await audit_logger.log_event(
        event_type="ML_DRIFT_ALERT_RESOLVED",
        user_id=str(current_user.id),
        resource_type="ml_drift_alert",
        resource_id=alert_id,
        details={
            "model_name": alert.get("model_name"),
            "severity": alert.get("severity"),
            "resolution_notes": resolution_notes
        },
        db=db
    )
    
    return {
        "status": "success",
        "message": "Alert resolved successfully",
        "data": alert
    }


@router.post("/thresholds")
@rate_limit(tier="premium")
async def update_drift_thresholds(
    thresholds: Dict[str, float],
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.SYSTEM_ADMIN]))
) -> Dict[str, Any]:
    """
    Update drift detection thresholds
    Configure sensitivity of drift detection
    """
    
    # Validate threshold values
    for metric, value in thresholds.items():
        if not 0 < value < 1:
            raise HTTPException(
                status_code=400,
                detail=f"Threshold value for {metric} must be between 0 and 1"
            )
    
    result = await ml_drift_detection_service.update_drift_thresholds(thresholds)
    
    return {
        "status": "success",
        "data": result
    }


@router.get("/thresholds")
@rate_limit(tier="standard")
async def get_drift_thresholds(
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.ANALYTICS_VIEW]))
) -> Dict[str, Any]:
    """
    Get current drift detection thresholds
    View configured drift detection sensitivity
    """
    
    return {
        "status": "success",
        "data": {
            "thresholds": ml_drift_detection_service.drift_thresholds,
            "descriptions": {
                "psi": "Population Stability Index - measures distribution shift",
                "kl_divergence": "Kullback-Leibler divergence - measures distribution difference",
                "js_divergence": "Jensen-Shannon divergence - symmetric distribution measure",
                "wasserstein": "Wasserstein distance - measures distribution distance",
                "performance_drop": "Acceptable performance degradation percentage"
            }
        }
    }


@router.post("/retrain/{model_name}")
@rate_limit(tier="premium")
async def schedule_model_retraining(
    model_name: str,
    reason: str,
    priority: str = Query("normal", regex="^(urgent|high|normal|low)$"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.SYSTEM_ADMIN])),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Schedule model retraining
    Manually trigger model retraining based on drift or performance issues
    """
    
    from core.cache import cache_service
    from core.audit_logger import audit_logger
    import uuid
    
    # Create retraining job
    job_id = str(uuid.uuid4())
    job_data = {
        "job_id": job_id,
        "model_name": model_name,
        "reason": reason,
        "priority": priority,
        "requested_by": str(current_user.id),
        "requested_at": datetime.utcnow().isoformat(),
        "status": "scheduled"
    }
    
    # Add to retraining queue based on priority
    queue_name = f"ml_retraining_queue:{priority}"
    await cache_service.lpush(queue_name, job_data)
    
    # Log audit event
    await audit_logger.log_event(
        event_type="ML_MODEL_RETRAINING_SCHEDULED",
        user_id=str(current_user.id),
        resource_type="ml_model",
        resource_id=model_name,
        details={
            "job_id": job_id,
            "reason": reason,
            "priority": priority
        },
        db=db
    )
    
    return {
        "status": "success",
        "message": f"Model retraining scheduled with {priority} priority",
        "data": {
            "job_id": job_id,
            "model_name": model_name,
            "priority": priority,
            "estimated_start": "Based on queue position and priority"
        }
    }


@router.get("/performance/{model_name}")
@rate_limit(tier="standard")
async def get_model_performance(
    model_name: str,
    time_range: str = Query("7d", regex="^(1d|7d|30d|90d)$"),
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.ANALYTICS_VIEW]))
) -> Dict[str, Any]:
    """
    Get model performance metrics
    View detailed performance metrics and trends
    """
    
    # Get current performance
    health_status = await ml_drift_detection_service.get_model_health_status(model_name)
    
    if model_name not in health_status:
        raise HTTPException(status_code=404, detail="Model not found")
    
    model_health = health_status[model_name]
    
    # Get drift history for time range
    time_ranges = {
        "1d": timedelta(days=1),
        "7d": timedelta(days=7),
        "30d": timedelta(days=30),
        "90d": timedelta(days=90)
    }
    
    start_date = datetime.utcnow() - time_ranges[time_range]
    
    history = await ml_drift_detection_service.get_drift_history(
        model_name=model_name,
        start_date=start_date
    )
    
    # Calculate performance trends
    performance_over_time = []
    drift_events = []
    
    for event in history:
        timestamp = event["timestamp"]
        drift_results = event["drift_results"]
        
        if "performance_drift" in drift_results.get("metrics", {}):
            perf_metrics = drift_results["metrics"]["performance_drift"]["current_metrics"]
            performance_over_time.append({
                "timestamp": timestamp,
                "metrics": perf_metrics
            })
        
        if drift_results.get("drift_detected"):
            drift_events.append({
                "timestamp": timestamp,
                "severity": drift_results["severity"],
                "types": drift_results["drift_types"]
            })
    
    return {
        "status": "success",
        "data": {
            "model_name": model_name,
            "current_status": model_health,
            "performance_trend": performance_over_time,
            "drift_events": drift_events,
            "time_range": time_range,
            "summary": {
                "total_drift_events": len(drift_events),
                "critical_events": sum(1 for e in drift_events if e["severity"] == "critical"),
                "last_drift": drift_events[0]["timestamp"] if drift_events else None
            }
        }
    }


@router.get("/models")
@rate_limit(tier="standard")
async def list_monitored_models(
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.ANALYTICS_VIEW]))
) -> Dict[str, Any]:
    """
    List all monitored ML models
    Get overview of all models being monitored for drift
    """
    
    models = []
    
    for model_name, config in ml_drift_detection_service.monitored_models.items():
        models.append({
            "name": model_name,
            "type": config["type"],
            "monitored_metrics": config["metrics"],
            "input_features": config["input_features"],
            "update_frequency": config["update_frequency"],
            "last_checked": config["last_checked"].isoformat() if config["last_checked"] else None
        })
    
    return {
        "status": "success",
        "data": {
            "models": models,
            "total": len(models)
        }
    }


@router.post("/baseline/{model_name}/reset")
@rate_limit(tier="premium")
async def reset_model_baseline(
    model_name: str,
    baseline_type: str = Query(..., regex="^(all|distribution|performance|predictions|correlations)$"),
    current_user: User = Depends(get_current_user),
    _: User = Depends(PermissionChecker([Permission.SYSTEM_ADMIN])),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Reset model baseline
    Reset baseline metrics for drift detection
    """
    
    from core.cache import cache_service
    from core.audit_logger import audit_logger
    
    # Delete baseline data based on type
    if baseline_type == "all":
        keys_to_delete = [
            f"ml_baseline:distribution:{model_name}",
            f"ml_baseline:predictions:{model_name}",
            f"ml_baseline:performance:{model_name}",
            f"ml_baseline:correlations:{model_name}"
        ]
    else:
        keys_to_delete = [f"ml_baseline:{baseline_type}:{model_name}"]
    
    deleted_count = 0
    for key in keys_to_delete:
        result = await cache_service.delete(key)
        if result:
            deleted_count += 1
    
    # Log audit event
    await audit_logger.log_event(
        event_type="ML_MODEL_BASELINE_RESET",
        user_id=str(current_user.id),
        resource_type="ml_model",
        resource_id=model_name,
        details={
            "baseline_type": baseline_type,
            "keys_deleted": deleted_count
        },
        db=db
    )
    
    return {
        "status": "success",
        "message": f"Baseline reset for {model_name}",
        "data": {
            "model_name": model_name,
            "baseline_type": baseline_type,
            "deleted_count": deleted_count
        }
    }