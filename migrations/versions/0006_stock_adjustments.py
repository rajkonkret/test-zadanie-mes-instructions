"""record stock adjustment resources

Revision ID: 0006_stock_adjustments
Revises: 0005_rate_limit_windows
Create Date: 2026-12-15
"""

from alembic import op
import sqlalchemy as sa

revision = "0006_stock_adjustments"
down_revision = "0005_rate_limit_windows"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "stock_adjustments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tyre_id", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=False),
        sa.Column("delta", sa.Integer(), nullable=False),
        sa.Column("quantity_before", sa.Integer(), nullable=False),
        sa.Column("quantity_after", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("delta != 0", name="ck_stock_adjustment_delta_nonzero"),
        sa.CheckConstraint(
            "delta >= -9223372036854775807 AND delta <= 9223372036854775807",
            name="ck_stock_adjustment_delta_bounds",
        ),
        sa.CheckConstraint(
            "quantity_before >= 0 AND quantity_before <= 9223372036854775807",
            name="ck_stock_adjustment_before_bounds",
        ),
        sa.CheckConstraint(
            "quantity_after >= 0 AND quantity_after <= 9223372036854775807",
            name="ck_stock_adjustment_after_bounds",
        ),
        sa.CheckConstraint(
            "quantity_after - quantity_before = delta",
            name="ck_stock_adjustment_quantity_transition",
        ),
        sa.ForeignKeyConstraint(["tyre_id"], ["tyres.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="RESTRICT"),
    )
    op.create_index(
        "ix_stock_adjustments_tyre_created",
        "stock_adjustments",
        ["tyre_id", "created_at", "id"],
    )


def downgrade():
    op.drop_index("ix_stock_adjustments_tyre_created", table_name="stock_adjustments")
    op.drop_table("stock_adjustments")
