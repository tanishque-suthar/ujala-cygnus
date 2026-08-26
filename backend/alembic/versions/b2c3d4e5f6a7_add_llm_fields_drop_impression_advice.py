"""add llm fields, drop impression/advice

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-08-25 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('report_results', schema=None) as batch_op:
        batch_op.add_column(sa.Column('redacted_text', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('llm_model', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('diagnosis', sa.JSON(), nullable=True))
        batch_op.drop_column('advice')
        batch_op.drop_column('impression')


def downgrade() -> None:
    with op.batch_alter_table('report_results', schema=None) as batch_op:
        batch_op.add_column(sa.Column('impression', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('advice', sa.JSON(), nullable=True))
        batch_op.drop_column('diagnosis')
        batch_op.drop_column('llm_model')
        batch_op.drop_column('redacted_text')
