import json
import re
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from fastapi_app.archive import Archive
from fastapi_app.calculator import WallInput
from fastapi_app.main import create_app
from panel_archive import PANEL_ARCHIVE_PATH, load_panel_archive


class FastAPITests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.archive = Archive(Path(directory) / "panels.sqlite3", PANEL_ARCHIVE_PATH)
        self.client = self.enterContext(TestClient(create_app(self.archive, "admin", "test-password")))
        self.auth = ("admin", "test-password")

    def get_token(self):
        response = self.client.get("/panels", auth=self.auth)
        return re.search(r'name="token" value="([^"]+)"', response.text).group(1)

    def test_commercial_defaults_and_html_submission(self):
        page = self.client.get("/")
        self.assertIn("Area commerciale", page.text)
        self.assertIn("1600 × 1000 px", page.text)
        self.assertNotIn("cost_m2", page.text)
        response = self.client.post("/", data={**WallInput().model_dump(exclude_none=True), "width": 3.2, "mode": "cover"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("1400 × 1000 px", response.text)

    def test_assets_reuse_the_browser_origin_behind_an_https_proxy(self):
        for route in ("/", "/panels"):
            page = self.client.get(route, auth=self.auth, headers={"Host": "led-wall.example.test"})
            self.assertIn('href="/static/style.css?v=', page.text)
            self.assertNotIn("http://led-wall.example.test/static/", page.text)
        page = self.client.get("/")
        self.assertIn('src="/static/calculator.js?v=', page.text)

    def test_live_summary_has_only_results_and_reports_invalid_input(self):
        headers = {"X-LED-Partial": "summary"}
        response = self.client.post("/", data={"width": "5"}, headers=headers)
        self.assertIn("2000 × 1000 px", response.text)
        self.assertIn("Ultima modifica", response.text)
        self.assertNotIn('id="wall-form"', response.text)
        invalid = self.client.post("/", data={"pitch": "abc"}, headers=headers)
        self.assertEqual(invalid.status_code, 422)
        self.assertIn("Controlla i valori numerici", invalid.text)
        self.assertNotIn("calculated-at", invalid.text)
        page = self.client.get("/")
        self.assertRegex(page.text, r"<small(?: [^>]*)?>davide\.pedrettibiagioni@gmail\.com</small>")
        self.assertNotIn("mailto:", page.text)
        self.assertNotIn('href="tel:', page.text)

    def test_native_resolution_energy_and_catalog(self):
        response = self.client.post("/api/calculate", json={
            "cw": 1000, "ch": 500, "pitch": 1.5, "px": 640, "py": 320, "power": 200,
        })
        result = response.json()["result"]
        self.assertFalse(result["estimated"])
        self.assertEqual(result["product"], "LED-IN-P15-10050")
        self.assertEqual((result["resolution_x"], result["resolution_y"]), (2560, 1600))
        self.assertAlmostEqual(result["kwh"], 6132)
        self.assertAlmostEqual(result["cost"], 1716.96)

    def test_validation_and_no_full_cabinet(self):
        self.assertEqual(self.client.post("/api/calculate", json={"px": 40}).status_code, 422)
        self.assertEqual(self.client.post("/api/calculate", json={"mode": "bad"}).status_code, 422)
        self.assertEqual(self.client.post("/", data={"pitch": "abc"}).status_code, 422)
        response = self.client.post("/api/calculate", json={"width": 0.1, "mode": "within"})
        self.assertEqual(response.json(), {"result": None})

    def test_seed_export_and_authentication(self):
        self.assertEqual(self.client.get("/healthz").json(), {"status": "ok"})
        for route in ("/panels", "/panels/export"):
            self.assertEqual(self.client.get(route).status_code, 401)
            self.assertEqual(self.client.get(route, auth=("admin", "wrong")).status_code, 401)
        exported = self.client.get("/panels/export", auth=self.auth)
        self.assertEqual(exported.json(), load_panel_archive())
        self.assertEqual(self.client.post("/panels", auth=self.auth, data={"token": "wrong"}).status_code, 403)

    def test_save_duplicate_edit_and_restart(self):
        profile = {**load_panel_archive()[0], "name": "Prova Docker", "token": self.get_token()}
        response = self.client.post("/panels", data=profile, auth=self.auth, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        response = self.client.post("/panels", data={**profile, "name": " PROVA DOCKER "}, auth=self.auth)
        self.assertEqual(response.status_code, 409)
        panel_id = self.archive.profiles()[-1][0]
        self.assertIn("Modifica profilo", self.client.get(f"/panels?edit={panel_id}", auth=self.auth).text)
        response = self.client.post("/panels", data={**profile, "panel_id": panel_id, "width_mm": 800}, auth=self.auth)
        self.assertEqual(response.status_code, 200)
        with TestClient(create_app(self.archive, "admin", "test-password")) as restarted:
            records = restarted.get("/panels/export", auth=self.auth).json()
            self.assertEqual(len(records), len(load_panel_archive()) + 1)
            self.assertEqual(records[-1]["width_mm"], 800)

    def test_preserve_legacy_wiring_when_editing(self):
        profile = {**load_panel_archive()[0], "wiring": {}}
        seed = self.archive.path.with_name("custom-seed.json")
        seed.write_text(json.dumps([profile]))
        custom = Archive(self.archive.path.with_name("custom.sqlite"), seed)
        custom.initialize()
        previous = custom.get(1)["wiring"]
        custom.save({**profile, "name": "Nuovo nome"}, 1)
        self.assertEqual(custom.get(1)["wiring"], previous)
