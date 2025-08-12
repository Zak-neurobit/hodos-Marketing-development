"""
Stripe payment processing service
"""

import stripe
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.config_secure import settings
from core.cache import cache, cached
from models.subscription import (
    Subscription, SubscriptionPlan, SubscriptionStatus,
    Invoice, PaymentMethod, UsageRecord
)
from models.workspace import Workspace
from models.user import User

# Initialize Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY


class StripeService:
    """Handle all Stripe payment operations"""
    
    async def create_customer(
        self,
        user: User,
        workspace: Workspace,
        payment_method_id: Optional[str] = None
    ) -> str:
        """Create or get Stripe customer"""
        
        # Check if customer already exists
        if workspace.stripe_customer_id:
            return workspace.stripe_customer_id
        
        # Create customer in Stripe
        customer_data = {
            "email": user.email,
            "name": workspace.name,
            "metadata": {
                "workspace_id": str(workspace.id),
                "user_id": str(user.id),
                "platform": "hodos_marketing"
            }
        }
        
        if payment_method_id:
            customer_data["payment_method"] = payment_method_id
            customer_data["invoice_settings"] = {
                "default_payment_method": payment_method_id
            }
        
        customer = stripe.Customer.create(**customer_data)
        
        # Store customer ID
        workspace.stripe_customer_id = customer.id
        
        return customer.id
    
    async def create_subscription(
        self,
        db: AsyncSession,
        workspace_id: str,
        plan_id: str,
        payment_method_id: Optional[str] = None,
        trial_days: int = 14
    ) -> Subscription:
        """Create a new subscription"""
        
        # Get workspace and plan
        workspace = await db.get(Workspace, workspace_id)
        plan = await db.get(SubscriptionPlan, plan_id)
        
        if not workspace or not plan:
            raise ValueError("Invalid workspace or plan")
        
        # Ensure customer exists
        if not workspace.stripe_customer_id:
            user = await db.get(User, workspace.owner_id)
            customer_id = await self.create_customer(user, workspace, payment_method_id)
            await db.commit()
        else:
            customer_id = workspace.stripe_customer_id
            
            # Attach payment method if provided
            if payment_method_id:
                stripe.PaymentMethod.attach(
                    payment_method_id,
                    customer=customer_id
                )
                stripe.Customer.modify(
                    customer_id,
                    invoice_settings={
                        "default_payment_method": payment_method_id
                    }
                )
        
        # Create subscription in Stripe
        subscription_data = {
            "customer": customer_id,
            "items": [{"price": plan.stripe_price_id}],
            "metadata": {
                "workspace_id": str(workspace_id),
                "plan_id": str(plan_id)
            },
            "expand": ["latest_invoice.payment_intent"]
        }
        
        if trial_days > 0:
            subscription_data["trial_period_days"] = trial_days
        
        stripe_subscription = stripe.Subscription.create(**subscription_data)
        
        # Create subscription record
        subscription = Subscription(
            workspace_id=workspace_id,
            plan_id=plan_id,
            stripe_subscription_id=stripe_subscription.id,
            stripe_customer_id=customer_id,
            status=SubscriptionStatus(stripe_subscription.status),
            current_period_start=datetime.fromtimestamp(stripe_subscription.current_period_start),
            current_period_end=datetime.fromtimestamp(stripe_subscription.current_period_end),
            trial_start=datetime.fromtimestamp(stripe_subscription.trial_start) if stripe_subscription.trial_start else None,
            trial_end=datetime.fromtimestamp(stripe_subscription.trial_end) if stripe_subscription.trial_end else None
        )
        
        db.add(subscription)
        await db.commit()
        
        # Clear cache
        await cache.delete(f"subscription:workspace:{workspace_id}")
        
        return subscription
    
    async def cancel_subscription(
        self,
        db: AsyncSession,
        subscription_id: str,
        immediately: bool = False,
        reason: Optional[str] = None
    ) -> Subscription:
        """Cancel a subscription"""
        
        subscription = await db.get(Subscription, subscription_id)
        if not subscription:
            raise ValueError("Subscription not found")
        
        # Cancel in Stripe
        if immediately:
            stripe_sub = stripe.Subscription.delete(subscription.stripe_subscription_id)
        else:
            stripe_sub = stripe.Subscription.modify(
                subscription.stripe_subscription_id,
                cancel_at_period_end=True
            )
        
        # Update local record
        subscription.status = SubscriptionStatus(stripe_sub.status)
        if immediately:
            subscription.canceled_at = datetime.utcnow()
        else:
            subscription.cancel_at = datetime.fromtimestamp(stripe_sub.cancel_at) if stripe_sub.cancel_at else None
        
        subscription.cancel_reason = reason
        
        await db.commit()
        
        # Clear cache
        await cache.delete(f"subscription:workspace:{subscription.workspace_id}")
        
        return subscription
    
    async def update_payment_method(
        self,
        db: AsyncSession,
        workspace_id: str,
        payment_method_id: str
    ) -> PaymentMethod:
        """Update default payment method"""
        
        workspace = await db.get(Workspace, workspace_id)
        if not workspace or not workspace.stripe_customer_id:
            raise ValueError("Invalid workspace")
        
        # Attach to customer
        stripe_pm = stripe.PaymentMethod.attach(
            payment_method_id,
            customer=workspace.stripe_customer_id
        )
        
        # Set as default
        stripe.Customer.modify(
            workspace.stripe_customer_id,
            invoice_settings={
                "default_payment_method": payment_method_id
            }
        )
        
        # Deactivate old default methods
        await db.execute(
            "UPDATE payment_methods SET is_default = false WHERE workspace_id = :workspace_id",
            {"workspace_id": workspace_id}
        )
        
        # Store payment method
        payment_method = PaymentMethod(
            workspace_id=workspace_id,
            stripe_payment_method_id=payment_method_id,
            type=stripe_pm.type,
            brand=stripe_pm.card.brand if stripe_pm.card else None,
            last4=stripe_pm.card.last4 if stripe_pm.card else None,
            exp_month=stripe_pm.card.exp_month if stripe_pm.card else None,
            exp_year=stripe_pm.card.exp_year if stripe_pm.card else None,
            is_default=True
        )
        
        db.add(payment_method)
        await db.commit()
        
        return payment_method
    
    async def record_usage(
        self,
        db: AsyncSession,
        subscription_id: str,
        metric: str,
        quantity: Decimal,
        metadata: Optional[Dict[str, Any]] = None
    ) -> UsageRecord:
        """Record metered usage"""
        
        subscription = await db.get(Subscription, subscription_id)
        if not subscription:
            raise ValueError("Subscription not found")
        
        # Create usage record
        usage_record = UsageRecord(
            subscription_id=subscription_id,
            metric=metric,
            quantity=quantity,
            metadata=metadata or {},
            period_start=subscription.current_period_start,
            period_end=subscription.current_period_end
        )
        
        db.add(usage_record)
        
        # Report to Stripe for metered billing
        if metric in ["api_calls", "ai_credits"]:
            stripe.SubscriptionItem.create_usage_record(
                subscription_item=self._get_subscription_item_id(subscription, metric),
                quantity=int(quantity),
                timestamp=int(datetime.utcnow().timestamp()),
                action="increment"
            )
        
        await db.commit()
        
        return usage_record
    
    async def handle_webhook(
        self,
        db: AsyncSession,
        payload: Dict[str, Any],
        signature: str
    ) -> Dict[str, Any]:
        """Process Stripe webhook events"""
        
        # Verify webhook signature
        try:
            event = stripe.Webhook.construct_event(
                payload, signature, settings.STRIPE_WEBHOOK_SECRET
            )
        except ValueError:
            raise ValueError("Invalid payload")
        except stripe.error.SignatureVerificationError:
            raise ValueError("Invalid signature")
        
        # Handle different event types
        if event["type"] == "customer.subscription.created":
            await self._handle_subscription_created(db, event["data"]["object"])
            
        elif event["type"] == "customer.subscription.updated":
            await self._handle_subscription_updated(db, event["data"]["object"])
            
        elif event["type"] == "customer.subscription.deleted":
            await self._handle_subscription_deleted(db, event["data"]["object"])
            
        elif event["type"] == "invoice.payment_succeeded":
            await self._handle_invoice_paid(db, event["data"]["object"])
            
        elif event["type"] == "invoice.payment_failed":
            await self._handle_invoice_failed(db, event["data"]["object"])
        
        return {"status": "success", "event_type": event["type"]}
    
    async def _handle_subscription_updated(
        self,
        db: AsyncSession,
        stripe_subscription: Dict[str, Any]
    ):
        """Update subscription from webhook"""
        
        # Find subscription
        result = await db.execute(
            select(Subscription).where(
                Subscription.stripe_subscription_id == stripe_subscription["id"]
            )
        )
        subscription = result.scalar_one_or_none()
        
        if subscription:
            # Update status and dates
            subscription.status = SubscriptionStatus(stripe_subscription["status"])
            subscription.current_period_start = datetime.fromtimestamp(
                stripe_subscription["current_period_start"]
            )
            subscription.current_period_end = datetime.fromtimestamp(
                stripe_subscription["current_period_end"]
            )
            
            await db.commit()
            
            # Clear cache
            await cache.delete(f"subscription:workspace:{subscription.workspace_id}")
    
    async def _handle_invoice_paid(
        self,
        db: AsyncSession,
        stripe_invoice: Dict[str, Any]
    ):
        """Handle successful payment"""
        
        # Find subscription
        result = await db.execute(
            select(Subscription).where(
                Subscription.stripe_subscription_id == stripe_invoice["subscription"]
            )
        )
        subscription = result.scalar_one_or_none()
        
        if subscription:
            # Create or update invoice record
            invoice = Invoice(
                subscription_id=subscription.id,
                stripe_invoice_id=stripe_invoice["id"],
                invoice_number=stripe_invoice["number"],
                status="paid",
                amount_due=Decimal(str(stripe_invoice["amount_due"] / 100)),
                amount_paid=Decimal(str(stripe_invoice["amount_paid"] / 100)),
                currency=stripe_invoice["currency"].upper(),
                paid_at=datetime.fromtimestamp(stripe_invoice["status_transitions"]["paid_at"]),
                period_start=datetime.fromtimestamp(stripe_invoice["period_start"]),
                period_end=datetime.fromtimestamp(stripe_invoice["period_end"]),
                invoice_pdf_url=stripe_invoice.get("invoice_pdf")
            )
            
            db.add(invoice)
            await db.commit()
    
    def _get_subscription_item_id(self, subscription: Subscription, metric: str) -> str:
        """Get Stripe subscription item ID for metric"""
        # This would need to be stored when creating the subscription
        # For now, return a placeholder
        return "si_placeholder"
    
    @cached(ttl=300)
    async def get_subscription_status(
        self,
        db: AsyncSession,
        workspace_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get current subscription status with caching"""
        
        result = await db.execute(
            select(Subscription).where(
                Subscription.workspace_id == workspace_id,
                Subscription.status == SubscriptionStatus.ACTIVE
            )
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            return None
        
        # Get plan details
        plan = await db.get(SubscriptionPlan, subscription.plan_id)
        
        # Calculate usage
        usage_result = await db.execute(
            select(UsageRecord).where(
                UsageRecord.subscription_id == subscription.id,
                UsageRecord.period_start == subscription.current_period_start
            )
        )
        usage_records = usage_result.scalars().all()
        
        usage_summary = {}
        for record in usage_records:
            if record.metric not in usage_summary:
                usage_summary[record.metric] = 0
            usage_summary[record.metric] += float(record.quantity)
        
        return {
            "subscription_id": str(subscription.id),
            "plan": {
                "name": plan.name,
                "tier": plan.tier,
                "price": float(plan.price),
                "interval": plan.interval,
                "limits": plan.limits
            },
            "status": subscription.status,
            "current_period_end": subscription.current_period_end.isoformat(),
            "cancel_at": subscription.cancel_at.isoformat() if subscription.cancel_at else None,
            "usage": usage_summary,
            "usage_percentage": {
                metric: (usage_summary.get(metric, 0) / plan.limits.get(metric, 1)) * 100
                for metric in plan.limits.keys()
            }
        }


# Global instance
stripe_service = StripeService()