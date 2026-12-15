"""add text length and enum checks

Revision ID: 0004_text_checks
Revises: 0003_sqlite_integer_checks
Create Date: 2026-12-15
"""

from alembic import op

revision = "0004_text_checks"
down_revision = "0003_sqlite_integer_checks"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("tyres") as batch_op:
        batch_op.create_check_constraint("ck_tyre_sku_length", "length(sku) between 1 and 64")
        batch_op.create_check_constraint("ck_tyre_brand_length", "length(brand) between 1 and 100")
        batch_op.create_check_constraint("ck_tyre_model_length", "length(model) between 1 and 100")
        batch_op.create_check_constraint("ck_tyre_size_length", "length(size) between 1 and 32")
        batch_op.create_check_constraint(
            "ck_tyre_season",
            "season in ('summer', 'winter', 'all_season')",
        )

    with op.batch_alter_table("users") as batch_op:
        batch_op.create_check_constraint("ck_user_login_length", "length(login) between 1 and 128")
        batch_op.create_check_constraint(
            "ck_user_password_hash_length",
            "length(password_hash) between 1 and 255",
        )


def downgrade():
    with op.batch_alter_table("tyres") as batch_op:
        batch_op.drop_constraint("ck_tyre_sku_length", type_="check")
        batch_op.drop_constraint("ck_tyre_brand_length", type_="check")
        batch_op.drop_constraint("ck_tyre_model_length", type_="check")
        batch_op.drop_constraint("ck_tyre_size_length", type_="check")
        batch_op.drop_constraint("ck_tyre_season", type_="check")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint("ck_user_login_length", type_="check")
        batch_op.drop_constraint("ck_user_password_hash_length", type_="check")
