import re
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from fastapi_app.archive import Archive
from fastapi_app.main import create_app
from fastapi_app.project_wiring import WiringSettings, build_wiring
from fastapi_app.projects import ProjectStore
from panel_archive import PANEL_ARCHIVE_PATH


class WiringTests(unittest.TestCase):
    def test_controller_capacity_and_line_load(self):
        settings = WiringSettings(controller="MCTRL R5", cabinets_per_line=3)
        result = build_wiring([5, 2, 500, 500, 600, 600, 200], settings)
        self.assertEqual(len(result["power"]), 4)
        self.assertEqual(result["power"][0]["watts"], 600)
        self.assertEqual(result["power"][-1]["watts"], 200)
        self.assertEqual(result["total_watts"], 2000)
        self.assertEqual(result["network"][7]["port"], 8)
        self.assertIsNone(result["network"][8]["port"])
        self.assertEqual(len(result["network"]), 10)
        self.assertTrue(result["warnings"])
        self.assertEqual(len(result["plan"]["power_segments"]), 4)

    def test_private_preview_persistence_and_geometry_change(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        archive = Archive(directory / "led-wall.sqlite3", PANEL_ARCHIVE_PATH)
        auth = ("admin", "test-password")
        with TestClient(create_app(archive, *auth)) as client:
            response = client.get("/projects/new", auth=auth)
            token = re.search(r'name="token" value="([^"]+)"', response.text).group(1)
            project = {"token": token, "name": "Schema test", "power": 200}
            response = client.post("/projects/new", auth=auth, data=project, follow_redirects=False)
            path = response.headers["location"]
            wiring = path + "/wiring"
            self.assertEqual(client.get(wiring).status_code, 401)
            self.assertIn("Rete e alimentazione", client.get(path, auth=auth).text)
            settings = {"token": token, "controller": "MCTRL R5", "preset": "horizontal_snake_up",
                        "revision": "1", "cabinets_per_line": "5"}
            self.assertEqual(client.post(wiring, auth=auth, data={**settings, "token": "wrong"}).status_code, 403)
            preview = client.post(wiring, auth=auth, data={**settings, "action": "preview"})
            self.assertIn("AC8", preview.text)
            self.assertIn("8000 W", preview.text)
            self.assertNotIn("AC8", client.get(wiring, auth=auth).text)
            saved = client.post(wiring, auth=auth, data={**settings, "action": "save"}, follow_redirects=False)
            self.assertEqual(saved.status_code, 303)
            self.assertEqual(client.post(wiring, auth=auth, data=settings).status_code, 409)
        with TestClient(create_app(archive, *auth)) as restarted:
            self.assertIn("AC8", restarted.get(wiring, auth=auth).text)
            record = ProjectStore(archive.engine).get(int(path.rsplit("/", 1)[1]))
            self.assertEqual(len(record["wiring"]["plan"]["power_segments"]), 8)
            update = restarted.post(path, auth=auth, data={**project, "width": 3, "revision": "2"})
            self.assertEqual(update.status_code, 200)
            stale = restarted.get(wiring, auth=auth)
            self.assertIn("Il LED wall è cambiato", stale.text)
            self.assertNotIn("AC8", stale.text)
