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

class OrderStatus(enum.Enum):
    new = "new"
    paid = "paid"
    shipped = "shipped"
    cancelled = "cancelled"


def upgrade() -> None:
    with op.batch_alter_table("orders") as batch_op:
        batch_op.alter_column(
            "status",
            existing_type=sa.String(),  # or sa.VARCHAR()
            type_=sa.Enum("new", "paid", "shipped", "cancelled", name="orderstatus"),
            existing_nullable=True,
        )

def downgrade() -> None:
    with op.batch_alter_table("orders") as batch_op:
        batch_op.alter_column(
            "status",
            existing_type=sa.Enum("new", "paid", "shipped", "cancelled", name="orderstatus"),
            type_=sa.String(),
            existing_nullable=True,
        )