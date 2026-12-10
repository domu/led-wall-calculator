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

    def test_commercial_draft_can_be_previewed_saved_duplicated_and_deleted(self):
        with TestClient(create_app(self.archive, *self.auth)) as client:
            commercial = client.post("/", data={"width": 3.2, "mode": "cover"})
            self.assertIn('class="calculated-at"', commercial.text)
            self.assertIn("1400 × 1000 px", commercial.text)
            self.assertIn('formmethod="get"', commercial.text)
            draft_url = "/projects/prepare?width=3.2&mode=cover&power=200"
            login = client.get(draft_url, headers={"Accept": "text/html"}, follow_redirects=False)
            self.assertEqual(login.status_code, 303)
            self.assertIn("width%3D3.2", login.headers["location"])
            draft = client.get(draft_url, auth=self.auth)
            self.assertIn("Bozza non salvata", draft.text)
            self.assertIn("Progetto LED wall", draft.text)
            self.assertIn("Schema LED wall", draft.text)
            self.assertIn("1400 × 1000 px", draft.text)
            self.assertIn("Utente <strong>admin</strong>", draft.text)
            self.assertIn("Nessun progetto salvato", client.get("/projects", auth=self.auth).text)
            token = re.search(r'name="token" value="([^"]+)"', draft.text).group(1)
            data = {"token": token, "name": "Progetto da commerciale", "width": 3.2, "mode": "cover", "power": 200,
                    "controller": "MCTRL R5", "preset": "horizontal_snake_up", "cabinets_per_line": 5}
            preview = client.post("/projects/draft/wiring", data={**data, "action": "preview"}, auth=self.auth)
            self.assertIn('"segment_id": "AC1"', preview.text)
            self.assertIn("Nessun progetto salvato", client.get("/projects", auth=self.auth).text)
            saved = client.post("/projects/draft/wiring", data={**data, "action": "save"}, auth=self.auth,
                                follow_redirects=False)
            self.assertEqual(saved.status_code, 303)
            self.assertEqual(saved.headers["location"], "/projects/1/wiring")
            self.assertIn("Scarica PDF salvato", client.get(saved.headers["location"], auth=self.auth).text)
            duplicated = client.post("/projects/1/duplicate", data={"token": token}, auth=self.auth)
            self.assertIn("Progetto da commerciale (copia)", duplicated.text)
            self.assertIn("Scarica PDF salvato", client.get("/projects/2/wiring", auth=self.auth).text)
            confirmation = client.get("/projects/2/delete", auth=self.auth)
            self.assertIn("Confermi la cancellazione", confirmation.text)
            self.assertEqual(client.post("/projects/2/delete", auth=self.auth,
                                         data={"token": token, "revision": 99}).status_code, 409)
            listing = client.post("/projects/2/delete", auth=self.auth, data={"token": token, "revision": 1})
            self.assertEqual(listing.status_code, 200)
            self.assertNotIn("Progetto da commerciale (copia)", listing.text)
            self.assertEqual(client.get("/projects/2", auth=self.auth).status_code, 404)
            self.assertEqual(client.get("/projects/1", auth=self.auth).status_code, 200)
