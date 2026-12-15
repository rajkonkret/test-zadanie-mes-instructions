"""add SQLite integer upper-bound checks

Revision ID: 0003_sqlite_integer_checks
Revises: 0002_create_users
Create Date: 2026-12-15
"""

from alembic import op
import sqlalchemy as sa

revision = "0003_sqlite_integer_checks"
down_revision = "0002_create_users"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("tyres") as batch_op:
        batch_op.create_check_constraint(
            "ck_tyre_quantity_max",
            "quantity <= 9223372036854775807",
        )
        batch_op.create_check_constraint(
            "ck_tyre_minimum_stock_max",
            "minimum_stock <= 9223372036854775807",
        )


def downgrade():
    with op.batch_alter_table("tyres") as batch_op:
        batch_op.drop_constraint("ck_tyre_quantity_max", type_="check")
        batch_op.drop_constraint("ck_tyre_minimum_stock_max", type_="check")
