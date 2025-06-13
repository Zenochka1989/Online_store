"""add column product_id in table tracking_events

Revision ID: a73e09270865
Revises: 557b724d7e09
Create Date: 2025-06-12 12:20:31.864450

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a73e09270865'
down_revision: Union[str, None] = '557b724d7e09'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema using batch mode for SQLite."""
    with op.batch_alter_table('tracking_events', schema=None) as batch_op:
        batch_op.add_column(sa.Column('product_id', sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            'fk_tracking_events_product_id',  # имя внешнего ключа обязательно
            'products',
            ['product_id'],
            ['id']
        )

def downgrade() -> None:
    """Downgrade schema using batch mode for SQLite."""
    with op.batch_alter_table('tracking_events', schema=None) as batch_op:
        batch_op.drop_constraint('fk_tracking_events_product_id', type_='foreignkey')
        batch_op.drop_column('product_id')