"""add_customer_password_hash

Revision ID: 0002_add_customer_password_hash
Revises: eddcb0742070
Create Date: 2026-12-21 10:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "eddcb0742072"
down_revision: Union[str, Sequence[str], None] = "eddcb0742070"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "customers",
        sa.Column("password_hash", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("customers", "password_hash")
