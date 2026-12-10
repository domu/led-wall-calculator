from alembic import op
from sqlalchemy import JSON, Column, ForeignKey, Integer, String


revision = "0006_wiring_drafts"
down_revision = "0005_users"


def upgrade():
    op.create_table(
        "wiring_drafts",
        Column("id", String(30), primary_key=True),
        Column("owner", Integer, ForeignKey("users.id"), nullable=False),
        Column("expires_at", Integer, nullable=False),
        Column("revision", Integer, nullable=False),
        Column("configuration", JSON, nullable=False),
        Column("wiring", JSON, nullable=True),
    )


def downgrade():
    op.drop_table("wiring_drafts")
