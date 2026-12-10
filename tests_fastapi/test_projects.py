import re
import tempfile
import unittest
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import select

from fastapi_app.archive import Archive
from fastapi_app.calculator import WallInput
from fastapi_app.db import projects
from fastapi_app.main import APP_DIR, create_app
from panel_archive import PANEL_ARCHIVE_PATH, load_panel_archive


class ProjectTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.archive = Archive(directory / "panels.sqlite3", PANEL_ARCHIVE_PATH)
        self.auth = ("admin", "test-password")

    def test_existing_database_upgrade_and_project_workflow(self):
        config = Config()
        config.set_main_option("script_location", str(APP_DIR / "migrations"))
        with self.archive.engine.begin() as db:
            config.attributes.update(connection=db, seed=PANEL_ARCHIVE_PATH)
            command.upgrade(config, "0001_panels")
        with TestClient(create_app(self.archive, *self.auth)) as client:
            self.assertEqual(client.get("/panels/export", auth=self.auth).json(), load_panel_archive())
            self.assertEqual(client.get("/projects").status_code, 401)
            self.assertEqual(client.get("/projects/new").status_code, 401)
            self.assertEqual(client.post("/projects/new", data={"name": "Privato"}).status_code, 401)
            public_form = {**WallInput().model_dump(exclude_none=True), "width": 3.2, "mode": "cover"}
            draft = client.post("/projects/prepare", data=public_form, auth=self.auth)
            self.assertIn("1400 × 1000 px", draft.text)
            self.assertIn("Nessun progetto salvato", client.get("/projects", auth=self.auth).text)
            token = re.search(r'name="token" value="([^"]+)"', draft.text).group(1)
            data = {**public_form, "token": token, "name": "Progetto demo", "customer": "Cliente demo", "notes": "Uso interno"}
            self.assertEqual(client.post("/projects/new", data={**data, "token": "wrong"}, auth=self.auth).status_code, 403)
            self.assertEqual(client.post("/projects/new", data={**data, "name": " "}, auth=self.auth).status_code, 422)
            self.assertIn("1400 × 1000 px", client.post("/projects/new", data={**data, "action": "preview"}, auth=self.auth).text)
            self.assertIn("Nessun progetto salvato", client.get("/projects", auth=self.auth).text)
            saved = client.post("/projects/new", data=data, auth=self.auth, follow_redirects=False)
            self.assertEqual(saved.status_code, 303)
            path = saved.headers["location"]
            self.assertEqual(client.get(path).status_code, 401)
            detail = client.get(path, auth=self.auth)
            self.assertIn("Uso interno", detail.text)
            self.assertEqual(detail.headers["cache-control"], "no-store")
            update = {**data, "revision": 1, "notes": "Nota modificata"}
            self.assertIn("Nota modificata", client.post(path, data=update, auth=self.auth).text)
            self.assertEqual(client.post(path, data=update, auth=self.auth).status_code, 409)
            self.assertEqual(client.get("/projects/999", auth=self.auth).status_code, 404)
        with TestClient(create_app(self.archive, *self.auth)) as restarted:
            self.assertIn("Progetto demo", restarted.get("/projects", auth=self.auth).text)
            detail = restarted.get(path, auth=self.auth)
            self.assertIn("Nota modificata", detail.text)
            self.assertIn("1400 × 1000 px", detail.text)
            with self.archive.engine.connect() as db:
                self.assertEqual(db.scalar(select(projects.c.revision)), 2)
