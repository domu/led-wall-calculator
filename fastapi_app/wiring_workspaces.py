import re
import secrets
import time
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select

from .db import projects, wiring_drafts


DRAFT_ID = r"draft-[a-zA-Z0-9_-]{24}"
DRAFT_SECONDS = 12 * 60 * 60


class WiringWorkspaces:
    """Expose saved projects and private temporary drafts to the same editors."""

    def __init__(self, project_store):
        self.projects = project_store
        self.engine = project_store.engine

    def create_draft(self, owner, configuration):
        key = f"draft-{secrets.token_urlsafe(18)}"
        now = int(time.time())
        with self.engine.begin() as db:
            db.execute(wiring_drafts.delete().where(wiring_drafts.c.expires_at <= now))
            db.execute(wiring_drafts.insert().values(
                id=key, owner=owner, expires_at=now + DRAFT_SECONDS, revision=1,
                configuration=configuration.model_dump(),
            ))
        return key

    @staticmethod
    def _draft(db, key, owner):
        record = db.execute(select(wiring_drafts).where(
            wiring_drafts.c.id == key, wiring_drafts.c.owner == owner,
            wiring_drafts.c.expires_at > int(time.time()),
        )).mappings().one_or_none()
        if record is None:
            raise HTTPException(404, "Bozza non disponibile. Riapri Area progetto dal calcolatore.")
        return {**record, "name": "", "customer": "", "notes": "", "is_draft": True}

    @staticmethod
    def _project_id(key):
        if not re.fullmatch(r"[0-9]{1,18}", key):
            raise HTTPException(404, "Progetto non trovato.")
        return int(key)

    def get(self, key, owner):
        if re.fullmatch(DRAFT_ID, key):
            with self.engine.connect() as db:
                return self._draft(db, key, owner)
        record = self.projects.get(self._project_id(key))
        if record is None:
            raise HTTPException(404, "Progetto non trovato.")
        return record

    def get_for_edit(self, key, owner, submitted_revision, *,
                     conflict_detail="Il progetto è stato aggiornato. Riaprilo prima di continuare."):
        record = self.get(key, owner)
        if submitted_revision != str(record["revision"]):
            raise HTTPException(409, conflict_detail)
        return record

    @staticmethod
    def _check_revision(record, revision):
        if record["revision"] != revision:
            raise HTTPException(409, "La bozza è stata aggiornata. Riaprila prima di continuare.")

    def save_wiring(self, key, owner, revision, wiring, *, configuration=None):
        if not re.fullmatch(DRAFT_ID, key):
            self.projects.save_wiring(self._project_id(key), revision, wiring, configuration=configuration)
            return
        values = {"wiring": wiring, "revision": revision + 1, "expires_at": int(time.time()) + DRAFT_SECONDS}
        if configuration is not None:
            values["configuration"] = configuration
        with self.engine.begin() as db:
            db.exec_driver_sql("BEGIN IMMEDIATE")
            record = self._draft(db, key, owner)
            self._check_revision(record, revision)
            db.execute(wiring_drafts.update().where(wiring_drafts.c.id == key).values(**values))

    def publish(self, key, owner, revision, details, configuration):
        with self.engine.begin() as db:
            db.exec_driver_sql("BEGIN IMMEDIATE")
            record = self._draft(db, key, owner)
            self._check_revision(record, revision)
            result = db.execute(projects.insert().values(
                **details.model_dump(), configuration=configuration.model_dump(), wiring=record["wiring"],
                updated_at=datetime.now(timezone.utc).replace(tzinfo=None), revision=1,
            ))
            db.execute(wiring_drafts.delete().where(wiring_drafts.c.id == key))
            return result.inserted_primary_key[0]
