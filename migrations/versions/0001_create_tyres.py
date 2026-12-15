"""create tyres

Revision ID: 0001_create_tyres
Revises:
Create Date: 2026-12-15
"""

from alembic import op
import sqlalchemy as sa

revision = "0001_create_tyres"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tyres",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("sku", sa.String(length=64), nullable=False),
        sa.Column("brand", sa.String(length=100), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("size", sa.String(length=32), nullable=False),
        sa.Column("season", sa.String(length=16), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("minimum_stock", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("sku", name="uq_tyre_sku"),
        sa.CheckConstraint("quantity >= 0", name="ck_tyre_quantity_nonnegative"),
        sa.CheckConstraint(
            "minimum_stock >= 0",
            name="ck_tyre_minimum_stock_nonnegative",
        ),
    )


def downgrade():
    op.drop_table("tyres")
