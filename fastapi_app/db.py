from sqlalchemy import JSON, Boolean, CheckConstraint, Column, DateTime, ForeignKey, Integer, MetaData, String, Table, Text, UniqueConstraint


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

users = Table(
    "users", metadata,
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

wiring_drafts = Table(
    "wiring_drafts", metadata,
    Column("id", String(30), primary_key=True),
    Column("owner", Integer, ForeignKey("users.id"), nullable=False),
    Column("expires_at", Integer, nullable=False),
    Column("revision", Integer, nullable=False),
    Column("configuration", JSON, nullable=False),
    Column("wiring", JSON, nullable=True),
)
