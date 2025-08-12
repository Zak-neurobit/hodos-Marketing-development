"""
ML API Endpoints
RESTful API for ML predictions and model management
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..auth import get_current_user
from ..models import User
from ..config import get_settings
from ..ml.inference_service import MLInferenceService
from ..ml.training_service import ModelTrainingService
from loguru import logger

router = APIRouter(prefix="/api/ml", tags=["ML Predictions"])


# Request/Response Models
class ConversionPredictionRequest(BaseModel):
    """Request for conversion prediction."""
    customer_id: int
    campaign_data: Optional[Dict[str, Any]] = None
    use_cache: bool = True


class CTRPredictionRequest(BaseModel):
    """Request for CTR prediction."""
    platform: str = "google"
    ad_format: str = "display"
    campaign_type: str = "awareness"
    channel: str = "search"
    industry: str = "technology"
    company_size: str = "medium"
    impressions: int = 1000
    hour: Optional[int] = None
    dayofweek: Optional[int] = None


class LTVPredictionRequest(BaseModel):
    """Request for LTV prediction."""
    customer_id: int
    use_cache: bool = True


class ChurnPredictionRequest(BaseModel):
    """Request for churn prediction."""
    customer_id: int
    use_cache: bool = True


class BudgetOptimizationRequest(BaseModel):
    """Request for budget optimization."""
    total_budget: float = Field(..., gt=0)
    channels: Optional[List[str]] = None
    constraints: Optional[Dict[str, Any]] = None
    use_cache: bool = True


class BatchPredictionRequest(BaseModel):
    """Request for batch predictions."""
    predictions: List[Dict[str, Any]]


class ModelTrainingRequest(BaseModel):
    """Request for model training."""
    model_type: str = Field(..., regex="^(conversion|ctr|ltv|churn|budget)$")
    hyperparameters: Optional[Dict[str, Any]] = None
    validation_split: float = Field(0.2, ge=0.1, le=0.5)


class PredictionResponse(BaseModel):
    """Generic prediction response."""
    status: str = "success"
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)


class TrainingResponse(BaseModel):
    """Model training response."""
    status: str
    model_type: str
    run_id: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None
    message: Optional[str] = None


# Endpoints
@router.post("/predict/conversion", response_model=PredictionResponse)
async def predict_conversion(
    request: ConversionPredictionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings = Depends(get_settings)
):
    """
    Predict conversion probability for a customer.
    
    Returns conversion probability, confidence level, and key factors.
    """
    try:
        inference_service = MLInferenceService(db, settings)
        
        result = await inference_service.predict_conversion(
            customer_id=request.customer_id,
            campaign_data=request.campaign_data,
            use_cache=request.use_cache
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return PredictionResponse(data=result)
        
    except Exception as e:
        logger.error(f"Conversion prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/predict/ctr", response_model=PredictionResponse)
async def predict_ctr(
    request: CTRPredictionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings = Depends(get_settings)
):
    """
    Predict click-through rate for an ad configuration.
    
    Returns predicted CTR, expected clicks, and optimization suggestions.
    """
    try:
        inference_service = MLInferenceService(db, settings)
        
        ad_data = request.dict()
        result = await inference_service.predict_ctr(
            ad_data=ad_data,
            use_cache=True
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return PredictionResponse(data=result)
        
    except Exception as e:
        logger.error(f"CTR prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/predict/ltv", response_model=PredictionResponse)
async def predict_ltv(
    request: LTVPredictionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings = Depends(get_settings)
):
    """
    Predict lifetime value for a customer.
    
    Returns predicted LTV with confidence interval and growth recommendations.
    """
    try:
        inference_service = MLInferenceService(db, settings)
        
        result = await inference_service.predict_ltv(
            customer_id=request.customer_id,
            use_cache=request.use_cache
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return PredictionResponse(data=result)
        
    except Exception as e:
        logger.error(f"LTV prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/predict/churn", response_model=PredictionResponse)
async def predict_churn(
    request: ChurnPredictionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings = Depends(get_settings)
):
    """
    Predict churn probability for a customer.
    
    Returns churn probability, risk factors, and retention recommendations.
    """
    try:
        inference_service = MLInferenceService(db, settings)
        
        result = await inference_service.predict_churn(
            customer_id=request.customer_id,
            use_cache=request.use_cache
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return PredictionResponse(data=result)
        
    except Exception as e:
        logger.error(f"Churn prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/optimize/budget", response_model=PredictionResponse)
async def optimize_budget(
    request: BudgetOptimizationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings = Depends(get_settings)
):
    """
    Get optimal budget allocation across marketing channels.
    
    Returns recommended allocation percentages and expected performance.
    """
    try:
        inference_service = MLInferenceService(db, settings)
        
        result = await inference_service.optimize_budget(
            total_budget=request.total_budget,
            channels=request.channels,
            constraints=request.constraints,
            use_cache=request.use_cache
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return PredictionResponse(data=result)
        
    except Exception as e:
        logger.error(f"Budget optimization error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/predict/batch", response_model=PredictionResponse)
async def batch_predict(
    request: BatchPredictionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings = Depends(get_settings)
):
    """
    Make batch predictions for multiple requests.
    
    Supports all prediction types in a single request.
    """
    try:
        inference_service = MLInferenceService(db, settings)
        
        results = await inference_service.batch_predict(request.predictions)
        
        return PredictionResponse(data={"predictions": results})
        
    except Exception as e:
        logger.error(f"Batch prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/insights/customer/{customer_id}", response_model=PredictionResponse)
async def get_customer_insights(
    customer_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings = Depends(get_settings)
):
    """
    Get comprehensive ML insights for a customer.
    
    Combines conversion, LTV, and churn predictions with recommendations.
    """
    try:
        inference_service = MLInferenceService(db, settings)
        
        insights = await inference_service.get_unified_customer_insights(customer_id)
        
        return PredictionResponse(data=insights)
        
    except Exception as e:
        logger.error(f"Customer insights error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Model Management Endpoints
@router.post("/models/train", response_model=TrainingResponse)
async def train_model(
    request: ModelTrainingRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings = Depends(get_settings)
):
    """
    Trigger training for a specific model.
    
    Training runs asynchronously in the background.
    """
    try:
        # Check admin permissions
        if not current_user.is_superuser:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        training_service = ModelTrainingService(db, settings)
        
        # Start training in background
        background_tasks.add_task(
            training_service.train_model,
            model_type=request.model_type,
            hyperparameters=request.hyperparameters,
            validation_split=request.validation_split
        )
        
        return TrainingResponse(
            status="training_started",
            model_type=request.model_type,
            message=f"Training started for {request.model_type} model"
        )
        
    except Exception as e:
        logger.error(f"Model training error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/models/train-all")
async def train_all_models(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings = Depends(get_settings)
):
    """
    Trigger training for all models in the pipeline.
    
    Training runs asynchronously in the background.
    """
    try:
        # Check admin permissions
        if not current_user.is_superuser:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        training_service = ModelTrainingService(db, settings)
        
        # Start training in background
        background_tasks.add_task(training_service.train_all_models)
        
        return {
            "status": "training_started",
            "message": "Training started for all models"
        }
        
    except Exception as e:
        logger.error(f"Batch training error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/models/status")
async def get_model_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings = Depends(get_settings)
):
    """
    Get training status for all models.
    
    Returns version, training date, and performance metrics.
    """
    try:
        training_service = ModelTrainingService(db, settings)
        
        status = training_service.get_model_status()
        
        return {"status": "success", "models": status}
        
    except Exception as e:
        logger.error(f"Status check error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/models/evaluate")
async def evaluate_models(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings = Depends(get_settings)
):
    """
    Evaluate all trained models on recent data.
    
    Returns performance metrics for each model.
    """
    try:
        training_service = ModelTrainingService(db, settings)
        
        evaluation_results = await training_service.evaluate_models()
        
        return {"status": "success", "evaluations": evaluation_results}
        
    except Exception as e:
        logger.error(f"Evaluation error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Feature importance endpoint
@router.get("/models/{model_type}/features")
async def get_feature_importance(
    model_type: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings = Depends(get_settings)
):
    """
    Get feature importance for a specific model.
    
    Returns top features and their importance scores.
    """
    try:
        training_service = ModelTrainingService(db, settings)
        
        if model_type not in training_service.models:
            raise HTTPException(status_code=404, detail=f"Model {model_type} not found")
        
        model = training_service.models[model_type]
        
        if not model.is_trained:
            raise HTTPException(status_code=400, detail=f"Model {model_type} not trained")
        
        feature_importance = model.get_feature_importance()
        
        # Get top 20 features
        top_features = dict(list(feature_importance.items())[:20])
        
        return {
            "status": "success",
            "model_type": model_type,
            "top_features": top_features,
            "total_features": len(feature_importance)
        }
        
    except Exception as e:
        logger.error(f"Feature importance error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Real-time monitoring endpoint
@router.get("/monitoring/drift")
async def check_model_drift(
    model_type: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings = Depends(get_settings)
):
    """
    Check for model drift and performance degradation.
    
    Compares recent predictions with historical baselines.
    """
    try:
        # Check admin permissions
        if not current_user.is_superuser:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # TODO: Implement drift detection
        # This would compare recent model performance with training metrics
        
        return {
            "status": "success",
            "drift_detected": False,
            "message": "Model drift monitoring not yet implemented"
        }
        
    except Exception as e:
        logger.error(f"Drift detection error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))