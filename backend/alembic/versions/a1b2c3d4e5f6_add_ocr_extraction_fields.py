"""add ocr extraction fields to report_results

Revision ID: a1b2c3d4e5f6
Revises: 161f67538f51
Create Date: 2026-08-22 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '161f67538f51'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('report_results', schema=None) as batch_op:
        batch_op.add_column(sa.Column('patient_id_text', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('age_text', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('gender', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('observations', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('impression', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('advice', sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('report_results', schema=None) as batch_op:
        batch_op.drop_column('advice')
        batch_op.drop_column('impression')
        batch_op.drop_column('observations')
        batch_op.drop_column('gender')
        batch_op.drop_column('age_text')
        batch_op.drop_column('patient_id_text')
