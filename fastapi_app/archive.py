from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine, select

from panel_archive import _profile_key, _validate_profile
from .db import panels


class Archive:
    def __init__(self, path: Path, seed: Path):
        self.path = path
        self.seed = seed
        self.engine = create_engine(URL.create("sqlite", database=str(path)), connect_args={"timeout": 10})

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        config = Config()
        config.set_main_option("script_location", str(Path(__file__).with_name("migrations")))
        with self.engine.begin() as db:
            db.exec_driver_sql("BEGIN IMMEDIATE")
            config.attributes.update(connection=db, seed=self.seed)
            command.upgrade(config, "head")

    def check(self):
        with self.engine.connect() as db:
            db.execute(select(panels.c.id).limit(1)).first()

    def profiles(self):
        with self.engine.connect() as db:
            return [(row.id, row.profile) for row in
                    db.execute(select(panels.c.id, panels.c.profile).order_by(panels.c.id))]

    def get(self, panel_id):
        with self.engine.connect() as db:
            return db.scalar(select(panels.c.profile).where(panels.c.id == panel_id))

    def save(self, profile, panel_id=None):
        with self.engine.begin() as db:
            db.exec_driver_sql("BEGIN IMMEDIATE")
            if panel_id is not None:
                previous = db.scalar(select(panels.c.profile).where(panels.c.id == panel_id))
                if previous is None:
                    raise LookupError(panel_id)
                if "wiring" in previous:
                    profile = {**profile, "wiring": previous["wiring"]}
            normalized = _validate_profile(profile)
            name, manufacturer, project = _profile_key(normalized)
            query = (panels.insert() if panel_id is None else
                     panels.update().where(panels.c.id == panel_id))
            db.execute(query.values(
                name_key=name, manufacturer_key=manufacturer, project_key=project, profile=normalized,
            ))
