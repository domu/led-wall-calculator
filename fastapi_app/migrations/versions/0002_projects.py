from alembic import op
from sqlalchemy import JSON, Column, DateTime, Integer, String, Text


revision = "0002_projects"
down_revision = "0001_panels"


def upgrade():
    op.create_table(
        "projects",
        Column("id", Integer, primary_key=True),
        Column("name", String(160), nullable=False),
        Column("customer", String(160), nullable=False),
        Column("notes", Text, nullable=False),
        Column("configuration", JSON, nullable=False),
        Column("revision", Integer, nullable=False),
        Column("updated_at", DateTime, nullable=False),
    )


def downgrade():
    op.drop_table("projects")
