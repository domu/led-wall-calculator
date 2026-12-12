import re
import tempfile
import unittest
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import select

from fastapi_app.accounts import Accounts
from fastapi_app.archive import Archive
from fastapi_app.calculator import WallInput
from fastapi_app.db import projects
from fastapi_app.main import APP_DIR, create_app
from fastapi_app.projects import ProjectDetails, ProjectStore
from panel_archive import PANEL_ARCHIVE_PATH, load_panel_archive


class ProjectTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.archive = Archive(directory / "panels.sqlite3", PANEL_ARCHIVE_PATH)
        self.auth = ("admin", "test-password")

    def test_quote_pdf_uses_saved_project_and_requires_pdf_access(self):
        with TestClient(create_app(self.archive, *self.auth)) as client:
            project_id = ProjectStore(self.archive.engine).save(
                ProjectDetails(name="Prova", customer="Società Demo"), WallInput(),
            )
            path = f"/projects/{project_id}"
            page = client.get(path, auth=self.auth)
            self.assertIn("Scarica preventivo", page.text)
            token = re.search(r'name="token" value="([^"]+)"', page.text).group(1)
            fields = {"token": token, "cabinet_price": "125.50"}
            endpoint = path + "/quote.pdf"
            self.assertEqual(client.post(endpoint, data=fields).status_code, 401)
            self.assertEqual(client.post(endpoint, data={**fields, "token": "wrong"}, auth=self.auth).status_code, 403)
            self.assertEqual(client.post(endpoint, data={**fields, "cabinet_price": "-1"}, auth=self.auth).status_code, 422)
            self.assertEqual(client.post(endpoint, data={**fields, "controller_price": "1"}, auth=self.auth).status_code, 422)
            Accounts(self.archive.engine).create("commerciale", "test-password", "commercial", False)
            limited = ("commerciale", "test-password")
            self.assertNotIn("Scarica preventivo", client.get(path, auth=limited).text)
            self.assertEqual(client.post(endpoint, data=fields, auth=limited).status_code, 403)
            response = client.post(endpoint, data=fields, auth=self.auth)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["content-type"], "application/pdf")
            self.assertEqual(response.headers["cache-control"], "no-store")
            self.assertIn("Societ%C3%A0_Demo", response.headers["content-disposition"])
            self.assertTrue(response.content.startswith(b"%PDF-"))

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

    def test_matrix_selection_applies_to_network_editor_without_generating_circuits(self):
        with TestClient(create_app(self.archive, *self.auth)) as client:
            draft = client.get("/projects/prepare", auth=self.auth)
            path = draft.url.path
            token = re.search(r'name="token" value="([^"]+)"', draft.text).group(1)
            selection = client.post(path, auth=self.auth, data={
                "token": token, "revision": 1, "action": "select_controller",
                "controller": "MCTRL R5", "preset": "horizontal_snake_up", "cabinets_per_line": "",
            })
            self.assertEqual(selection.status_code, 200)
            self.assertIn('value="MCTRL R5" selected', selection.text)
            self.assertIn('"network": []', selection.text)
            network = client.get(path + "/edit?kind=network", auth=self.auth)
            self.assertIn('value="MCTRL R5" selected', network.text)
            self.assertIn('<summary class="button-link">Disegno libero</summary>', network.text)
            self.assertNotIn("Cablaggio per circuiti", network.text)
            generated = client.post(path, auth=self.auth, follow_redirects=False, data={
                "token": token, "revision": 2, "action": "preview", "controller": "MCTRL R5",
                "preset": "horizontal_snake_up", "cabinets_per_line": 5,
            })
            self.assertEqual(generated.headers["location"], path + "#riepilogo")
            updated = client.post(path, auth=self.auth, headers={"X-LED-Overview": "power"}, data={
                "token": token, "revision": 3, "action": "complete_overview", "power_source": "cabinet",
                "power": 240, "wall_power": 9600,
            })
            self.assertEqual(updated.status_code, 200)
            self.assertEqual(updated.json()["circuits"]["AC1"], 1200)
            power_editor = client.get(path + "/edit?kind=power&segment=AC1", auth=self.auth)
            self.assertIn('"cabinetWatts": 240.0', power_editor.text)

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
            self.assertIn('href="#riepilogo">Riepilogo</a>', draft.text)
            self.assertIn('>Salva potenza</button>', draft.text)
            self.assertIn("1400 × 1000 px", draft.text)
            self.assertIn("Utente <strong>admin</strong>", draft.text)
            self.assertIn("Nessun progetto salvato", client.get("/projects", auth=self.auth).text)
            token = re.search(r'name="token" value="([^"]+)"', draft.text).group(1)
            route = draft.url.path
            self.assertRegex(route, r"/projects/draft-[a-zA-Z0-9_-]{24}/wiring")
            for tab in ("panoramica", "matrice"):
                self.assertIn(f'href="#{tab}"', draft.text)
            Accounts(self.archive.engine).create("altro", "seconda-password", "technician", False)
            self.assertEqual(client.get(route, auth=("altro", "seconda-password")).status_code, 404)
            network = client.get(route + "/edit?kind=network", auth=self.auth)
            submit = 'form="wiring-editor" name="action" value="save">Applica alla bozza'
            self.assertLess(network.text.index(submit), network.text.index('class="wiring-map-scroll"'))
            power_editor = client.get(route + "/edit?kind=power", auth=self.auth)
            self.assertLess(power_editor.text.index(submit), power_editor.text.index('class="wiring-map-scroll"'))
            network = client.post(route + "/edit?kind=network", auth=self.auth, data={
                "token": token, "revision": 1, "preset": "manual", "controller": "MCTRL R5",
                "panels": "P1-1 P1-2", "main": "ethernet:1",
            })
            self.assertIn('"segment_id": "S1"', network.text)
            self.assertEqual(network.url.path, route + "/edit")
            self.assertEqual(network.url.params["segment"], "S1")
            self.assertIn('role="status">Tracciato applicato alla bozza.', network.text)
            self.assertIn('>Nuovo tracciato</a>', network.text)
            power = client.post(route + "/edit?kind=power", auth=self.auth, data={
                "token": token, "revision": 2, "preset": "manual", "panels": "P1-1 P1-2",
            })
            self.assertIn('"segment_id": "AC1"', power.text)
            self.assertEqual(power.url.path, route + "/edit")
            self.assertEqual(power.url.params["segment"], "AC1")
            self.assertIn('role="status">Tracciato applicato alla bozza.', power.text)
            self.assertIn("Nessun progetto salvato", client.get("/projects", auth=self.auth).text)
            overview = client.post(route, data={
                "token": token, "revision": 3, "action": "complete_overview", "power": 240, "px": 300, "py": 250,
            }, auth=self.auth)
            self.assertEqual(overview.status_code, 200)
            self.assertIn("8400 W", overview.text)
            self.assertIn("480 W", overview.text)
            self.assertIn("2100 × 1250 px", overview.text)
            self.assertIn("23.1%", overview.text)
            self.assertIn('id="cabinet-list-dialog"', overview.text)
            self.assertIn('"segment_id": "S1"', overview.text)
            self.assertIn('"segment_id": "AC1"', overview.text)
            from_total = client.post(route, data={
                "token": token, "revision": 4, "action": "complete_overview",
                "power": 240, "wall_power": 10500, "power_source": "wall",
            }, auth=self.auth, headers={"X-LED-Overview": "power"})
            self.assertEqual(from_total.status_code, 200)
            self.assertEqual(from_total.json(), {"revision": 5, "total": 10500, "circuits": {"AC1": 600}})
            current_power = client.get(route + "/edit?kind=power&segment=AC1", auth=self.auth)
            self.assertIn('"cabinetWatts": 300.0', current_power.text)
            self.assertIn('id="remove-trace">Rimuovi tracciato', current_power.text)
            with TestClient(create_app(self.archive, *self.auth)) as restarted:
                recovered = restarted.get(route, auth=self.auth)
                self.assertIn('value="300.0"', recovered.text)
                self.assertIn('"segment_id": "S1"', recovered.text)
                self.assertIn('"segment_id": "AC1"', recovered.text)
            saved = client.post(route, data={
                "token": token, "revision": 5, "name": "Progetto da commerciale", "action": "save_project",
            }, auth=self.auth, follow_redirects=False)
            self.assertEqual(saved.status_code, 303)
            self.assertEqual(saved.headers["location"], "/projects/1/wiring")
            final = client.get(saved.headers["location"], auth=self.auth)
            self.assertIn("Stampa progetto", final.text)
            self.assertIn('"segment_id": "AC1"', final.text)
            self.assertIn('"segment_id": "S1"', final.text)
            self.assertEqual(client.get(route, auth=self.auth).status_code, 404)
            duplicated = client.post("/projects/1/duplicate", data={"token": token}, auth=self.auth)
            self.assertIn("Progetto da commerciale (copia)", duplicated.text)
            self.assertIn("Stampa progetto", client.get("/projects/2/wiring", auth=self.auth).text)
            confirmation = client.get("/projects/2/delete", auth=self.auth)
            self.assertIn("Confermi la cancellazione", confirmation.text)
            self.assertEqual(client.post("/projects/2/delete", auth=self.auth,
                                         data={"token": token, "revision": 99}).status_code, 409)
            listing = client.post("/projects/2/delete", auth=self.auth, data={"token": token, "revision": 1})
            self.assertEqual(listing.status_code, 200)
            self.assertNotIn("Progetto da commerciale (copia)", listing.text)
            self.assertEqual(client.get("/projects/2", auth=self.auth).status_code, 404)
            self.assertEqual(client.get("/projects/1", auth=self.auth).status_code, 200)
