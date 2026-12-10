from sqlalchemy import JSON, Column, DateTime, Integer, MetaData, String, Table, Text, UniqueConstraint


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

projects = Table(
    "projects",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String(160), nullable=False),
    Column("customer", String(160), nullable=False),
    Column("notes", Text, nullable=False),
    Column("configuration", JSON, nullable=False),
    Column("wiring", JSON, nullable=True),
    Column("revision", Integer, nullable=False),
    Column("updated_at", DateTime, nullable=False),
    Column("deleted_at", DateTime, nullable=True),
)
