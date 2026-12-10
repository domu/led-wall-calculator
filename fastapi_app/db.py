from sqlalchemy import JSON, Column, Integer, MetaData, String, Table, UniqueConstraint


metadata = MetaData()
panels = Table(
    "panels",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("name_key", String, nullable=False),
    Column("manufacturer_key", String, nullable=False),
    Column("project_key", String, nullable=False),
    Column("profile", JSON, nullable=False),
    UniqueConstraint("name_key", "manufacturer_key", "project_key", name="uq_panel_identity"),
)
