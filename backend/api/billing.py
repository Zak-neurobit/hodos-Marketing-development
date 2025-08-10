"""
Billing and Subscription API Endpoints
Handle payments, subscriptions, and usage tracking
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, date
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel, Field
from loguru import logger
import stripe
import hmac
import hashlib

from core.database import get_db
from core.config import settings
from models import User, Workspace, Subscription, SubscriptionPlan
from services.billing_service import BillingService
from .auth import get_current_user

router = APIRouter()

# Global service instance
billing_service = BillingService()


class CreateSubscriptionRequest(BaseModel):
    """Request to create subscription"""
    workspace_id: UUID
    plan_slug: str = Field(..., regex="^(free|starter|professional|enterprise)$")
    billing_period: str = Field(default="monthly", regex="^(monthly|yearly)$")
    payment_method_id: str
    coupon_code: Optional[str] = None


class UpdateSubscriptionRequest(BaseModel):
    """Request to update subscription"""
    new_plan_slug: Optional[str] = Field(None, regex="^(free|starter|professional|enterprise)$")
    billing_period: Optional[str] = Field(None, regex="^(monthly|yearly)$")


class CancelSubscriptionRequest(BaseModel):
    """Request to cancel subscription"""
    reason: Optional[str] = Field(None, max_length=100)
    feedback: Optional[str] = Field(None, max_length=500)


class RecordUsageRequest(BaseModel):
    """Request to record usage"""
    workspace_id: UUID
    usage_type: str = Field(..., regex="^(ai_content|ai_image|ai_optimization|api_call)$")
    quantity: int = Field(default=1, ge=1)
    feature: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class ApplyCouponRequest(BaseModel):
    """Request to apply coupon"""
    workspace_id: UUID
    coupon_code: str = Field(..., min_length=3, max_length=50)


@router.get("/plans")
async def list_subscription_plans(
    include_inactive: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[Dict[str, Any]]:
    """List available subscription plans"""
    
    plans = await billing_service.get_available_plans(
        include_inactive=include_inactive,
        db=db
    )
    
    return [
        {
            "id": str(plan.id),
            "name": plan.name,
            "slug": plan.slug,
            "price_monthly": float(plan.price_monthly),
            "price_yearly": float(plan.price_yearly),
            "currency": plan.currency,
            "features": plan.features,
            "limits": {
                "ai_content_credits": plan.ai_content_credits,
                "ai_image_credits": plan.ai_image_credits,
                "ai_optimization_runs": plan.ai_optimization_runs,
                "max_campaigns": plan.max_campaigns,
                "max_platforms": plan.max_platforms,
                "max_users": plan.max_users
            },
            "is_featured": plan.is_featured
        }
        for plan in plans
    ]


@router.post("/subscriptions/create")
async def create_subscription(
    request: CreateSubscriptionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create a new subscription"""
    
    # Verify workspace ownership
    result = await db.execute(
        select(Workspace).where(
            and_(
                Workspace.id == request.workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
    )
    workspace = result.scalar_one_or_none()
    
    if not workspace:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        subscription = await billing_service.create_subscription(
            workspace_id=str(request.workspace_id),
            plan_slug=request.plan_slug,
            payment_method_id=request.payment_method_id,
            billing_period=request.billing_period,
            coupon_code=request.coupon_code,
            db=db
        )
        
        return {
            "subscription_id": str(subscription.id),
            "status": subscription.status,
            "plan": subscription.plan.name,
            "billing_period": subscription.billing_period,
            "trial_end": subscription.trial_end.isoformat() if subscription.trial_end else None,
            "current_period_end": subscription.current_period_end.isoformat(),
            "message": "Subscription created successfully"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating subscription: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/subscriptions/{workspace_id}")
async def get_subscription(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get subscription details for workspace"""
    
    # Verify workspace access
    result = await db.execute(
        select(Workspace).where(
            and_(
                Workspace.id == workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
    )
    workspace = result.scalar_one_or_none()
    
    if not workspace:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get subscription
    result = await db.execute(
        select(Subscription).where(
            and_(
                Subscription.workspace_id == workspace_id,
                Subscription.status.in_(["active", "trialing", "past_due"])
            )
        )
    )
    subscription = result.scalar_one_or_none()
    
    if not subscription:
        return {"status": "no_subscription"}
    
    return {
        "subscription_id": str(subscription.id),
        "status": subscription.status,
        "plan": {
            "name": subscription.plan.name,
            "slug": subscription.plan.slug,
            "price": float(subscription.plan.price_monthly if subscription.billing_period == "monthly" else subscription.plan.price_yearly)
        },
        "billing_period": subscription.billing_period,
        "trial_end": subscription.trial_end.isoformat() if subscription.trial_end else None,
        "current_period_start": subscription.current_period_start.isoformat(),
        "current_period_end": subscription.current_period_end.isoformat(),
        "canceled_at": subscription.canceled_at.isoformat() if subscription.canceled_at else None
    }


@router.put("/subscriptions/{subscription_id}")
async def update_subscription(
    subscription_id: UUID,
    request: UpdateSubscriptionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Update subscription plan or billing period"""
    
    # Verify subscription ownership
    result = await db.execute(
        select(Subscription).join(Workspace).where(
            and_(
                Subscription.id == subscription_id,
                Workspace.owner_id == current_user.id
            )
        )
    )
    subscription = result.scalar_one_or_none()
    
    if not subscription:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        updated_subscription = await billing_service.update_subscription(
            subscription_id=str(subscription_id),
            new_plan_slug=request.new_plan_slug,
            billing_period=request.billing_period,
            db=db
        )
        
        return {
            "subscription_id": str(updated_subscription.id),
            "status": updated_subscription.status,
            "plan": updated_subscription.plan.name,
            "billing_period": updated_subscription.billing_period,
            "message": "Subscription updated successfully"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating subscription: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/subscriptions/{subscription_id}/cancel")
async def cancel_subscription(
    subscription_id: UUID,
    request: CancelSubscriptionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Cancel subscription at end of billing period"""
    
    # Verify subscription ownership
    result = await db.execute(
        select(Subscription).join(Workspace).where(
            and_(
                Subscription.id == subscription_id,
                Workspace.owner_id == current_user.id
            )
        )
    )
    subscription = result.scalar_one_or_none()
    
    if not subscription:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        canceled_subscription = await billing_service.cancel_subscription(
            subscription_id=str(subscription_id),
            reason=request.reason,
            feedback=request.feedback,
            db=db
        )
        
        return {
            "subscription_id": str(canceled_subscription.id),
            "status": "canceled",
            "canceled_at": canceled_subscription.canceled_at.isoformat(),
            "end_date": canceled_subscription.current_period_end.isoformat(),
            "message": "Subscription will be canceled at end of billing period"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error canceling subscription: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/usage/record")
async def record_usage(
    request: RecordUsageRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Record usage of AI or platform features"""
    
    # Verify workspace access
    result = await db.execute(
        select(Workspace).where(
            and_(
                Workspace.id == request.workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
    )
    workspace = result.scalar_one_or_none()
    
    if not workspace:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        usage_record = await billing_service.record_usage(
            workspace_id=str(request.workspace_id),
            usage_type=request.usage_type,
            quantity=request.quantity,
            feature=request.feature,
            metadata=request.metadata,
            db=db
        )
        
        return {
            "usage_id": str(usage_record.id),
            "usage_type": usage_record.usage_type,
            "quantity": usage_record.quantity,
            "credits_used": usage_record.credits_used,
            "recorded_at": usage_record.recorded_at.isoformat()
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error recording usage: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/usage/{workspace_id}")
async def get_usage_summary(
    workspace_id: UUID,
    month: Optional[str] = Query(None, regex="^\\d{4}-\\d{2}$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get usage summary for workspace"""
    
    # Verify workspace access
    result = await db.execute(
        select(Workspace).where(
            and_(
                Workspace.id == workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
    )
    workspace = result.scalar_one_or_none()
    
    if not workspace:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        usage_summary = await billing_service.get_usage_summary(
            workspace_id=str(workspace_id),
            month=month,
            db=db
        )
        
        return usage_summary
        
    except Exception as e:
        logger.error(f"Error getting usage summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/coupons/apply")
async def apply_coupon(
    request: ApplyCouponRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Apply coupon to workspace"""
    
    # Verify workspace ownership
    result = await db.execute(
        select(Workspace).where(
            and_(
                Workspace.id == request.workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
    )
    workspace = result.scalar_one_or_none()
    
    if not workspace:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        coupon_result = await billing_service.apply_coupon(
            workspace_id=str(request.workspace_id),
            coupon_code=request.coupon_code,
            db=db
        )
        
        return coupon_result
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error applying coupon: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/webhooks/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(None),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """Handle Stripe webhook events"""
    
    # Get raw body
    body = await request.body()
    
    # Verify webhook signature
    try:
        event = stripe.Webhook.construct_event(
            body,
            stripe_signature,
            settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    # Process webhook
    try:
        await billing_service.process_webhook(
            event_type=event["type"],
            event_data=event,
            source="stripe",
            external_id=event["id"],
            db=db
        )
        
        return {"status": "success"}
        
    except Exception as e:
        logger.error(f"Error processing webhook: {e}")
        # Return success to prevent retries
        return {"status": "success"}


@router.get("/invoices/{workspace_id}")
async def list_invoices(
    workspace_id: UUID,
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """List invoices for workspace"""
    
    # Verify workspace access
    result = await db.execute(
        select(Workspace).where(
            and_(
                Workspace.id == workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
    )
    workspace = result.scalar_one_or_none()
    
    if not workspace:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get invoices (simplified - would need to join with Invoice model)
    return {
        "invoices": [],
        "total": 0,
        "limit": limit,
        "offset": offset
    }


@router.get("/payment-methods/{workspace_id}")
async def list_payment_methods(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[Dict[str, Any]]:
    """List payment methods for workspace"""
    
    # Verify workspace access
    result = await db.execute(
        select(Workspace).where(
            and_(
                Workspace.id == workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
    )
    workspace = result.scalar_one_or_none()
    
    if not workspace:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get payment methods (simplified - would need to join with PaymentMethod model)
    return []