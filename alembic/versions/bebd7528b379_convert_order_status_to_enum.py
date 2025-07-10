"""Convert order.status to enum

Revision ID: bebd7528b379
Revises: a73d1017756a
Create Date: 2025-06-30 09:24:07.875205

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import enum


# revision identifiers, used by Alembic.
revision: str = 'bebd7528b379'
down_revision: Union[str, None] = 'a73d1017756a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("orders") as batch_op:
        batch_op.add_column(sa.Column("status", sa.String(), nullable=True))

def downgrade() -> None:
    with op.batch_alter_table("orders") as batch_op:
        batch_op.drop_column("status")