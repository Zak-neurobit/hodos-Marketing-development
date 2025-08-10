"""
Billing Service
Handles subscriptions, payments, and usage tracking
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import stripe
import secrets
import string
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_

from models import (
    Workspace, User,
    SubscriptionPlan, Subscription, PaymentMethod,
    Invoice, InvoiceLineItem, UsageRecord,
    BillingEvent, Coupon
)
from core.config import settings
from services.email_service import EmailService


# Initialize Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY


class BillingService:
    """Service for billing and subscription management"""
    
    def __init__(self, email_service: Optional[EmailService] = None):
        self.email_service = email_service or EmailService()
    
    async def create_subscription(
        self,
        workspace_id: str,
        plan_slug: str,
        payment_method_id: str,
        billing_period: str = "monthly",
        coupon_code: Optional[str] = None,
        db: AsyncSession = None
    ) -> Subscription:
        """Create a new subscription"""
        
        # Get plan
        result = await db.execute(
            select(SubscriptionPlan).where(
                and_(
                    SubscriptionPlan.slug == plan_slug,
                    SubscriptionPlan.is_active == True
                )
            )
        )
        plan = result.scalar_one_or_none()
        
        if not plan:
            raise ValueError("Invalid subscription plan")
        
        # Get workspace
        result = await db.execute(
            select(Workspace).where(Workspace.id == workspace_id)
        )
        workspace = result.scalar_one_or_none()
        
        if not workspace:
            raise ValueError("Workspace not found")
        
        # Check for existing active subscription
        existing = await db.execute(
            select(Subscription).where(
                and_(
                    Subscription.workspace_id == workspace_id,
                    Subscription.status.in_(["active", "trialing"])
                )
            )
        )
        if existing.scalar_one_or_none():
            raise ValueError("Workspace already has an active subscription")
        
        # Create or get Stripe customer
        stripe_customer = await self._get_or_create_stripe_customer(workspace, db)
        
        # Attach payment method to customer
        stripe.PaymentMethod.attach(
            payment_method_id,
            customer=stripe_customer.id
        )
        
        # Set as default payment method
        stripe.Customer.modify(
            stripe_customer.id,
            invoice_settings={"default_payment_method": payment_method_id}
        )
        
        # Get price ID based on billing period
        price_id = plan.stripe_monthly_price_id if billing_period == "monthly" else plan.stripe_yearly_price_id
        
        # Apply coupon if provided
        discount = None
        if coupon_code:
            coupon = await self._validate_and_apply_coupon(coupon_code, plan, db)
            if coupon:
                # Create Stripe coupon if not exists
                stripe_coupon = await self._get_or_create_stripe_coupon(coupon)
                discount = {"coupon": stripe_coupon.id}
        
        # Create Stripe subscription
        stripe_subscription = stripe.Subscription.create(
            customer=stripe_customer.id,
            items=[{"price": price_id}],
            trial_period_days=14 if plan.slug == "starter" else 7,
            metadata={
                "workspace_id": str(workspace_id),
                "plan_slug": plan.slug
            },
            discounts=[discount] if discount else None
        )
        
        # Create local subscription record
        subscription = Subscription(
            workspace_id=workspace_id,
            plan_id=plan.id,
            billing_period=billing_period,
            status=stripe_subscription.status,
            stripe_subscription_id=stripe_subscription.id,
            stripe_customer_id=stripe_customer.id,
            trial_start=datetime.fromtimestamp(stripe_subscription.trial_start) if stripe_subscription.trial_start else None,
            trial_end=datetime.fromtimestamp(stripe_subscription.trial_end) if stripe_subscription.trial_end else None,
            current_period_start=datetime.fromtimestamp(stripe_subscription.current_period_start),
            current_period_end=datetime.fromtimestamp(stripe_subscription.current_period_end)
        )
        
        db.add(subscription)
        
        # Save payment method
        payment_method = await self._save_payment_method(
            workspace_id,
            payment_method_id,
            is_default=True,
            db=db
        )
        
        await db.commit()
        await db.refresh(subscription)
        
        # Send welcome email
        if self.email_service:
            await self._send_subscription_email(workspace, subscription, "welcome")
        
        logger.info(f"Created subscription for workspace {workspace_id}")
        return subscription
    
    async def update_subscription(
        self,
        subscription_id: str,
        new_plan_slug: Optional[str] = None,
        billing_period: Optional[str] = None,
        db: AsyncSession = None
    ) -> Subscription:
        """Update subscription plan or billing period"""
        
        # Get subscription
        result = await db.execute(
            select(Subscription).where(Subscription.id == subscription_id)
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            raise ValueError("Subscription not found")
        
        if subscription.status not in ["active", "trialing"]:
            raise ValueError("Can only update active subscriptions")
        
        # Get Stripe subscription
        stripe_subscription = stripe.Subscription.retrieve(subscription.stripe_subscription_id)
        
        updates = {}
        
        # Update plan if requested
        if new_plan_slug:
            result = await db.execute(
                select(SubscriptionPlan).where(
                    and_(
                        SubscriptionPlan.slug == new_plan_slug,
                        SubscriptionPlan.is_active == True
                    )
                )
            )
            new_plan = result.scalar_one_or_none()
            
            if not new_plan:
                raise ValueError("Invalid subscription plan")
            
            # Determine billing period
            period = billing_period or subscription.billing_period
            price_id = new_plan.stripe_monthly_price_id if period == "monthly" else new_plan.stripe_yearly_price_id
            
            # Update Stripe subscription
            updates["items"] = [{
                "id": stripe_subscription["items"]["data"][0].id,
                "price": price_id
            }]
            
            subscription.plan_id = new_plan.id
            subscription.billing_period = period
        
        # Update billing period only
        elif billing_period and billing_period != subscription.billing_period:
            current_plan = subscription.plan
            price_id = current_plan.stripe_monthly_price_id if billing_period == "monthly" else current_plan.stripe_yearly_price_id
            
            updates["items"] = [{
                "id": stripe_subscription["items"]["data"][0].id,
                "price": price_id
            }]
            
            subscription.billing_period = billing_period
        
        if updates:
            # Apply updates to Stripe
            stripe.Subscription.modify(
                subscription.stripe_subscription_id,
                **updates
            )
        
        await db.commit()
        await db.refresh(subscription)
        
        logger.info(f"Updated subscription {subscription_id}")
        return subscription
    
    async def cancel_subscription(
        self,
        subscription_id: str,
        reason: Optional[str] = None,
        feedback: Optional[str] = None,
        db: AsyncSession = None
    ) -> Subscription:
        """Cancel subscription at end of billing period"""
        
        # Get subscription
        result = await db.execute(
            select(Subscription).where(Subscription.id == subscription_id)
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            raise ValueError("Subscription not found")
        
        # Cancel in Stripe (at period end)
        stripe.Subscription.modify(
            subscription.stripe_subscription_id,
            cancel_at_period_end=True,
            metadata={
                "cancel_reason": reason or "user_requested",
                "cancel_feedback": feedback or ""
            }
        )
        
        subscription.canceled_at = datetime.utcnow()
        
        await db.commit()
        await db.refresh(subscription)
        
        # Send cancellation email
        if self.email_service:
            workspace = subscription.workspace
            await self._send_subscription_email(workspace, subscription, "canceled")
        
        logger.info(f"Canceled subscription {subscription_id}")
        return subscription
    
    async def record_usage(
        self,
        workspace_id: str,
        usage_type: str,
        quantity: int = 1,
        feature: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        db: AsyncSession = None
    ) -> UsageRecord:
        """Record usage of AI or platform features"""
        
        # Get active subscription
        result = await db.execute(
            select(Subscription).where(
                and_(
                    Subscription.workspace_id == workspace_id,
                    Subscription.status == "active"
                )
            )
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            raise ValueError("No active subscription found")
        
        # Calculate credits based on usage type
        credits_map = {
            "ai_content": 1,
            "ai_image": 10,
            "ai_optimization": 5,
            "api_call": 0.1
        }
        credits_used = int(credits_map.get(usage_type, 1) * quantity)
        
        # Create usage record
        usage_record = UsageRecord(
            subscription_id=subscription.id,
            workspace_id=workspace_id,
            usage_type=usage_type,
            feature=feature,
            quantity=quantity,
            credits_used=credits_used,
            metadata=metadata or {}
        )
        
        db.add(usage_record)
        
        # Update subscription usage data
        if not subscription.usage_data:
            subscription.usage_data = {}
        
        month_key = datetime.utcnow().strftime("%Y-%m")
        if month_key not in subscription.usage_data:
            subscription.usage_data[month_key] = {}
        
        usage_key = f"{usage_type}_total"
        subscription.usage_data[month_key][usage_key] = \
            subscription.usage_data[month_key].get(usage_key, 0) + quantity
        
        await db.commit()
        await db.refresh(usage_record)
        
        # Check usage limits
        await self._check_usage_limits(subscription, db)
        
        return usage_record
    
    async def get_usage_summary(
        self,
        workspace_id: str,
        month: Optional[str] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Get usage summary for workspace"""
        
        # Get active subscription
        result = await db.execute(
            select(Subscription).where(
                and_(
                    Subscription.workspace_id == workspace_id,
                    Subscription.status.in_(["active", "trialing"])
                )
            )
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            return {"error": "No active subscription"}
        
        # Default to current month
        if not month:
            month = datetime.utcnow().strftime("%Y-%m")
        
        # Get usage records for month
        month_start = datetime.strptime(f"{month}-01", "%Y-%m-%d")
        if month_start.month == 12:
            month_end = month_start.replace(year=month_start.year + 1, month=1) - timedelta(days=1)
        else:
            month_end = month_start.replace(month=month_start.month + 1) - timedelta(days=1)
        
        result = await db.execute(
            select(UsageRecord).where(
                and_(
                    UsageRecord.subscription_id == subscription.id,
                    UsageRecord.recorded_at >= month_start,
                    UsageRecord.recorded_at <= month_end
                )
            )
        )
        usage_records = result.scalars().all()
        
        # Aggregate usage
        usage_by_type = {}
        total_credits = 0
        
        for record in usage_records:
            if record.usage_type not in usage_by_type:
                usage_by_type[record.usage_type] = {
                    "quantity": 0,
                    "credits": 0
                }
            usage_by_type[record.usage_type]["quantity"] += record.quantity
            usage_by_type[record.usage_type]["credits"] += record.credits_used
            total_credits += record.credits_used
        
        # Get plan limits
        plan = subscription.plan
        
        return {
            "month": month,
            "plan": {
                "name": plan.name,
                "ai_content_credits": plan.ai_content_credits,
                "ai_image_credits": plan.ai_image_credits,
                "ai_optimization_runs": plan.ai_optimization_runs
            },
            "usage": usage_by_type,
            "total_credits_used": total_credits,
            "usage_percentage": {
                "ai_content": (usage_by_type.get("ai_content", {}).get("quantity", 0) / plan.ai_content_credits * 100) if plan.ai_content_credits > 0 else 0,
                "ai_image": (usage_by_type.get("ai_image", {}).get("quantity", 0) / plan.ai_image_credits * 100) if plan.ai_image_credits > 0 else 0,
                "ai_optimization": (usage_by_type.get("ai_optimization", {}).get("quantity", 0) / plan.ai_optimization_runs * 100) if plan.ai_optimization_runs > 0 else 0
            }
        }
    
    async def create_invoice(
        self,
        subscription_id: str,
        line_items: List[Dict[str, Any]],
        due_date: Optional[datetime] = None,
        db: AsyncSession = None
    ) -> Invoice:
        """Create manual invoice"""
        
        # Get subscription
        result = await db.execute(
            select(Subscription).where(Subscription.id == subscription_id)
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            raise ValueError("Subscription not found")
        
        # Calculate totals
        subtotal = sum(item["amount"] for item in line_items)
        tax = int(subtotal * 0.1)  # 10% tax (customize based on location)
        total = subtotal + tax
        
        # Generate invoice number
        invoice_number = self._generate_invoice_number()
        
        # Create invoice
        invoice = Invoice(
            subscription_id=subscription_id,
            workspace_id=subscription.workspace_id,
            invoice_number=invoice_number,
            status="open",
            subtotal=subtotal,
            tax=tax,
            total=total,
            amount_due=total,
            period_start=datetime.utcnow(),
            period_end=datetime.utcnow() + timedelta(days=30),
            due_date=due_date or datetime.utcnow() + timedelta(days=30)
        )
        
        db.add(invoice)
        await db.flush()
        
        # Add line items
        for item in line_items:
            line_item = InvoiceLineItem(
                invoice_id=invoice.id,
                description=item["description"],
                quantity=item.get("quantity", 1),
                unit_amount=item["unit_amount"],
                amount=item["amount"],
                type=item.get("type", "usage")
            )
            db.add(line_item)
        
        await db.commit()
        await db.refresh(invoice)
        
        return invoice
    
    async def process_webhook(
        self,
        event_type: str,
        event_data: Dict[str, Any],
        source: str = "stripe",
        external_id: Optional[str] = None,
        db: AsyncSession = None
    ) -> BillingEvent:
        """Process billing webhook events"""
        
        # Create event record
        event = BillingEvent(
            event_type=event_type,
            source=source,
            data=event_data,
            external_id=external_id
        )
        
        db.add(event)
        await db.flush()
        
        try:
            # Process based on event type
            if event_type == "invoice.payment_succeeded":
                await self._handle_payment_succeeded(event_data, db)
            elif event_type == "invoice.payment_failed":
                await self._handle_payment_failed(event_data, db)
            elif event_type == "customer.subscription.updated":
                await self._handle_subscription_updated(event_data, db)
            elif event_type == "customer.subscription.deleted":
                await self._handle_subscription_deleted(event_data, db)
            
            event.status = "processed"
            event.processed_at = datetime.utcnow()
            
        except Exception as e:
            logger.error(f"Error processing webhook: {e}")
            event.status = "failed"
            event.error_message = str(e)
        
        await db.commit()
        await db.refresh(event)
        
        return event
    
    async def get_available_plans(
        self,
        include_inactive: bool = False,
        db: AsyncSession = None
    ) -> List[SubscriptionPlan]:
        """Get available subscription plans"""
        
        query = select(SubscriptionPlan)
        
        if not include_inactive:
            query = query.where(SubscriptionPlan.is_active == True)
        
        query = query.order_by(SubscriptionPlan.price_monthly)
        
        result = await db.execute(query)
        return result.scalars().all()
    
    async def apply_coupon(
        self,
        workspace_id: str,
        coupon_code: str,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Apply coupon to workspace"""
        
        # Get coupon
        result = await db.execute(
            select(Coupon).where(
                and_(
                    Coupon.code == coupon_code.upper(),
                    Coupon.is_active == True
                )
            )
        )
        coupon = result.scalar_one_or_none()
        
        if not coupon:
            raise ValueError("Invalid coupon code")
        
        # Validate coupon
        now = datetime.utcnow()
        
        if coupon.valid_until and now > coupon.valid_until:
            raise ValueError("Coupon has expired")
        
        if coupon.max_uses and coupon.used_count >= coupon.max_uses:
            raise ValueError("Coupon usage limit reached")
        
        # Get workspace subscription
        result = await db.execute(
            select(Subscription).where(
                and_(
                    Subscription.workspace_id == workspace_id,
                    Subscription.status.in_(["active", "trialing"])
                )
            )
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            raise ValueError("No active subscription found")
        
        # Check if coupon applies to plan
        if coupon.applicable_plans and subscription.plan.slug not in coupon.applicable_plans:
            raise ValueError("Coupon not valid for your plan")
        
        # Calculate discount
        if coupon.discount_type == "percentage":
            discount_amount = subscription.plan.price_monthly * (coupon.discount_value / 100)
        else:
            discount_amount = coupon.discount_value
        
        # Update coupon usage
        coupon.used_count += 1
        
        await db.commit()
        
        return {
            "coupon_code": coupon.code,
            "discount_type": coupon.discount_type,
            "discount_value": float(coupon.discount_value),
            "discount_amount": float(discount_amount),
            "description": coupon.description
        }
    
    # Private helper methods
    
    async def _get_or_create_stripe_customer(
        self,
        workspace: Workspace,
        db: AsyncSession
    ) -> Any:
        """Get or create Stripe customer"""
        
        # Check if customer exists
        if hasattr(workspace, 'stripe_customer_id') and workspace.stripe_customer_id:
            return stripe.Customer.retrieve(workspace.stripe_customer_id)
        
        # Get workspace owner
        result = await db.execute(
            select(User).where(User.id == workspace.owner_id)
        )
        owner = result.scalar_one_or_none()
        
        # Create Stripe customer
        customer = stripe.Customer.create(
            email=owner.email,
            name=owner.full_name,
            metadata={
                "workspace_id": str(workspace.id),
                "workspace_name": workspace.name
            }
        )
        
        # Save customer ID (would need to add this field to Workspace model)
        # workspace.stripe_customer_id = customer.id
        # await db.commit()
        
        return customer
    
    async def _save_payment_method(
        self,
        workspace_id: str,
        stripe_payment_method_id: str,
        is_default: bool = False,
        db: AsyncSession = None
    ) -> PaymentMethod:
        """Save payment method details"""
        
        # Get payment method from Stripe
        stripe_pm = stripe.PaymentMethod.retrieve(stripe_payment_method_id)
        
        # Create local record
        payment_method = PaymentMethod(
            workspace_id=workspace_id,
            type=stripe_pm.type,
            is_default=is_default,
            stripe_payment_method_id=stripe_payment_method_id
        )
        
        # Save card details if applicable
        if stripe_pm.type == "card":
            card = stripe_pm.card
            payment_method.last4 = card.last4
            payment_method.brand = card.brand
            payment_method.exp_month = card.exp_month
            payment_method.exp_year = card.exp_year
        
        # Set billing details
        if stripe_pm.billing_details:
            payment_method.billing_name = stripe_pm.billing_details.name
            payment_method.billing_email = stripe_pm.billing_details.email
            if stripe_pm.billing_details.address:
                payment_method.billing_address = stripe_pm.billing_details.address
        
        db.add(payment_method)
        
        # If default, unset other defaults
        if is_default:
            await db.execute(
                select(PaymentMethod).where(
                    and_(
                        PaymentMethod.workspace_id == workspace_id,
                        PaymentMethod.id != payment_method.id
                    )
                ).update({"is_default": False})
            )
        
        return payment_method
    
    async def _validate_and_apply_coupon(
        self,
        coupon_code: str,
        plan: SubscriptionPlan,
        db: AsyncSession
    ) -> Optional[Coupon]:
        """Validate and apply coupon"""
        
        result = await db.execute(
            select(Coupon).where(
                and_(
                    Coupon.code == coupon_code.upper(),
                    Coupon.is_active == True
                )
            )
        )
        coupon = result.scalar_one_or_none()
        
        if not coupon:
            return None
        
        # Validate
        now = datetime.utcnow()
        if coupon.valid_until and now > coupon.valid_until:
            return None
        
        if coupon.max_uses and coupon.used_count >= coupon.max_uses:
            return None
        
        if coupon.applicable_plans and plan.slug not in coupon.applicable_plans:
            return None
        
        # Increment usage
        coupon.used_count += 1
        
        return coupon
    
    async def _get_or_create_stripe_coupon(self, coupon: Coupon) -> Any:
        """Get or create Stripe coupon"""
        
        try:
            # Try to retrieve existing
            return stripe.Coupon.retrieve(coupon.code)
        except:
            # Create new
            if coupon.discount_type == "percentage":
                return stripe.Coupon.create(
                    id=coupon.code,
                    percent_off=int(coupon.discount_value),
                    duration="once",
                    name=coupon.description
                )
            else:
                return stripe.Coupon.create(
                    id=coupon.code,
                    amount_off=int(coupon.discount_value * 100),
                    currency="usd",
                    duration="once",
                    name=coupon.description
                )
    
    async def _check_usage_limits(
        self,
        subscription: Subscription,
        db: AsyncSession
    ) -> None:
        """Check if usage limits are exceeded"""
        
        # Get current month usage
        month_key = datetime.utcnow().strftime("%Y-%m")
        month_usage = subscription.usage_data.get(month_key, {})
        
        plan = subscription.plan
        
        # Check AI content limit
        if month_usage.get("ai_content_total", 0) >= plan.ai_content_credits:
            logger.warning(f"AI content limit reached for workspace {subscription.workspace_id}")
            # Could send notification or block further usage
        
        # Check AI image limit
        if month_usage.get("ai_image_total", 0) >= plan.ai_image_credits:
            logger.warning(f"AI image limit reached for workspace {subscription.workspace_id}")
        
        # Check optimization runs
        if month_usage.get("ai_optimization_total", 0) >= plan.ai_optimization_runs:
            logger.warning(f"AI optimization limit reached for workspace {subscription.workspace_id}")
    
    def _generate_invoice_number(self) -> str:
        """Generate unique invoice number"""
        
        timestamp = datetime.utcnow().strftime("%Y%m%d")
        random_suffix = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
        return f"INV-{timestamp}-{random_suffix}"
    
    async def _send_subscription_email(
        self,
        workspace: Workspace,
        subscription: Subscription,
        email_type: str
    ):
        """Send subscription-related emails"""
        
        # This would integrate with email service
        logger.info(f"Would send {email_type} email for subscription {subscription.id}")
    
    # Webhook handlers
    
    async def _handle_payment_succeeded(
        self,
        event_data: Dict[str, Any],
        db: AsyncSession
    ):
        """Handle successful payment"""
        
        invoice_data = event_data.get("data", {}).get("object", {})
        stripe_invoice_id = invoice_data.get("id")
        
        # Update local invoice if exists
        result = await db.execute(
            select(Invoice).where(Invoice.stripe_invoice_id == stripe_invoice_id)
        )
        invoice = result.scalar_one_or_none()
        
        if invoice:
            invoice.status = "paid"
            invoice.paid_at = datetime.utcnow()
            invoice.amount_paid = invoice_data.get("amount_paid", 0)
            await db.commit()
    
    async def _handle_payment_failed(
        self,
        event_data: Dict[str, Any],
        db: AsyncSession
    ):
        """Handle failed payment"""
        
        # Send notification email
        # Update subscription status if needed
        logger.warning("Payment failed webhook received")
    
    async def _handle_subscription_updated(
        self,
        event_data: Dict[str, Any],
        db: AsyncSession
    ):
        """Handle subscription update"""
        
        sub_data = event_data.get("data", {}).get("object", {})
        stripe_sub_id = sub_data.get("id")
        
        result = await db.execute(
            select(Subscription).where(
                Subscription.stripe_subscription_id == stripe_sub_id
            )
        )
        subscription = result.scalar_one_or_none()
        
        if subscription:
            subscription.status = sub_data.get("status")
            subscription.current_period_end = datetime.fromtimestamp(
                sub_data.get("current_period_end")
            )
            await db.commit()
    
    async def _handle_subscription_deleted(
        self,
        event_data: Dict[str, Any],
        db: AsyncSession
    ):
        """Handle subscription cancellation"""
        
        sub_data = event_data.get("data", {}).get("object", {})
        stripe_sub_id = sub_data.get("id")
        
        result = await db.execute(
            select(Subscription).where(
                Subscription.stripe_subscription_id == stripe_sub_id
            )
        )
        subscription = result.scalar_one_or_none()
        
        if subscription:
            subscription.status = "canceled"
            await db.commit()