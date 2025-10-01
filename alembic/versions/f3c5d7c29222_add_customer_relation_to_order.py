"""add customer relation to order

Revision ID: f3c5d7c29222
Revises: 0d46d21f6788
Create Date: 2025-09-25 10:24:04.935281

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f3c5d7c29222'
down_revision: Union[str, None] = '0d46d21f6788'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
