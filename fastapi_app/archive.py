import json
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from panel_archive import _profile_key, _validate_profile, load_panel_archive


class Archive:
    def __init__(self, path: Path, seed: Path):
        self.path = path
        self.seed = seed

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            yield db

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 1:
                return
            if version != 0:
                raise RuntimeError(f"Versione archivio SQLite non supportata: {version}")
            db.execute("""
                CREATE TABLE panels (
                    id INTEGER PRIMARY KEY,
                    name_key TEXT NOT NULL,
                    manufacturer_key TEXT NOT NULL,
                    project_key TEXT NOT NULL,
                    profile TEXT NOT NULL CHECK (json_valid(profile)),
                    UNIQUE (name_key, manufacturer_key, project_key)
                )
            """)
            for profile in load_panel_archive(self.seed):
                db.execute("INSERT INTO panels (name_key, manufacturer_key, project_key, profile) VALUES (?, ?, ?, ?)",
                           self.values(profile))
            db.execute("PRAGMA user_version = 1")

    @staticmethod
    def values(profile):
        return (*_profile_key(profile), json.dumps(profile, ensure_ascii=False))

    def profiles(self):
        with self.connect() as db:
            return [(row[0], json.loads(row[1])) for row in db.execute("SELECT id, profile FROM panels ORDER BY id")]

    def get(self, panel_id):
        with self.connect() as db:
            row = db.execute("SELECT profile FROM panels WHERE id = ?", (panel_id,)).fetchone()
            return json.loads(row[0]) if row else None

    def save(self, profile, panel_id=None):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if panel_id is not None:
                row = db.execute("SELECT profile FROM panels WHERE id = ?", (panel_id,)).fetchone()
                if row is None:
                    raise LookupError(panel_id)
                previous = json.loads(row[0])
                if "wiring" in previous:
                    profile = {**profile, "wiring": previous["wiring"]}
            normalized = _validate_profile(profile)
            values = self.values(normalized)
            if panel_id is None:
                db.execute("INSERT INTO panels (name_key, manufacturer_key, project_key, profile) VALUES (?, ?, ?, ?)", values)
            else:
                db.execute("UPDATE panels SET name_key = ?, manufacturer_key = ?, project_key = ?, profile = ? WHERE id = ?",
                           (*values, panel_id))
