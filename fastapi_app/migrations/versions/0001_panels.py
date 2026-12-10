from alembic import op
from sqlalchemy import JSON, Column, Integer, String, UniqueConstraint

from panel_archive import _profile_key, load_panel_archive


revision = "0001_panels"
down_revision = None


def upgrade():
    panels = op.create_table(
        "panels",
        Column("id", Integer, primary_key=True),
        Column("name_key", String, nullable=False),
        Column("manufacturer_key", String, nullable=False),
        Column("project_key", String, nullable=False),
        Column("profile", JSON, nullable=False),
        UniqueConstraint("name_key", "manufacturer_key", "project_key", name="uq_panel_identity"),
    )
    profiles = load_panel_archive(op.get_context().config.attributes["seed"])
    for profile in profiles:
        name, manufacturer, project = _profile_key(profile)
        op.get_bind().execute(panels.insert().values(
            name_key=name, manufacturer_key=manufacturer, project_key=project, profile=profile,
        ))


def downgrade():
    op.drop_table("panels")
