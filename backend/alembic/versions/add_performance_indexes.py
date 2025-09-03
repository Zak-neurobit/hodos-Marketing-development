"""Add performance indexes for database optimization.

Revision ID: add_performance_indexes
Revises: 8bfafaf4b549
Create Date: 2025-09-02 16:00:00.000000

This migration adds comprehensive performance indexes for common query patterns:
- Campaign status and workspace filtering
- Visitor/lead scoring and conversion tracking
- Touchpoint analysis and attribution
- User sessions and authentication
- Audit logging and monitoring
- Platform integration status tracking

All indexes are created with IF NOT EXISTS to prevent conflicts.
"""

from typing import Union
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "add_performance_indexes"
down_revision: str | None = "8bfafaf4b549"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create performance indexes for database optimization."""
    # Campaign performance indexes
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_campaigns_status_created 
        ON campaigns (status, created_at)
        WHERE status IS NOT NULL
    """)

    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_campaigns_workspace_status
        ON campaigns (workspace_id, status) 
        WHERE workspace_id IS NOT NULL AND status IS NOT NULL
    """)

    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_campaigns_platform_status
        ON campaigns (platform, status)
        WHERE platform IS NOT NULL AND status IS NOT NULL
    """)

    # Only create visitor/conversion indexes if tables exist
    # Check for conversion tracking tables first
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    tables = inspector.get_table_names()

    if "visitors" in tables:
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_visitors_score_workspace
            ON visitors (lead_score DESC, workspace_id) 
            WHERE lead_score > 0
        """)

        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_visitors_engagement_score
            ON visitors (engagement_score DESC) 
            WHERE engagement_score > 0
        """)

    if "conversions" in tables:
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_conversions_revenue_date
            ON conversions (converted_at, revenue DESC) 
            WHERE revenue > 0
        """)

        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_conversions_workspace_date
            ON conversions (workspace_id, converted_at DESC)
        """)

    if "touchpoints" in tables:
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_touchpoints_visitor_occurred
            ON touchpoints (visitor_id, occurred_at DESC)
        """)

        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_touchpoints_channel_occurred
            ON touchpoints (channel, occurred_at DESC) 
            WHERE channel IS NOT NULL
        """)

    # User session indexes (these tables should exist)
    if "sessions" in tables:
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_user_active
            ON sessions (user_id, is_active, expires_at) 
            WHERE is_active = true
        """)

        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_expires_at
            ON sessions (expires_at) 
            WHERE expires_at > datetime('now')
        """)

    # Audit and monitoring indexes
    if "audit_logs" in tables:
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_logs_workspace_created
            ON audit_logs (workspace_id, created_at DESC) 
            WHERE workspace_id IS NOT NULL
        """)

        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_logs_user_action
            ON audit_logs (user_id, action, created_at DESC) 
            WHERE user_id IS NOT NULL
        """)

    # Platform integration and webhook indexes
    if "webhook_events" in tables:
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_webhook_events_status_created
            ON webhook_events (status, created_at DESC) 
            WHERE status IS NOT NULL
        """)

    if "platform_integrations" in tables:
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_platform_integrations_workspace
            ON platform_integrations (workspace_id, platform, status) 
            WHERE workspace_id IS NOT NULL
        """)

    # Additional utility indexes
    if "workspaces" in tables:
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_workspaces_owner_created
            ON workspaces (owner_id, created_at DESC)
        """)

    if "users" in tables:
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_email_verified
            ON users (email)
            WHERE is_verified = true
        """)

        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_created_at
            ON users (created_at DESC)
        """)

    # Ad account and campaign relationship indexes
    if "ad_accounts" in tables:
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_ad_accounts_integration_platform
            ON ad_accounts (integration_id, platform, is_active)
        """)

    # Team and workspace member indexes for quick lookups
    if "team_members" in tables:
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_team_members_workspace_active
            ON team_members (workspace_id, is_active, role)
        """)

    if "workspace_members" in tables:
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_workspace_members_user_workspace
            ON workspace_members (user_id, workspace_id)
        """)


def downgrade() -> None:
    """Remove performance indexes."""
    # Note: We use DROP INDEX IF EXISTS for PostgreSQL compatibility
    # For SQLite, IF EXISTS is also supported in newer versions

    # Campaign indexes
    op.execute("DROP INDEX IF EXISTS idx_campaigns_status_created")
    op.execute("DROP INDEX IF EXISTS idx_campaigns_workspace_status")
    op.execute("DROP INDEX IF EXISTS idx_campaigns_platform_status")

    # Visitor/conversion indexes
    op.execute("DROP INDEX IF EXISTS idx_visitors_score_workspace")
    op.execute("DROP INDEX IF EXISTS idx_visitors_engagement_score")
    op.execute("DROP INDEX IF EXISTS idx_conversions_revenue_date")
    op.execute("DROP INDEX IF EXISTS idx_conversions_workspace_date")
    op.execute("DROP INDEX IF EXISTS idx_touchpoints_visitor_occurred")
    op.execute("DROP INDEX IF EXISTS idx_touchpoints_channel_occurred")

    # Session indexes
    op.execute("DROP INDEX IF EXISTS idx_sessions_user_active")
    op.execute("DROP INDEX IF EXISTS idx_sessions_expires_at")

    # Audit indexes
    op.execute("DROP INDEX IF EXISTS idx_audit_logs_workspace_created")
    op.execute("DROP INDEX IF EXISTS idx_audit_logs_user_action")

    # Platform integration indexes
    op.execute("DROP INDEX IF EXISTS idx_webhook_events_status_created")
    op.execute("DROP INDEX IF EXISTS idx_platform_integrations_workspace")

    # Utility indexes
    op.execute("DROP INDEX IF EXISTS idx_workspaces_owner_created")
    op.execute("DROP INDEX IF EXISTS idx_users_email_verified")
    op.execute("DROP INDEX IF EXISTS idx_users_created_at")
    op.execute("DROP INDEX IF EXISTS idx_ad_accounts_integration_platform")
    op.execute("DROP INDEX IF EXISTS idx_team_members_workspace_active")
    op.execute("DROP INDEX IF EXISTS idx_workspace_members_user_workspace")
