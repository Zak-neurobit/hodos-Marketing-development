"""
White Label Service
Handles multi-tenant operations, branding, and client management
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import secrets
import string
from urllib.parse import urlparse
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
import re

from models import (
    Agency, Client, ClientUser, ClientInvitation,
    WhiteLabelTemplate, ClientReport, User, Workspace
)
from core.config import settings
from services.email_service import EmailService


class WhiteLabelService:
    """Service for white-label functionality"""
    
    def __init__(self, email_service: Optional[EmailService] = None):
        self.email_service = email_service or EmailService()
    
    async def create_agency(
        self,
        owner: User,
        name: str,
        slug: str,
        plan_type: str = "starter",
        db: AsyncSession = None
    ) -> Agency:
        """Create a new agency account"""
        
        # Validate slug
        if not self._validate_slug(slug):
            raise ValueError("Invalid slug. Use only lowercase letters, numbers, and hyphens")
        
        # Check if slug is available
        existing = await db.execute(
            select(Agency).where(Agency.slug == slug)
        )
        if existing.scalar_one_or_none():
            raise ValueError("Slug already taken")
        
        # Create agency
        agency = Agency(
            name=name,
            slug=slug,
            owner_id=owner.id,
            plan_type=plan_type,
            features=self._get_plan_features(plan_type)
        )
        
        # Set plan limits
        limits = self._get_plan_limits(plan_type)
        agency.max_clients = limits["max_clients"]
        agency.max_users_per_client = limits["max_users_per_client"]
        
        db.add(agency)
        await db.commit()
        await db.refresh(agency)
        
        logger.info(f"Created agency {agency.name} (ID: {agency.id})")
        return agency
    
    async def update_agency_branding(
        self,
        agency_id: str,
        branding: Dict[str, Any],
        db: AsyncSession
    ) -> Agency:
        """Update agency branding"""
        
        result = await db.execute(
            select(Agency).where(Agency.id == agency_id)
        )
        agency = result.scalar_one_or_none()
        
        if not agency:
            raise ValueError("Agency not found")
        
        # Update branding fields
        if "logo_url" in branding:
            agency.logo_url = branding["logo_url"]
        if "favicon_url" in branding:
            agency.favicon_url = branding["favicon_url"]
        if "primary_color" in branding:
            agency.primary_color = self._validate_hex_color(branding["primary_color"])
        if "secondary_color" in branding:
            agency.secondary_color = self._validate_hex_color(branding["secondary_color"])
        if "custom_css" in branding:
            agency.custom_css = branding["custom_css"]
        
        await db.commit()
        await db.refresh(agency)
        
        return agency
    
    async def setup_custom_domain(
        self,
        agency_id: str,
        domain: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Setup custom domain for agency"""
        
        result = await db.execute(
            select(Agency).where(Agency.id == agency_id)
        )
        agency = result.scalar_one_or_none()
        
        if not agency:
            raise ValueError("Agency not found")
        
        # Validate domain
        if not self._validate_domain(domain):
            raise ValueError("Invalid domain format")
        
        # Check if domain is already in use
        existing = await db.execute(
            select(Agency).where(
                and_(
                    Agency.custom_domain == domain,
                    Agency.id != agency_id
                )
            )
        )
        if existing.scalar_one_or_none():
            raise ValueError("Domain already in use")
        
        agency.custom_domain = domain
        agency.domain_verified = False
        
        await db.commit()
        
        # Generate DNS records for verification
        dns_records = self._generate_dns_verification_records(agency_id, domain)
        
        return {
            "domain": domain,
            "status": "pending_verification",
            "dns_records": dns_records,
            "instructions": "Add these DNS records to verify domain ownership"
        }
    
    async def create_client(
        self,
        agency_id: str,
        client_data: Dict[str, Any],
        db: AsyncSession
    ) -> Client:
        """Create a new client under an agency"""
        
        # Verify agency exists and check limits
        result = await db.execute(
            select(Agency).where(Agency.id == agency_id)
        )
        agency = result.scalar_one_or_none()
        
        if not agency:
            raise ValueError("Agency not found")
        
        # Check client limit
        client_count = await db.execute(
            select(Client).where(Client.agency_id == agency_id)
        )
        if len(client_count.scalars().all()) >= agency.max_clients:
            raise ValueError(f"Client limit reached ({agency.max_clients})")
        
        # Create workspace for client
        workspace = Workspace(
            name=f"{client_data['company_name']} Workspace",
            owner_id=agency.owner_id
        )
        db.add(workspace)
        await db.flush()
        
        # Create client
        client = Client(
            agency_id=agency_id,
            workspace_id=workspace.id,
            company_name=client_data["company_name"],
            contact_email=client_data["contact_email"],
            contact_phone=client_data.get("contact_phone"),
            allowed_platforms=client_data.get("allowed_platforms", ["facebook", "google", "tiktok", "linkedin"])
        )
        
        # Set permissions
        if "permissions" in client_data:
            client.can_view_analytics = client_data["permissions"].get("view_analytics", True)
            client.can_manage_campaigns = client_data["permissions"].get("manage_campaigns", False)
            client.can_manage_budget = client_data["permissions"].get("manage_budget", False)
        
        # Set budget limits
        if "budget_limits" in client_data:
            client.monthly_budget_limit = client_data["budget_limits"].get("monthly")
            client.total_budget_limit = client_data["budget_limits"].get("total")
        
        db.add(client)
        await db.commit()
        await db.refresh(client)
        
        logger.info(f"Created client {client.company_name} for agency {agency.name}")
        return client
    
    async def invite_client_user(
        self,
        client_id: str,
        email: str,
        role: str,
        invited_by: User,
        db: AsyncSession
    ) -> ClientInvitation:
        """Invite a user to access client account"""
        
        # Verify client exists
        result = await db.execute(
            select(Client).where(Client.id == client_id)
        )
        client = result.scalar_one_or_none()
        
        if not client:
            raise ValueError("Client not found")
        
        # Check if already invited or user exists
        existing_user = await db.execute(
            select(ClientUser).join(User).where(
                and_(
                    ClientUser.client_id == client_id,
                    User.email == email
                )
            )
        )
        if existing_user.scalar_one_or_none():
            raise ValueError("User already has access to this client")
        
        existing_invitation = await db.execute(
            select(ClientInvitation).where(
                and_(
                    ClientInvitation.client_id == client_id,
                    ClientInvitation.email == email,
                    ClientInvitation.status == "pending"
                )
            )
        )
        if existing_invitation.scalar_one_or_none():
            raise ValueError("Invitation already sent to this email")
        
        # Create invitation
        token = self._generate_invitation_token()
        expires_at = datetime.now() + timedelta(days=7)
        
        invitation = ClientInvitation(
            agency_id=client.agency_id,
            client_id=client_id,
            email=email,
            role=role,
            invited_by_id=invited_by.id,
            token=token,
            expires_at=expires_at.isoformat()
        )
        
        db.add(invitation)
        await db.commit()
        await db.refresh(invitation)
        
        # Send invitation email
        if self.email_service:
            await self._send_invitation_email(invitation, client, invited_by)
        
        return invitation
    
    async def accept_invitation(
        self,
        token: str,
        user: User,
        db: AsyncSession
    ) -> ClientUser:
        """Accept a client invitation"""
        
        # Find invitation
        result = await db.execute(
            select(ClientInvitation).where(
                and_(
                    ClientInvitation.token == token,
                    ClientInvitation.status == "pending"
                )
            )
        )
        invitation = result.scalar_one_or_none()
        
        if not invitation:
            raise ValueError("Invalid or expired invitation")
        
        # Check if expired
        if datetime.fromisoformat(invitation.expires_at) < datetime.now():
            invitation.status = "expired"
            await db.commit()
            raise ValueError("Invitation has expired")
        
        # Check if user email matches (optional)
        if invitation.email != user.email:
            logger.warning(f"Invitation email mismatch: {invitation.email} vs {user.email}")
        
        # Create client user access
        client_user = ClientUser(
            client_id=invitation.client_id,
            user_id=user.id,
            role=invitation.role,
            permissions=self._get_role_permissions(invitation.role)
        )
        
        # Update invitation
        invitation.status = "accepted"
        invitation.accepted_at = datetime.now().isoformat()
        
        db.add(client_user)
        await db.commit()
        await db.refresh(client_user)
        
        logger.info(f"User {user.email} accepted invitation to client {invitation.client_id}")
        return client_user
    
    async def get_client_portal_data(
        self,
        client_id: str,
        user_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Get data for client portal view"""
        
        # Verify user has access
        result = await db.execute(
            select(ClientUser).where(
                and_(
                    ClientUser.client_id == client_id,
                    ClientUser.user_id == user_id,
                    ClientUser.is_active == True
                )
            )
        )
        client_user = result.scalar_one_or_none()
        
        if not client_user:
            raise ValueError("Access denied")
        
        # Get client and agency data
        result = await db.execute(
            select(Client).where(Client.id == client_id)
        )
        client = result.scalar_one_or_none()
        
        result = await db.execute(
            select(Agency).where(Agency.id == client.agency_id)
        )
        agency = result.scalar_one_or_none()
        
        # Update last login
        client_user.last_login = datetime.now().isoformat()
        client_user.login_count += 1
        await db.commit()
        
        # Build portal data
        portal_data = {
            "client": {
                "id": str(client.id),
                "company_name": client.company_name,
                "logo_url": client.logo_url or agency.logo_url,
                "primary_color": client.primary_color or agency.primary_color,
                "allowed_platforms": client.allowed_platforms
            },
            "agency": {
                "name": agency.name,
                "logo_url": agency.logo_url,
                "support_email": agency.default_settings.get("support_email") if agency.default_settings else None
            },
            "user": {
                "role": client_user.role,
                "permissions": client_user.permissions,
                "can_view_analytics": client.can_view_analytics,
                "can_manage_campaigns": client.can_manage_campaigns,
                "can_manage_budget": client.can_manage_budget
            },
            "workspace_id": str(client.workspace_id),
            "theme": self._get_client_theme(client, agency)
        }
        
        return portal_data
    
    async def create_report_template(
        self,
        agency_id: str,
        template_data: Dict[str, Any],
        db: AsyncSession
    ) -> WhiteLabelTemplate:
        """Create a custom report template"""
        
        template = WhiteLabelTemplate(
            agency_id=agency_id,
            name=template_data["name"],
            type=template_data["type"],
            content=template_data["content"],
            variables=template_data.get("variables", {})
        )
        
        # Set as default if specified
        if template_data.get("is_default"):
            # Unset other defaults of same type
            await db.execute(
                select(WhiteLabelTemplate).where(
                    and_(
                        WhiteLabelTemplate.agency_id == agency_id,
                        WhiteLabelTemplate.type == template_data["type"],
                        WhiteLabelTemplate.is_default == True
                    )
                ).update({"is_default": False})
            )
            template.is_default = True
        
        db.add(template)
        await db.commit()
        await db.refresh(template)
        
        return template
    
    async def schedule_client_report(
        self,
        client_id: str,
        report_config: Dict[str, Any],
        db: AsyncSession
    ) -> ClientReport:
        """Schedule automated reports for client"""
        
        # Calculate next run time
        next_run = self._calculate_next_run(report_config["frequency"])
        
        report = ClientReport(
            client_id=client_id,
            name=report_config["name"],
            type=report_config["type"],
            frequency=report_config["frequency"],
            recipients=report_config["recipients"],
            filters=report_config.get("filters", {}),
            include_sections=report_config.get("include_sections", ["summary", "metrics", "recommendations"]),
            next_run=next_run.isoformat()
        )
        
        db.add(report)
        await db.commit()
        await db.refresh(report)
        
        logger.info(f"Scheduled {report.frequency} report for client {client_id}")
        return report
    
    def get_public_url(self, agency: Agency) -> str:
        """Get public URL for agency"""
        if agency.custom_domain and agency.domain_verified:
            return f"https://{agency.custom_domain}"
        else:
            return f"https://{agency.slug}.{settings.APP_DOMAIN}"
    
    def _validate_slug(self, slug: str) -> bool:
        """Validate agency slug"""
        pattern = r'^[a-z0-9-]+$'
        return bool(re.match(pattern, slug)) and len(slug) >= 3 and len(slug) <= 50
    
    def _validate_domain(self, domain: str) -> bool:
        """Validate domain format"""
        try:
            result = urlparse(f"https://{domain}")
            return all([result.netloc, not result.path or result.path == "/"])
        except:
            return False
    
    def _validate_hex_color(self, color: str) -> str:
        """Validate and return hex color"""
        if not color.startswith("#"):
            color = f"#{color}"
        
        pattern = r'^#[0-9A-Fa-f]{6}$'
        if not re.match(pattern, color):
            raise ValueError("Invalid hex color format")
        
        return color.upper()
    
    def _get_plan_features(self, plan_type: str) -> Dict[str, bool]:
        """Get features for plan type"""
        features = {
            "starter": {
                "custom_branding": True,
                "client_portal": True,
                "white_label_reports": True,
                "custom_domain": False,
                "api_access": False,
                "priority_support": False
            },
            "professional": {
                "custom_branding": True,
                "client_portal": True,
                "white_label_reports": True,
                "custom_domain": True,
                "api_access": True,
                "priority_support": False
            },
            "enterprise": {
                "custom_branding": True,
                "client_portal": True,
                "white_label_reports": True,
                "custom_domain": True,
                "api_access": True,
                "priority_support": True,
                "sso": True,
                "dedicated_support": True
            }
        }
        return features.get(plan_type, features["starter"])
    
    def _get_plan_limits(self, plan_type: str) -> Dict[str, int]:
        """Get limits for plan type"""
        limits = {
            "starter": {
                "max_clients": 10,
                "max_users_per_client": 5
            },
            "professional": {
                "max_clients": 50,
                "max_users_per_client": 20
            },
            "enterprise": {
                "max_clients": -1,  # Unlimited
                "max_users_per_client": -1
            }
        }
        return limits.get(plan_type, limits["starter"])
    
    def _generate_invitation_token(self) -> str:
        """Generate secure invitation token"""
        alphabet = string.ascii_letters + string.digits
        return ''.join(secrets.choice(alphabet) for _ in range(32))
    
    def _generate_dns_verification_records(self, agency_id: str, domain: str) -> List[Dict[str, str]]:
        """Generate DNS records for domain verification"""
        verification_token = secrets.token_urlsafe(32)
        
        return [
            {
                "type": "TXT",
                "name": f"_hodos-verify.{domain}",
                "value": f"hodos-site-verification={verification_token}",
                "ttl": 3600
            },
            {
                "type": "CNAME",
                "name": domain,
                "value": f"{agency_id}.{settings.APP_DOMAIN}",
                "ttl": 3600
            }
        ]
    
    def _get_role_permissions(self, role: str) -> Dict[str, bool]:
        """Get permissions for role"""
        permissions = {
            "viewer": {
                "view_campaigns": True,
                "view_analytics": True,
                "view_reports": True,
                "edit_campaigns": False,
                "manage_budget": False,
                "manage_users": False
            },
            "editor": {
                "view_campaigns": True,
                "view_analytics": True,
                "view_reports": True,
                "edit_campaigns": True,
                "manage_budget": False,
                "manage_users": False
            },
            "admin": {
                "view_campaigns": True,
                "view_analytics": True,
                "view_reports": True,
                "edit_campaigns": True,
                "manage_budget": True,
                "manage_users": True
            }
        }
        return permissions.get(role, permissions["viewer"])
    
    def _get_client_theme(self, client: Client, agency: Agency) -> Dict[str, str]:
        """Get theme configuration for client"""
        return {
            "primary_color": client.primary_color or agency.primary_color,
            "secondary_color": agency.secondary_color,
            "logo_url": client.logo_url or agency.logo_url,
            "favicon_url": agency.favicon_url,
            "custom_css": agency.custom_css
        }
    
    def _calculate_next_run(self, frequency: str) -> datetime:
        """Calculate next run time for scheduled report"""
        now = datetime.now()
        
        if frequency == "daily":
            # Next day at 9 AM
            next_run = now.replace(hour=9, minute=0, second=0, microsecond=0)
            if next_run <= now:
                next_run += timedelta(days=1)
        elif frequency == "weekly":
            # Next Monday at 9 AM
            days_until_monday = (7 - now.weekday()) % 7
            if days_until_monday == 0 and now.hour >= 9:
                days_until_monday = 7
            next_run = now + timedelta(days=days_until_monday)
            next_run = next_run.replace(hour=9, minute=0, second=0, microsecond=0)
        elif frequency == "monthly":
            # First day of next month at 9 AM
            if now.month == 12:
                next_run = now.replace(year=now.year + 1, month=1, day=1, hour=9, minute=0, second=0, microsecond=0)
            else:
                next_run = now.replace(month=now.month + 1, day=1, hour=9, minute=0, second=0, microsecond=0)
        else:
            next_run = now + timedelta(days=1)
        
        return next_run
    
    async def _send_invitation_email(
        self,
        invitation: ClientInvitation,
        client: Client,
        invited_by: User
    ):
        """Send invitation email"""
        # This would integrate with email service
        subject = f"You're invited to access {client.company_name} on HODOS"
        
        # In production, use proper email templates
        body = f"""
        Hi there,
        
        {invited_by.full_name} has invited you to access {client.company_name}'s marketing dashboard on HODOS.
        
        Click here to accept your invitation:
        https://app.hodos.ai/accept-invitation?token={invitation.token}
        
        This invitation will expire in 7 days.
        
        Best regards,
        The HODOS Team
        """
        
        logger.info(f"Would send invitation email to {invitation.email}")