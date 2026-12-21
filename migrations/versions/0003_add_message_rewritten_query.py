"""add_message_rewritten_query

Revision ID: 0003_add_message_rewritten_query
Revises: 0002_add_customer_password_hash
Create Date: 2026-12-21 11:55:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "eddcb0742074"
down_revision: Union[str, Sequence[str], None] = "eddcb0742072"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "messages",
        sa.Column("rewritten_query", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("messages", "rewritten_query")
