"""add rate limit windows

Revision ID: 0005_rate_limit_windows
Revises: 0004_text_checks
Create Date: 2026-12-15
"""

from alembic import op
import sqlalchemy as sa

revision = "0005_rate_limit_windows"
down_revision = "0004_text_checks"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "rate_limit_windows",
        sa.Column("key", sa.String(length=512), primary_key=True),
        sa.Column("window_start", sa.Integer(), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.CheckConstraint("count >= 0", name="ck_rate_limit_count_nonnegative"),
    )


def downgrade():
    op.drop_table("rate_limit_windows")
