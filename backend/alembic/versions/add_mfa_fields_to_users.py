"""Add MFA fields to users table

Revision ID: add_mfa_fields
Revises: 
Create Date: 2024-01-09
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'add_mfa_fields'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add MFA columns to users table
    op.add_column('users', sa.Column('mfa_enabled', sa.Boolean(), nullable=True, server_default='false'))
    op.add_column('users', sa.Column('phone_number', sa.String(length=20), nullable=True))
    op.add_column('users', sa.Column('phone_verified', sa.Boolean(), nullable=True, server_default='false'))
    op.add_column('users', sa.Column('totp_secret', sa.LargeBinary(), nullable=True))
    op.add_column('users', sa.Column('totp_configured_at', sa.DateTime(), nullable=True))
    op.add_column('users', sa.Column('backup_codes', sa.JSON(), nullable=True))
    op.add_column('users', sa.Column('webauthn_credentials', sa.JSON(), nullable=True))
    op.add_column('users', sa.Column('last_mfa_verified', sa.DateTime(), nullable=True))


def downgrade() -> None:
    # Remove MFA columns from users table
    op.drop_column('users', 'last_mfa_verified')
    op.drop_column('users', 'webauthn_credentials')
    op.drop_column('users', 'backup_codes')
    op.drop_column('users', 'totp_configured_at')
    op.drop_column('users', 'totp_secret')
    op.drop_column('users', 'phone_verified')
    op.drop_column('users', 'phone_number')
    op.drop_column('users', 'mfa_enabled')