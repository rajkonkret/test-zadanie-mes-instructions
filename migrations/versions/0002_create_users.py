"""create users

Revision ID: 0002_create_users
Revises: 0001_create_tyres
Create Date: 2026-12-15
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_create_users"
down_revision = "0001_create_tyres"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("login", sa.String(length=128), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("login", name="uq_user_login"),
        sa.CheckConstraint(
            "role in ('viewer', 'operator', 'admin')",
            name="ck_user_role",
        ),
    )


def downgrade():
    op.drop_table("users")
