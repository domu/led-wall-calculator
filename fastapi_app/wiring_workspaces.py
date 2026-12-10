import re
import secrets
import time
from threading import Lock

from fastapi import HTTPException


DRAFT_ID = r"draft-[a-zA-Z0-9_-]{24}"
DRAFT_SECONDS = 12 * 60 * 60


class WiringWorkspaces:
    """Expose saved projects and private in-memory drafts to the same editors."""

    def __init__(self, projects):
        self.projects = projects
        self.drafts = {}
        self.lock = Lock()

    def create_draft(self, owner, configuration):
        key = f"draft-{secrets.token_urlsafe(18)}"
        now = time.monotonic()
        with self.lock:
            for expired in [identifier for identifier, (expiry, _, _) in self.drafts.items() if expiry <= now]:
                self.drafts.pop(expired)
            self.drafts[key] = (now + DRAFT_SECONDS, owner, {
                "id": key, "name": "", "customer": "", "notes": "", "is_draft": True,
                "configuration": configuration.model_dump(), "wiring": None, "revision": 1,
            })
        return key

    def _draft(self, key, owner):
        entry = self.drafts.get(key)
        if not entry or entry[1] != owner or entry[0] <= time.monotonic():
            raise HTTPException(404, "Bozza non disponibile. Riapri Area progetto dal calcolatore.")
        return entry[2]

    @staticmethod
    def _project_id(key):
        if not re.fullmatch(r"[0-9]{1,18}", key):
            raise HTTPException(404, "Progetto non trovato.")
        return int(key)

    def get(self, key, owner):
        if re.fullmatch(DRAFT_ID, key):
            with self.lock:
                return self._draft(key, owner)
        record = self.projects.get(self._project_id(key))
        if record is None:
            raise HTTPException(404, "Progetto non trovato.")
        return record

    @staticmethod
    def _check_revision(record, revision):
        if record["revision"] != revision:
            raise HTTPException(409, "La bozza è stata aggiornata. Riaprila prima di continuare.")

    def save_wiring(self, key, owner, revision, wiring, *, configuration=None):
        if not re.fullmatch(DRAFT_ID, key):
            self.projects.save_wiring(self._project_id(key), revision, wiring, configuration=configuration)
            return
        with self.lock:
            record = self._draft(key, owner)
            self._check_revision(record, revision)
            self.drafts[key] = (time.monotonic() + DRAFT_SECONDS, owner, {
                **record, "wiring": wiring, "revision": revision + 1,
                "configuration": configuration if configuration is not None else record["configuration"],
            })

    def publish(self, key, owner, revision, details, configuration):
        with self.lock:
            record = self._draft(key, owner)
            self._check_revision(record, revision)
            project_id = self.projects.save(details, configuration, wiring=record["wiring"])
            self.drafts.pop(key)
        return project_id
