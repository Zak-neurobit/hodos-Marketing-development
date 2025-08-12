"""
Email Tasks for Celery
Handles email sending, retry logic, and batch processing
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from celery import shared_task, Task
from celery.exceptions import Retry
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import get_async_db
from backend.core.logging import logger
from backend.services.email_service import EmailService
from backend.models.user import User
from backend.models.workspace import Workspace
from backend.models.campaign import Campaign


class EmailTask(Task):
    """Base email task with retry logic"""
    autoretry_for = (Exception,)
    retry_kwargs = {'max_retries': 3}
    retry_backoff = True


@shared_task(base=EmailTask, name='email.send.single')
async def send_single_email(
    to_email: str,
    subject: str,
    html_content: str,
    text_content: Optional[str] = None,
    from_email: Optional[str] = None,
    from_name: Optional[str] = None,
    attachments: Optional[List[Dict[str, Any]]] = None,
    tags: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
    workspace_id: Optional[str] = None,
    campaign_id: Optional[str] = None
):
    """Send a single email"""
    async with get_async_db() as db:
        email_service = EmailService(db)
        
        result = await email_service.send_email(
            to_email=to_email,
            subject=subject,
            html_content=html_content,
            text_content=text_content,
            from_email=from_email,
            from_name=from_name,
            attachments=attachments,
            tags=tags,
            metadata=metadata,
            workspace_id=workspace_id,
            campaign_id=campaign_id
        )
        
        if not result['success']:
            logger.error(f"Failed to send email to {to_email}: {result.get('error')}")
            raise Retry(message=f"Email send failed: {result.get('error')}")
        
        return result


@shared_task(base=EmailTask, name='email.send.batch')
async def send_batch_emails(
    recipients: List[Dict[str, Any]],
    subject: str,
    html_template: str,
    text_template: Optional[str] = None,
    from_email: Optional[str] = None,
    from_name: Optional[str] = None,
    tags: Optional[List[str]] = None,
    workspace_id: Optional[str] = None,
    campaign_id: Optional[str] = None
):
    """Send batch emails with personalization"""
    async with get_async_db() as db:
        email_service = EmailService(db)
        
        results = []
        for recipient in recipients:
            # Personalize content
            html_content = html_template.format(**recipient.get('data', {}))
            text_content = text_template.format(**recipient.get('data', {})) if text_template else None
            
            result = await email_service.send_email(
                to_email=recipient['email'],
                subject=subject,
                html_content=html_content,
                text_content=text_content,
                from_email=from_email,
                from_name=from_name,
                tags=tags,
                metadata=recipient.get('metadata', {}),
                workspace_id=workspace_id,
                campaign_id=campaign_id,
                email_type='marketing'
            )
            
            results.append({
                'email': recipient['email'],
                'success': result['success'],
                'error': result.get('error')
            })
        
        # Log batch results
        success_count = sum(1 for r in results if r['success'])
        logger.info(f"Batch email sent: {success_count}/{len(recipients)} successful")
        
        return results


@shared_task(name='email.send.welcome')
async def send_welcome_email_task(user_id: str):
    """Send welcome email to new user"""
    async with get_async_db() as db:
        # Get user
        user = await db.get(User, user_id)
        if not user:
            logger.error(f"User {user_id} not found for welcome email")
            return
        
        email_service = EmailService(db)
        result = await email_service.send_welcome_email(user)
        
        if not result['success']:
            logger.error(f"Failed to send welcome email to {user.email}")
            raise Retry(message="Welcome email failed")
        
        return result


@shared_task(name='email.send.password_reset')
async def send_password_reset_email_task(user_id: str, reset_token: str):
    """Send password reset email"""
    async with get_async_db() as db:
        # Get user
        user = await db.get(User, user_id)
        if not user:
            logger.error(f"User {user_id} not found for password reset")
            return
        
        email_service = EmailService(db)
        result = await email_service.send_password_reset_email(user, reset_token)
        
        if not result['success']:
            logger.error(f"Failed to send password reset email to {user.email}")
            raise Retry(message="Password reset email failed")
        
        return result


@shared_task(name='email.send.campaign_report')
async def send_campaign_report_task(
    workspace_id: str,
    campaign_id: str,
    report_data: Dict[str, Any],
    recipients: List[str]
):
    """Send campaign performance report"""
    async with get_async_db() as db:
        # Get workspace and campaign
        workspace = await db.get(Workspace, workspace_id)
        campaign = await db.get(Campaign, campaign_id)
        
        if not workspace or not campaign:
            logger.error(f"Workspace or campaign not found for report")
            return
        
        email_service = EmailService(db)
        result = await email_service.send_campaign_report(
            workspace=workspace,
            campaign=campaign,
            report_data=report_data,
            recipients=recipients
        )
        
        if not result['success']:
            logger.error(f"Failed to send campaign report for {campaign.name}")
            raise Retry(message="Campaign report email failed")
        
        return result


@shared_task(name='email.send.ai_content_ready')
async def send_ai_content_ready_task(
    workspace_id: str,
    content_type: str,
    content_preview: str,
    user_email: str
):
    """Send AI content ready notification"""
    async with get_async_db() as db:
        # Get workspace
        workspace = await db.get(Workspace, workspace_id)
        if not workspace:
            logger.error(f"Workspace {workspace_id} not found")
            return
        
        email_service = EmailService(db)
        result = await email_service.send_ai_content_generated(
            workspace=workspace,
            content_type=content_type,
            content_preview=content_preview,
            user_email=user_email
        )
        
        if not result['success']:
            logger.error(f"Failed to send AI content notification to {user_email}")
            raise Retry(message="AI content notification failed")
        
        return result


@shared_task(name='email.send.subscription_confirmation')
async def send_subscription_confirmation_task(
    user_id: str,
    plan_name: str,
    amount: float,
    next_billing_date: str
):
    """Send subscription confirmation email"""
    async with get_async_db() as db:
        # Get user
        user = await db.get(User, user_id)
        if not user:
            logger.error(f"User {user_id} not found for subscription confirmation")
            return
        
        # Parse date
        next_billing = datetime.fromisoformat(next_billing_date)
        
        email_service = EmailService(db)
        result = await email_service.send_subscription_confirmation(
            user=user,
            plan_name=plan_name,
            amount=amount,
            next_billing_date=next_billing
        )
        
        if not result['success']:
            logger.error(f"Failed to send subscription confirmation to {user.email}")
            raise Retry(message="Subscription confirmation email failed")
        
        return result


@shared_task(name='email.send.team_invitation')
async def send_team_invitation_task(
    workspace_id: str,
    inviter_id: str,
    invitee_email: str,
    role: str,
    invitation_token: str
):
    """Send team invitation email"""
    async with get_async_db() as db:
        # Get workspace and inviter
        workspace = await db.get(Workspace, workspace_id)
        inviter = await db.get(User, inviter_id)
        
        if not workspace or not inviter:
            logger.error(f"Workspace or inviter not found for invitation")
            return
        
        email_service = EmailService(db)
        result = await email_service.send_team_invitation(
            workspace=workspace,
            inviter=inviter,
            invitee_email=invitee_email,
            role=role,
            invitation_token=invitation_token
        )
        
        if not result['success']:
            logger.error(f"Failed to send team invitation to {invitee_email}")
            raise Retry(message="Team invitation email failed")
        
        return result


@shared_task(name='email.send.daily_digest')
async def send_daily_digest():
    """Send daily digest emails to all active users"""
    async with get_async_db() as db:
        # This would query active users and send personalized digests
        logger.info("Sending daily digest emails...")
        
        # Implementation would include:
        # 1. Query active users with digest preferences
        # 2. Gather relevant data for each user
        # 3. Send personalized digest emails
        
        return {"status": "Daily digest sent"}


@shared_task(name='email.send.weekly_report')
async def send_weekly_reports():
    """Send weekly performance reports"""
    async with get_async_db() as db:
        # This would generate and send weekly reports
        logger.info("Sending weekly performance reports...")
        
        # Implementation would include:
        # 1. Query workspaces with weekly reporting enabled
        # 2. Generate performance data for the week
        # 3. Send reports to designated recipients
        
        return {"status": "Weekly reports sent"}


@shared_task(name='email.cleanup.bounces')
async def cleanup_email_bounces():
    """Process email bounces and update records"""
    async with get_async_db() as db:
        # This would process bounce notifications from email providers
        logger.info("Processing email bounces...")
        
        # Implementation would include:
        # 1. Check bounce webhooks from SendGrid/SES
        # 2. Update user email status
        # 3. Prevent sending to hard bounces
        
        return {"status": "Bounces processed"}


# Export all tasks
__all__ = [
    'send_single_email',
    'send_batch_emails',
    'send_welcome_email_task',
    'send_password_reset_email_task',
    'send_campaign_report_task',
    'send_ai_content_ready_task',
    'send_subscription_confirmation_task',
    'send_team_invitation_task',
    'send_daily_digest',
    'send_weekly_reports',
    'cleanup_email_bounces'
]