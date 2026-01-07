"""Initial schema - Tenants, Schedules, Posts, UsageLogs

Revision ID: 0001
Revises:
Create Date: 2025-01-01 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create tenants table
    op.create_table(
        'tenants',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('slug', sa.String(100), nullable=False),
        sa.Column('email', sa.String(255), nullable=True),
        sa.Column('ai_provider', sa.String(50), nullable=False, server_default='claude'),
        sa.Column('ai_api_key_encrypted', sa.Text(), nullable=True),
        sa.Column('ai_model', sa.String(100), nullable=True),
        sa.Column('monthly_token_limit', sa.Integer(), nullable=False, server_default='1000000'),
        sa.Column('monthly_post_limit', sa.Integer(), nullable=False, server_default='100'),
        sa.Column('tokens_used_this_month', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('posts_generated_this_month', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('usage_reset_at', sa.DateTime(), nullable=True),
        sa.Column('default_language', sa.String(10), nullable=False, server_default='en'),
        sa.Column('default_tone', sa.String(50), nullable=False, server_default='professional'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('webhook_url', sa.Text(), nullable=True),
        sa.Column('webhook_secret', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_tenants_slug', 'tenants', ['slug'], unique=True)

    # Create schedules table
    op.create_table(
        'schedules',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('interval', sa.String(50), nullable=False, server_default='weekly'),
        sa.Column('publish_hour', sa.Integer(), nullable=False, server_default='10'),
        sa.Column('timezone', sa.String(50), nullable=False, server_default='UTC'),
        sa.Column('custom_cron', sa.String(100), nullable=True),
        sa.Column('target_keywords', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('exclude_keywords', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('topics', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('post_length', sa.String(50), nullable=False, server_default='long'),
        sa.Column('language', sa.String(10), nullable=False, server_default='en'),
        sa.Column('tone', sa.String(50), nullable=False, server_default='professional'),
        sa.Column('auto_publish', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('min_seo_score', sa.Integer(), nullable=False, server_default='30'),
        sa.Column('additional_context', sa.Text(), nullable=True),
        sa.Column('output_config', postgresql.JSONB(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('last_run_at', sa.DateTime(), nullable=True),
        sa.Column('next_run_at', sa.DateTime(), nullable=True),
        sa.Column('total_posts_generated', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('successful_posts', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('failed_posts', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_schedules_tenant_id', 'schedules', ['tenant_id'])

    # Create posts table
    op.create_table(
        'posts',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('schedule_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('slug', sa.String(500), nullable=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('excerpt', sa.Text(), nullable=True),
        sa.Column('meta_title', sa.String(70), nullable=True),
        sa.Column('meta_description', sa.String(160), nullable=True),
        sa.Column('keywords', postgresql.JSONB(), nullable=True),
        sa.Column('canonical_url', sa.Text(), nullable=True),
        sa.Column('seo_score', sa.Integer(), nullable=True),
        sa.Column('readability_score', sa.Float(), nullable=True),
        sa.Column('keyword_density', postgresql.JSONB(), nullable=True),
        sa.Column('word_count', sa.Integer(), nullable=True),
        sa.Column('status', sa.String(50), nullable=False, server_default='draft'),
        sa.Column('scheduled_at', sa.DateTime(), nullable=True),
        sa.Column('published_at', sa.DateTime(), nullable=True),
        sa.Column('published_url', sa.Text(), nullable=True),
        sa.Column('source_urls', postgresql.JSONB(), nullable=True),
        sa.Column('tokens_used', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('ai_model', sa.String(100), nullable=True),
        sa.Column('generation_cost', sa.Float(), nullable=True),
        sa.Column('generation_prompt', sa.Text(), nullable=True),
        sa.Column('topic_source', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['schedule_id'], ['schedules.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_posts_tenant_id', 'posts', ['tenant_id'])
    op.create_index('ix_posts_schedule_id', 'posts', ['schedule_id'])
    op.create_index('ix_posts_status', 'posts', ['status'])
    op.create_index('ix_posts_slug', 'posts', ['slug'])

    # Create usage_logs table
    op.create_table(
        'usage_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('action_type', sa.String(100), nullable=False),
        sa.Column('input_tokens', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('output_tokens', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_tokens', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('estimated_cost', sa.Float(), nullable=True),
        sa.Column('ai_provider', sa.String(50), nullable=False, server_default='claude'),
        sa.Column('ai_model', sa.String(100), nullable=True),
        sa.Column('schedule_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('post_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('metadata', postgresql.JSONB(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_usage_logs_tenant_id', 'usage_logs', ['tenant_id'])
    op.create_index('ix_usage_logs_created_at', 'usage_logs', ['created_at'])


def downgrade() -> None:
    op.drop_table('usage_logs')
    op.drop_table('posts')
    op.drop_table('schedules')
    op.drop_table('tenants')
