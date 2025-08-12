"""
Email Service with SendGrid and AWS SES Support
Handles transactional emails, marketing campaigns, and email analytics
"""

import os
import json
from typing import Optional, Dict, List, Any, Union
from datetime import datetime, timedelta
import asyncio
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

import sendgrid
from sendgrid.helpers.mail import Mail, Email, To, Content, Attachment, FileContent, FileName, FileType, Disposition
import boto3
from botocore.exceptions import ClientError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from backend.core.logging import logger
from backend.core.config import settings
from backend.models.user import User
from backend.models.workspace import Workspace
from backend.models.campaign import Campaign
from backend.services.s3_service import S3Service


class EmailProvider:
    """Base email provider interface"""
    async def send_email(
        self,
        to_email: Union[str, List[str]],
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        headers: Optional[Dict[str, str]] = None,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        reply_to: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        raise NotImplementedError


class SendGridProvider(EmailProvider):
    """SendGrid email provider implementation"""
    
    def __init__(self, api_key: str):
        self.sg = sendgrid.SendGridAPIClient(api_key=api_key)
        
    async def send_email(
        self,
        to_email: Union[str, List[str]],
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        headers: Optional[Dict[str, str]] = None,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        reply_to: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Send email via SendGrid"""
        try:
            # Create message
            from_email = Email(from_email or settings.DEFAULT_FROM_EMAIL, from_name or settings.DEFAULT_FROM_NAME)
            
            # Handle multiple recipients
            if isinstance(to_email, str):
                to_emails = [To(to_email)]
            else:
                to_emails = [To(email) for email in to_email]
            
            # Create mail object
            mail = Mail(
                from_email=from_email,
                to_emails=to_emails,
                subject=subject,
                html_content=Content("text/html", html_content)
            )
            
            # Add plain text content if provided
            if text_content:
                mail.add_content(Content("text/plain", text_content))
            
            # Add CC recipients
            if cc:
                for cc_email in cc:
                    mail.add_cc(Email(cc_email))
            
            # Add BCC recipients
            if bcc:
                for bcc_email in bcc:
                    mail.add_bcc(Email(bcc_email))
            
            # Add reply-to
            if reply_to:
                mail.reply_to = Email(reply_to)
            
            # Add custom headers
            if headers:
                for key, value in headers.items():
                    mail.add_header(key, value)
            
            # Add tags (categories in SendGrid)
            if tags:
                for tag in tags[:10]:  # SendGrid allows max 10 categories
                    mail.add_category(tag)
            
            # Add metadata (custom args in SendGrid)
            if metadata:
                for key, value in metadata.items():
                    mail.add_custom_arg(key, str(value))
            
            # Add attachments
            if attachments:
                for att in attachments:
                    attachment = Attachment()
                    attachment.file_content = FileContent(att['content'])
                    attachment.file_name = FileName(att['filename'])
                    attachment.file_type = FileType(att.get('content_type', 'application/octet-stream'))
                    attachment.disposition = Disposition(att.get('disposition', 'attachment'))
                    mail.add_attachment(attachment)
            
            # Send email
            response = self.sg.send(mail)
            
            return {
                'success': True,
                'provider': 'sendgrid',
                'message_id': response.headers.get('X-Message-Id'),
                'status_code': response.status_code
            }
            
        except Exception as e:
            logger.error(f"SendGrid error: {str(e)}")
            return {
                'success': False,
                'provider': 'sendgrid',
                'error': str(e)
            }


class SESProvider(EmailProvider):
    """AWS SES email provider implementation"""
    
    def __init__(self, region: str = 'us-east-1'):
        self.ses = boto3.client('ses', region_name=region)
        
    async def send_email(
        self,
        to_email: Union[str, List[str]],
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        headers: Optional[Dict[str, str]] = None,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        reply_to: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Send email via AWS SES"""
        try:
            # Format from address
            if from_name:
                source = f"{from_name} <{from_email or settings.DEFAULT_FROM_EMAIL}>"
            else:
                source = from_email or settings.DEFAULT_FROM_EMAIL
            
            # Ensure to_email is a list
            if isinstance(to_email, str):
                to_emails = [to_email]
            else:
                to_emails = to_email
            
            # Create message
            msg = MIMEMultipart('mixed')
            msg['Subject'] = subject
            msg['From'] = source
            msg['To'] = ', '.join(to_emails)
            
            if cc:
                msg['Cc'] = ', '.join(cc)
            
            if reply_to:
                msg['Reply-To'] = reply_to
            
            # Add custom headers
            if headers:
                for key, value in headers.items():
                    msg[key] = value
            
            # Create message body
            msg_body = MIMEMultipart('alternative')
            
            # Add text part
            if text_content:
                text_part = MIMEText(text_content, 'plain')
                msg_body.attach(text_part)
            
            # Add HTML part
            html_part = MIMEText(html_content, 'html')
            msg_body.attach(html_part)
            
            msg.attach(msg_body)
            
            # Add attachments
            if attachments:
                for att in attachments:
                    attachment = MIMEApplication(att['content'])
                    attachment.add_header(
                        'Content-Disposition',
                        att.get('disposition', 'attachment'),
                        filename=att['filename']
                    )
                    if 'content_type' in att:
                        attachment.add_header('Content-Type', att['content_type'])
                    msg.attach(attachment)
            
            # Prepare destinations
            destinations = {
                'ToAddresses': to_emails
            }
            if cc:
                destinations['CcAddresses'] = cc
            if bcc:
                destinations['BccAddresses'] = bcc
            
            # Add tags
            if tags or metadata:
                configuration_set = 'hodos-marketing-emails'
                msg_tags = []
                
                if tags:
                    for tag in tags[:10]:  # Max 10 tags
                        msg_tags.append({'Name': 'tag', 'Value': tag})
                
                if metadata:
                    for key, value in metadata.items():
                        msg_tags.append({'Name': key, 'Value': str(value)})
                
                response = self.ses.send_raw_email(
                    Source=source,
                    Destinations=to_emails + (cc or []) + (bcc or []),
                    RawMessage={'Data': msg.as_string()},
                    ConfigurationSetName=configuration_set,
                    Tags=msg_tags
                )
            else:
                response = self.ses.send_raw_email(
                    Source=source,
                    Destinations=to_emails + (cc or []) + (bcc or []),
                    RawMessage={'Data': msg.as_string()}
                )
            
            return {
                'success': True,
                'provider': 'ses',
                'message_id': response['MessageId'],
                'status_code': response['ResponseMetadata']['HTTPStatusCode']
            }
            
        except ClientError as e:
            logger.error(f"AWS SES error: {str(e)}")
            return {
                'success': False,
                'provider': 'ses',
                'error': str(e)
            }


class EmailService:
    """Main email service with failover support"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.s3_service = S3Service()
        
        # Initialize providers
        self.providers = []
        
        # Primary: SendGrid
        if settings.SENDGRID_API_KEY:
            self.providers.append(SendGridProvider(settings.SENDGRID_API_KEY))
        
        # Fallback: AWS SES
        if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
            self.providers.append(SESProvider(settings.AWS_REGION))
        
        if not self.providers:
            logger.warning("No email providers configured!")
    
    async def send_email(
        self,
        to_email: Union[str, List[str]],
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        headers: Optional[Dict[str, str]] = None,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        reply_to: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        workspace_id: Optional[str] = None,
        campaign_id: Optional[str] = None,
        email_type: str = 'transactional'
    ) -> Dict[str, Any]:
        """Send email with automatic failover"""
        
        # Track email in database
        email_record = {
            'to': to_email if isinstance(to_email, list) else [to_email],
            'subject': subject,
            'type': email_type,
            'workspace_id': workspace_id,
            'campaign_id': campaign_id,
            'sent_at': datetime.utcnow(),
            'metadata': metadata or {}
        }
        
        # Try each provider
        for provider in self.providers:
            result = await provider.send_email(
                to_email=to_email,
                subject=subject,
                html_content=html_content,
                text_content=text_content,
                from_email=from_email,
                from_name=from_name,
                attachments=attachments,
                headers=headers,
                cc=cc,
                bcc=bcc,
                reply_to=reply_to,
                tags=tags,
                metadata=metadata
            )
            
            if result['success']:
                email_record['provider'] = result['provider']
                email_record['message_id'] = result.get('message_id')
                email_record['status'] = 'sent'
                
                # Store email record
                await self._store_email_record(email_record)
                
                return result
        
        # All providers failed
        email_record['status'] = 'failed'
        email_record['error'] = 'All email providers failed'
        await self._store_email_record(email_record)
        
        return {
            'success': False,
            'error': 'All email providers failed'
        }
    
    async def _store_email_record(self, record: Dict[str, Any]):
        """Store email record in database"""
        # This would store in an email_logs table
        # For now, just log it
        logger.info(f"Email sent: {record}")
    
    async def send_welcome_email(self, user: User):
        """Send welcome email to new user"""
        template = self._get_email_template('welcome')
        
        html_content = template['html'].format(
            user_name=user.full_name or user.email.split('@')[0],
            app_url=settings.FRONTEND_URL,
            support_email=settings.SUPPORT_EMAIL
        )
        
        text_content = template['text'].format(
            user_name=user.full_name or user.email.split('@')[0],
            app_url=settings.FRONTEND_URL,
            support_email=settings.SUPPORT_EMAIL
        )
        
        return await self.send_email(
            to_email=user.email,
            subject="Welcome to HODOS Marketing! 🚀",
            html_content=html_content,
            text_content=text_content,
            tags=['welcome', 'onboarding'],
            metadata={'user_id': str(user.id)},
            email_type='transactional'
        )
    
    async def send_password_reset_email(self, user: User, reset_token: str):
        """Send password reset email"""
        template = self._get_email_template('password_reset')
        
        reset_url = f"{settings.FRONTEND_URL}/auth/reset-password?token={reset_token}"
        
        html_content = template['html'].format(
            user_name=user.full_name or user.email.split('@')[0],
            reset_url=reset_url,
            expire_hours=24
        )
        
        text_content = template['text'].format(
            user_name=user.full_name or user.email.split('@')[0],
            reset_url=reset_url,
            expire_hours=24
        )
        
        return await self.send_email(
            to_email=user.email,
            subject="Reset Your HODOS Marketing Password",
            html_content=html_content,
            text_content=text_content,
            tags=['password_reset', 'security'],
            metadata={'user_id': str(user.id)},
            email_type='transactional'
        )
    
    async def send_campaign_report(
        self,
        workspace: Workspace,
        campaign: Campaign,
        report_data: Dict[str, Any],
        recipients: List[str]
    ):
        """Send campaign performance report"""
        template = self._get_email_template('campaign_report')
        
        # Generate report charts
        charts = await self._generate_report_charts(report_data)
        
        html_content = template['html'].format(
            workspace_name=workspace.name,
            campaign_name=campaign.name,
            report_period=report_data['period'],
            total_impressions=report_data['total_impressions'],
            total_clicks=report_data['total_clicks'],
            total_conversions=report_data['total_conversions'],
            total_spend=report_data['total_spend'],
            roi=report_data['roi'],
            dashboard_url=f"{settings.FRONTEND_URL}/workspaces/{workspace.id}/campaigns/{campaign.id}"
        )
        
        text_content = template['text'].format(
            workspace_name=workspace.name,
            campaign_name=campaign.name,
            report_period=report_data['period'],
            total_impressions=report_data['total_impressions'],
            total_clicks=report_data['total_clicks'],
            total_conversions=report_data['total_conversions'],
            total_spend=report_data['total_spend'],
            roi=report_data['roi'],
            dashboard_url=f"{settings.FRONTEND_URL}/workspaces/{workspace.id}/campaigns/{campaign.id}"
        )
        
        # Attach charts
        attachments = []
        for chart in charts:
            attachments.append({
                'content': chart['data'],
                'filename': chart['filename'],
                'content_type': 'image/png'
            })
        
        return await self.send_email(
            to_email=recipients,
            subject=f"Campaign Report: {campaign.name} - {report_data['period']}",
            html_content=html_content,
            text_content=text_content,
            attachments=attachments,
            tags=['campaign_report', 'analytics'],
            metadata={
                'workspace_id': str(workspace.id),
                'campaign_id': str(campaign.id)
            },
            workspace_id=str(workspace.id),
            campaign_id=str(campaign.id),
            email_type='marketing'
        )
    
    async def send_ai_content_generated(
        self,
        workspace: Workspace,
        content_type: str,
        content_preview: str,
        user_email: str
    ):
        """Send notification when AI content is generated"""
        template = self._get_email_template('ai_content_ready')
        
        html_content = template['html'].format(
            workspace_name=workspace.name,
            content_type=content_type,
            content_preview=content_preview,
            view_url=f"{settings.FRONTEND_URL}/workspaces/{workspace.id}/content"
        )
        
        text_content = template['text'].format(
            workspace_name=workspace.name,
            content_type=content_type,
            content_preview=content_preview,
            view_url=f"{settings.FRONTEND_URL}/workspaces/{workspace.id}/content"
        )
        
        return await self.send_email(
            to_email=user_email,
            subject=f"Your AI {content_type} is ready! 🎨",
            html_content=html_content,
            text_content=text_content,
            tags=['ai_content', 'notification'],
            metadata={'workspace_id': str(workspace.id)},
            workspace_id=str(workspace.id),
            email_type='transactional'
        )
    
    async def send_subscription_confirmation(
        self,
        user: User,
        plan_name: str,
        amount: float,
        next_billing_date: datetime
    ):
        """Send subscription confirmation email"""
        template = self._get_email_template('subscription_confirmation')
        
        html_content = template['html'].format(
            user_name=user.full_name or user.email.split('@')[0],
            plan_name=plan_name,
            amount=amount,
            next_billing_date=next_billing_date.strftime('%B %d, %Y'),
            billing_url=f"{settings.FRONTEND_URL}/billing"
        )
        
        text_content = template['text'].format(
            user_name=user.full_name or user.email.split('@')[0],
            plan_name=plan_name,
            amount=amount,
            next_billing_date=next_billing_date.strftime('%B %d, %Y'),
            billing_url=f"{settings.FRONTEND_URL}/billing"
        )
        
        return await self.send_email(
            to_email=user.email,
            subject=f"Subscription Confirmed: {plan_name} Plan",
            html_content=html_content,
            text_content=text_content,
            tags=['subscription', 'billing'],
            metadata={'user_id': str(user.id)},
            email_type='transactional'
        )
    
    async def send_team_invitation(
        self,
        workspace: Workspace,
        inviter: User,
        invitee_email: str,
        role: str,
        invitation_token: str
    ):
        """Send team invitation email"""
        template = self._get_email_template('team_invitation')
        
        accept_url = f"{settings.FRONTEND_URL}/invitations/accept?token={invitation_token}"
        
        html_content = template['html'].format(
            inviter_name=inviter.full_name or inviter.email,
            workspace_name=workspace.name,
            role=role,
            accept_url=accept_url,
            expire_days=7
        )
        
        text_content = template['text'].format(
            inviter_name=inviter.full_name or inviter.email,
            workspace_name=workspace.name,
            role=role,
            accept_url=accept_url,
            expire_days=7
        )
        
        return await self.send_email(
            to_email=invitee_email,
            subject=f"{inviter.full_name or inviter.email} invited you to join {workspace.name}",
            html_content=html_content,
            text_content=text_content,
            tags=['team_invitation', 'collaboration'],
            metadata={
                'workspace_id': str(workspace.id),
                'inviter_id': str(inviter.id)
            },
            workspace_id=str(workspace.id),
            email_type='transactional'
        )
    
    async def _generate_report_charts(self, report_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate charts for email reports"""
        # This would use a charting library to generate PNG images
        # For now, return empty list
        return []
    
    def _get_email_template(self, template_name: str) -> Dict[str, str]:
        """Get email template by name"""
        # In production, these would be loaded from files or database
        templates = {
            'welcome': {
                'html': """
                <html>
                <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                    <h1>Welcome to HODOS Marketing, {user_name}! 🎉</h1>
                    <p>We're thrilled to have you on board. HODOS Marketing is your AI-powered marketing platform that helps you create, manage, and optimize campaigns across all channels.</p>
                    <p>Here's what you can do next:</p>
                    <ul>
                        <li>Set up your first workspace</li>
                        <li>Connect your advertising accounts</li>
                        <li>Create your first AI-powered campaign</li>
                    </ul>
                    <a href="{app_url}" style="display: inline-block; background: #6366f1; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px;">Get Started</a>
                    <p>Need help? Contact us at {support_email}</p>
                </body>
                </html>
                """,
                'text': """
                Welcome to HODOS Marketing, {user_name}!
                
                We're thrilled to have you on board. HODOS Marketing is your AI-powered marketing platform that helps you create, manage, and optimize campaigns across all channels.
                
                Here's what you can do next:
                - Set up your first workspace
                - Connect your advertising accounts
                - Create your first AI-powered campaign
                
                Get started: {app_url}
                
                Need help? Contact us at {support_email}
                """
            },
            'password_reset': {
                'html': """
                <html>
                <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                    <h1>Reset Your Password</h1>
                    <p>Hi {user_name},</p>
                    <p>You requested to reset your password. Click the button below to create a new password:</p>
                    <a href="{reset_url}" style="display: inline-block; background: #6366f1; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px;">Reset Password</a>
                    <p>This link will expire in {expire_hours} hours.</p>
                    <p>If you didn't request this, please ignore this email.</p>
                </body>
                </html>
                """,
                'text': """
                Reset Your Password
                
                Hi {user_name},
                
                You requested to reset your password. Click the link below to create a new password:
                
                {reset_url}
                
                This link will expire in {expire_hours} hours.
                
                If you didn't request this, please ignore this email.
                """
            },
            'campaign_report': {
                'html': """
                <html>
                <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                    <h1>Campaign Report: {campaign_name}</h1>
                    <p>Workspace: {workspace_name}</p>
                    <p>Period: {report_period}</p>
                    
                    <table style="width: 100%; border-collapse: collapse;">
                        <tr>
                            <td style="padding: 10px; border: 1px solid #ddd;">
                                <strong>Impressions</strong><br>
                                {total_impressions:,}
                            </td>
                            <td style="padding: 10px; border: 1px solid #ddd;">
                                <strong>Clicks</strong><br>
                                {total_clicks:,}
                            </td>
                            <td style="padding: 10px; border: 1px solid #ddd;">
                                <strong>Conversions</strong><br>
                                {total_conversions:,}
                            </td>
                        </tr>
                        <tr>
                            <td style="padding: 10px; border: 1px solid #ddd;">
                                <strong>Spend</strong><br>
                                ${total_spend:,.2f}
                            </td>
                            <td style="padding: 10px; border: 1px solid #ddd;">
                                <strong>ROI</strong><br>
                                {roi}%
                            </td>
                            <td style="padding: 10px; border: 1px solid #ddd;">
                                &nbsp;
                            </td>
                        </tr>
                    </table>
                    
                    <a href="{dashboard_url}" style="display: inline-block; margin-top: 20px; background: #6366f1; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px;">View Full Report</a>
                </body>
                </html>
                """,
                'text': """
                Campaign Report: {campaign_name}
                Workspace: {workspace_name}
                Period: {report_period}
                
                Performance Metrics:
                - Impressions: {total_impressions:,}
                - Clicks: {total_clicks:,}
                - Conversions: {total_conversions:,}
                - Spend: ${total_spend:,.2f}
                - ROI: {roi}%
                
                View full report: {dashboard_url}
                """
            },
            'ai_content_ready': {
                'html': """
                <html>
                <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                    <h1>Your AI Content is Ready! 🎨</h1>
                    <p>Workspace: {workspace_name}</p>
                    <p>Your AI-generated {content_type} is ready for review.</p>
                    
                    <div style="background: #f3f4f6; padding: 20px; border-radius: 8px; margin: 20px 0;">
                        <p style="margin: 0;">{content_preview}</p>
                    </div>
                    
                    <a href="{view_url}" style="display: inline-block; background: #6366f1; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px;">View Content</a>
                </body>
                </html>
                """,
                'text': """
                Your AI Content is Ready!
                Workspace: {workspace_name}
                
                Your AI-generated {content_type} is ready for review.
                
                Preview:
                {content_preview}
                
                View content: {view_url}
                """
            },
            'subscription_confirmation': {
                'html': """
                <html>
                <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                    <h1>Subscription Confirmed ✅</h1>
                    <p>Hi {user_name},</p>
                    <p>Your subscription to the {plan_name} plan has been confirmed.</p>
                    
                    <div style="background: #f3f4f6; padding: 20px; border-radius: 8px; margin: 20px 0;">
                        <p><strong>Plan:</strong> {plan_name}</p>
                        <p><strong>Amount:</strong> ${amount}/month</p>
                        <p><strong>Next billing date:</strong> {next_billing_date}</p>
                    </div>
                    
                    <a href="{billing_url}" style="display: inline-block; background: #6366f1; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px;">Manage Subscription</a>
                </body>
                </html>
                """,
                'text': """
                Subscription Confirmed
                
                Hi {user_name},
                
                Your subscription to the {plan_name} plan has been confirmed.
                
                Plan: {plan_name}
                Amount: ${amount}/month
                Next billing date: {next_billing_date}
                
                Manage subscription: {billing_url}
                """
            },
            'team_invitation': {
                'html': """
                <html>
                <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                    <h1>You're Invited! 🎉</h1>
                    <p>{inviter_name} has invited you to join {workspace_name} as a {role}.</p>
                    <p>Join the team to collaborate on marketing campaigns, share insights, and grow together.</p>
                    
                    <a href="{accept_url}" style="display: inline-block; background: #6366f1; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; margin: 20px 0;">Accept Invitation</a>
                    
                    <p style="color: #666; font-size: 14px;">This invitation expires in {expire_days} days.</p>
                </body>
                </html>
                """,
                'text': """
                You're Invited!
                
                {inviter_name} has invited you to join {workspace_name} as a {role}.
                
                Join the team to collaborate on marketing campaigns, share insights, and grow together.
                
                Accept invitation: {accept_url}
                
                This invitation expires in {expire_days} days.
                """
            }
        }
        
        return templates.get(template_name, templates['welcome'])


# Export
__all__ = ['EmailService', 'EmailProvider', 'SendGridProvider', 'SESProvider']