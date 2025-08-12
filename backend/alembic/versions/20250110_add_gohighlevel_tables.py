"""add gohighlevel integration tables

Revision ID: 20250110_ghl_integration
Revises: previous_revision
Create Date: 2025-01-10

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '20250110_ghl_integration'
down_revision = None  # Update this with your latest revision
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create GHL campaigns table
    op.create_table('ghl_campaigns',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('ghl_workflow_id', sa.String(length=100), nullable=True),
        sa.Column('ghl_location_id', sa.String(length=100), nullable=True),
        sa.Column('tags', sa.JSON(), nullable=True),
        sa.Column('segment_filters', sa.JSON(), nullable=True),
        sa.Column('settings', sa.JSON(), nullable=True),
        sa.Column('status', sa.Enum('draft', 'scheduled', 'sending', 'completed', 'paused', 'failed', 'cancelled', name='campaignstatus'), nullable=False),
        sa.Column('schedule_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('timezone', sa.String(length=50), nullable=True, default='UTC'),
        sa.Column('total_recipients', sa.Integer(), nullable=True, default=0),
        sa.Column('total_sent', sa.Integer(), nullable=True, default=0),
        sa.Column('total_delivered', sa.Integer(), nullable=True, default=0),
        sa.Column('total_failed', sa.Integer(), nullable=True, default=0),
        sa.Column('total_replied', sa.Integer(), nullable=True, default=0),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_ghl_campaigns_workspace', 'ghl_campaigns', ['workspace_id'])
    op.create_index('idx_ghl_campaigns_status', 'ghl_campaigns', ['status'])
    op.create_index('idx_ghl_campaigns_workflow', 'ghl_campaigns', ['ghl_workflow_id'])

    # Create GHL contacts table
    op.create_table('ghl_contacts',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('ghl_id', sa.String(length=100), nullable=False),
        sa.Column('ghl_location_id', sa.String(length=100), nullable=True),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('phone', sa.String(length=50), nullable=True),
        sa.Column('first_name', sa.String(length=100), nullable=True),
        sa.Column('last_name', sa.String(length=100), nullable=True),
        sa.Column('company', sa.String(length=255), nullable=True),
        sa.Column('tags', sa.JSON(), nullable=True),
        sa.Column('custom_fields', sa.JSON(), nullable=True),
        sa.Column('ghl_data', sa.JSON(), nullable=True),
        sa.Column('total_messages_sent', sa.Integer(), nullable=True, default=0),
        sa.Column('total_messages_received', sa.Integer(), nullable=True, default=0),
        sa.Column('last_contacted', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_replied', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True, default=True),
        sa.Column('do_not_contact', sa.Boolean(), nullable=True, default=False),
        sa.Column('last_synced', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('ghl_id', name='uq_ghl_contact_ghl_id')
    )
    op.create_index('idx_ghl_contacts_workspace', 'ghl_contacts', ['workspace_id'])
    op.create_index('idx_ghl_contacts_ghl_id', 'ghl_contacts', ['ghl_id'])
    op.create_index('idx_ghl_contacts_phone', 'ghl_contacts', ['phone'])
    op.create_index('idx_ghl_contacts_email', 'ghl_contacts', ['email'])
    op.create_index('idx_ghl_contacts_tags', 'ghl_contacts', ['tags'], postgresql_using='gin')

    # Create GHL messages table
    op.create_table('ghl_messages',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('campaign_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('ghl_contact_id', sa.String(length=100), nullable=True),
        sa.Column('ghl_message_id', sa.String(length=100), nullable=True),
        sa.Column('ghl_conversation_id', sa.String(length=100), nullable=True),
        sa.Column('phone_number', sa.String(length=50), nullable=True),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('media_urls', sa.JSON(), nullable=True),
        sa.Column('direction', sa.String(length=20), nullable=True, default='outbound'),
        sa.Column('status', sa.Enum('pending', 'sent', 'delivered', 'failed', 'received', 'replied', 'unknown', name='messagestatus'), nullable=False),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('received_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=True, default=0),
        sa.Column('click_count', sa.Integer(), nullable=True, default=0),
        sa.Column('clicked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('segments', sa.Integer(), nullable=True, default=1),
        sa.Column('cost', sa.Float(), nullable=True, default=0.0),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['campaign_id'], ['ghl_campaigns.id'], ),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('ghl_message_id', name='uq_ghl_message_id')
    )
    op.create_index('idx_ghl_messages_campaign', 'ghl_messages', ['campaign_id'])
    op.create_index('idx_ghl_messages_contact', 'ghl_messages', ['ghl_contact_id'])
    op.create_index('idx_ghl_messages_status', 'ghl_messages', ['status'])
    op.create_index('idx_ghl_messages_direction', 'ghl_messages', ['direction'])
    op.create_index('idx_ghl_messages_ghl_id', 'ghl_messages', ['ghl_message_id'])

    # Create GHL workflows table
    op.create_table('ghl_workflows',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('ghl_id', sa.String(length=100), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('trigger_type', sa.String(length=50), nullable=True),
        sa.Column('ghl_data', sa.JSON(), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=True, default='active'),
        sa.Column('total_enrollments', sa.Integer(), nullable=True, default=0),
        sa.Column('total_completions', sa.Integer(), nullable=True, default=0),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_triggered', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('ghl_id', name='uq_ghl_workflow_id')
    )
    op.create_index('idx_ghl_workflows_workspace', 'ghl_workflows', ['workspace_id'])
    op.create_index('idx_ghl_workflows_ghl_id', 'ghl_workflows', ['ghl_id'])
    op.create_index('idx_ghl_workflows_status', 'ghl_workflows', ['status'])

    # Create GHL conversations table
    op.create_table('ghl_conversations',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('ghl_id', sa.String(length=100), nullable=False),
        sa.Column('ghl_contact_id', sa.String(length=100), nullable=True),
        sa.Column('type', sa.String(length=50), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=True, default='open'),
        sa.Column('last_message', sa.Text(), nullable=True),
        sa.Column('last_message_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_message_direction', sa.String(length=20), nullable=True),
        sa.Column('unread_count', sa.Integer(), nullable=True, default=0),
        sa.Column('message_count', sa.Integer(), nullable=True, default=0),
        sa.Column('assigned_to', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('ghl_id', name='uq_ghl_conversation_id')
    )
    op.create_index('idx_ghl_conversations_workspace', 'ghl_conversations', ['workspace_id'])
    op.create_index('idx_ghl_conversations_ghl_id', 'ghl_conversations', ['ghl_id'])
    op.create_index('idx_ghl_conversations_contact', 'ghl_conversations', ['ghl_contact_id'])
    op.create_index('idx_ghl_conversations_status', 'ghl_conversations', ['status'])

    # Create GHL webhooks table
    op.create_table('ghl_webhooks',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('type', sa.String(length=50), nullable=False),
        sa.Column('data', sa.JSON(), nullable=False),
        sa.Column('processed', sa.Boolean(), nullable=True, default=False),
        sa.Column('processed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_ghl_webhooks_type', 'ghl_webhooks', ['type'])
    op.create_index('idx_ghl_webhooks_created', 'ghl_webhooks', ['created_at'])
    op.create_index('idx_ghl_webhooks_processed', 'ghl_webhooks', ['processed'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('idx_ghl_webhooks_processed', table_name='ghl_webhooks')
    op.drop_index('idx_ghl_webhooks_created', table_name='ghl_webhooks')
    op.drop_index('idx_ghl_webhooks_type', table_name='ghl_webhooks')
    
    op.drop_index('idx_ghl_conversations_status', table_name='ghl_conversations')
    op.drop_index('idx_ghl_conversations_contact', table_name='ghl_conversations')
    op.drop_index('idx_ghl_conversations_ghl_id', table_name='ghl_conversations')
    op.drop_index('idx_ghl_conversations_workspace', table_name='ghl_conversations')
    
    op.drop_index('idx_ghl_workflows_status', table_name='ghl_workflows')
    op.drop_index('idx_ghl_workflows_ghl_id', table_name='ghl_workflows')
    op.drop_index('idx_ghl_workflows_workspace', table_name='ghl_workflows')
    
    op.drop_index('idx_ghl_messages_ghl_id', table_name='ghl_messages')
    op.drop_index('idx_ghl_messages_direction', table_name='ghl_messages')
    op.drop_index('idx_ghl_messages_status', table_name='ghl_messages')
    op.drop_index('idx_ghl_messages_contact', table_name='ghl_messages')
    op.drop_index('idx_ghl_messages_campaign', table_name='ghl_messages')
    
    op.drop_index('idx_ghl_contacts_tags', table_name='ghl_contacts')
    op.drop_index('idx_ghl_contacts_email', table_name='ghl_contacts')
    op.drop_index('idx_ghl_contacts_phone', table_name='ghl_contacts')
    op.drop_index('idx_ghl_contacts_ghl_id', table_name='ghl_contacts')
    op.drop_index('idx_ghl_contacts_workspace', table_name='ghl_contacts')
    
    op.drop_index('idx_ghl_campaigns_workflow', table_name='ghl_campaigns')
    op.drop_index('idx_ghl_campaigns_status', table_name='ghl_campaigns')
    op.drop_index('idx_ghl_campaigns_workspace', table_name='ghl_campaigns')
    
    # Drop tables
    op.drop_table('ghl_webhooks')
    op.drop_table('ghl_conversations')
    op.drop_table('ghl_workflows')
    op.drop_table('ghl_messages')
    op.drop_table('ghl_contacts')
    op.drop_table('ghl_campaigns')
    
    # Drop enums
    op.execute('DROP TYPE IF EXISTS messagestatus')
    op.execute('DROP TYPE IF EXISTS campaignstatus')