"""Add hero_image_prompt to articles

Revision ID: 002_add_hero_image_prompt
Revises: 001_initial_schema
Create Date: 2026-10-02 16:30:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '002_add_hero_image_prompt'
down_revision: Union[str, None] = '001_initial_schema'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add hero_image_prompt column to articles table
    with op.batch_alter_table('articles', schema=None) as batch_op:
        batch_op.add_column(sa.Column('hero_image_prompt', sa.Text(), nullable=True))


def downgrade() -> None:
    # Drop hero_image_prompt column from articles table
    with op.batch_alter_table('articles', schema=None) as batch_op:
        batch_op.drop_column('hero_image_prompt')
