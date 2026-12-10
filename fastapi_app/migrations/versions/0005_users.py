from alembic import op
from sqlalchemy import Boolean, CheckConstraint, Column, Integer, String


revision = "0005_users"
down_revision = "0004_project_deleted_at"


def upgrade():
    op.create_table(
        "users",
        Column("id", Integer, primary_key=True),
        Column("username", String(254), nullable=False, unique=True),
        Column("password_hash", String(161), nullable=False),
        Column("role", String(16), nullable=False),
        Column("can_pdf", Boolean, nullable=False),
        Column("active", Boolean, nullable=False),
        Column("auth_version", Integer, nullable=False),
        Column("csrf_secret", String(64), nullable=False),
        CheckConstraint("role IN ('admin', 'technician', 'commercial')", name="ck_user_role"),
    )


def downgrade():
    op.drop_table("users")
