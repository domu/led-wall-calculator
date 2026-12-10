from alembic import op
from sqlalchemy import Column, DateTime


revision = "0004_project_deleted_at"
down_revision = "0003_project_wiring"


def upgrade():
    op.add_column("projects", Column("deleted_at", DateTime, nullable=True))


def downgrade():
    op.drop_column("projects", "deleted_at")
