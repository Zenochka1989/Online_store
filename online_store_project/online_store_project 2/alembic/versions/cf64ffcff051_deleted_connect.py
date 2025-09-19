"""Deleted connect

Revision ID: cf64ffcff051
Revises: d4e7cf2ae881
Create Date: 2025-08-18 13:08:12.498698

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'cf64ffcff051'
down_revision = 'd4e7cf2ae881'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Upgrade schema with batch mode for SQLite."""
    with op.batch_alter_table("order_items", recreate="always") as batch_op:
        batch_op.drop_constraint("order_items_product_id_fkey", type_="foreignkey")
        batch_op.create_foreign_key(
            "order_items_product_id_fkey",
            "products",
            ["product_id"],
            ["id"],
            ondelete="CASCADE"
        )


def downgrade() -> None:
    """Downgrade schema with batch mode for SQLite."""
    with op.batch_alter_table("order_items", recreate="always") as batch_op:
        batch_op.drop_constraint(None, type_="foreignkey")
        batch_op.create_foreign_key(
            None,
            "products",
            ["product_id"],
            ["id"]
        )
