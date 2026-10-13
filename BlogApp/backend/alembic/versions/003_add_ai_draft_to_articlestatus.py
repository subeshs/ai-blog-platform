"""Add AI_DRAFT to articlestatus enum

Revision ID: 003_add_ai_draft_status
Revises: 002_add_hero_image_prompt
Create Date: 2026-10-13 19:30:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '003_add_ai_draft_status'
down_revision: Union[str, None] = '002_add_hero_image_prompt'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Only PostgreSQL enforces and requires altering the native enum type
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        with op.get_context().autocommit_block():
            op.execute("ALTER TYPE articlestatus ADD VALUE IF NOT EXISTS 'AI_DRAFT'")


def downgrade() -> None:
    # PostgreSQL does not support easily dropping an enum value without recreating the type
    pass
