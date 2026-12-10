from alembic import op
from sqlalchemy import JSON, Column


revision = "0003_project_wiring"
down_revision = "0002_projects"


def upgrade():
    op.add_column("projects", Column("wiring", JSON, nullable=True))


def downgrade():
    op.drop_column("projects", "wiring")
