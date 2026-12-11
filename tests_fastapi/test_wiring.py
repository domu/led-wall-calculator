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
            opening = client.get(wiring, auth=auth)
            self.assertIn("Schema LED wall", opening.text)
            self.assertIn('"columns": 8', opening.text)
            self.assertIn('"network": []', opening.text)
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
            reopened = restarted.get(wiring, auth=auth)
            self.assertIn("AC8", reopened.text)
            self.assertIn('"segment_id": "S1"', reopened.text)
            self.assertIn('"segment_id": "AC1"', reopened.text)
            record = ProjectStore(archive.engine).get(int(path.rsplit("/", 1)[1]))
            self.assertEqual(len(record["wiring"]["plan"]["power_segments"]), 8)
            update = restarted.post(path, auth=auth, data={**project, "width": 3, "revision": "2"})
            self.assertEqual(update.status_code, 200)
            stale = restarted.get(wiring, auth=auth)
            self.assertIn("Il LED wall è cambiato", stale.text)
            self.assertNotIn("AC8", stale.text)

    def test_manual_ports_circuits_and_pdf(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        archive = Archive(directory / "led-wall.sqlite3", PANEL_ARCHIVE_PATH)
        auth = ("admin", "test-password")
        with TestClient(create_app(archive, *auth)) as client:
            response = client.get("/projects/new", auth=auth)
            token = re.search(r'name="token" value="([^"]+)"', response.text).group(1)
            path = client.post("/projects/new", auth=auth, follow_redirects=False,
                               data={"token": token, "name": "Cablaggio manuale", "power": 200}).headers["location"]
            editor = path + "/wiring/edit"
            self.assertEqual(client.get(editor + "?kind=network").status_code, 401)
            network_editor = client.get(editor + "?kind=network", auth=auth).text
            self.assertIn("Mappa cabinet", network_editor)
            self.assertLess(network_editor.index('class="wiring-cabinet-selector"'),
                            network_editor.index('id="circuit-pixels"'))
            self.assertLess(network_editor.index('id="ethernet-usage"'), network_editor.index('data-cabinet='))
            self.assertLess(network_editor.index('class="project-nav editor-nav wiring-navigation"'),
                            network_editor.index('id="wall-wiring-overview"'))
            self.assertIn(f'href="{path}/wiring" id="wiring-tab-panoramica">Panoramica', network_editor)
            self.assertIn(f'href="{path}/wiring?view=matrice" id="wiring-tab-matrice">Matrice', network_editor)
            self.assertIn('class="fields wiring-port-fields"', network_editor)
            for name in ("main", "backup"):
                field = f'form="wiring-editor" name="{name}"'
                self.assertLess(network_editor.index(field), network_editor.index('id="circuit-pixels"'))
            network = {
                "token": token, "revision": 1, "preset": "manual", "controller": "MCTRL R5",
                "panels": "P1-3, P1-1 P1-2", "entry": "P1-1", "main": "ethernet:1", "backup": "optical:2",
                "source_x": "-5", "source_y": "25", "waypoints": "10; 20",
            }
            response = client.post(editor + "?kind=network", auth=auth, data=network)
            self.assertEqual(response.status_code, 200)
            self.assertIn("ETH 1 M", response.text)
            self.assertIn("OPT 2 B", response.text)
            self.assertIn("P1-1 → P1-2 → P1-3", response.text)
            duplicate = client.post(editor + "?kind=network", auth=auth,
                                    data={**network, "revision": 2, "panels": "P2-1", "entry": "P2-1", "backup": ""})
            self.assertEqual(duplicate.status_code, 422)
            power = {"token": token, "revision": 2, "preset": "manual", "panels": "P1-1 P1-2",
                     "source_x": "-5", "source_y": "25", "waypoints": "10; 10", "limit_watts": "800"}
            invalid = client.post(editor + "?kind=power", auth=auth, data={**power, "limit_watts": "0"})
            self.assertEqual(invalid.status_code, 422)
            self.assertIn("400 W", client.post(editor + "?kind=power", auth=auth, data=power).text)
            reopened = client.get(editor + "?kind=power&segment=AC1", auth=auth)
            self.assertIn('name="limit_watts" min="0" step="any" value="800.0"', reopened.text)
            self.assertLess(reopened.text.index('class="wiring-cabinet-selector"'),
                            reopened.text.index('id="line-watts"'))
            self.assertLess(reopened.text.index('form="wiring-editor" type="number" name="limit_watts"'),
                            reopened.text.index('id="line-usage"'))
            self.assertLess(reopened.text.index('id="line-usage"'), reopened.text.index('data-cabinet='))
            record = ProjectStore(archive.engine).get(int(path.rsplit("/", 1)[1]))
            plan = record["wiring"]["plan"]
            self.assertTrue(any(point["kind"] == "power" and point["x"] == -0.05 for point in plan["points"]))
            self.assertEqual(len(plan["routes"]), 2)
            self.assertIn("10; 20", client.get(editor + "?kind=network&segment=S1", auth=auth).text)
            pdf = client.get(path + "/wiring/pdf", auth=auth)
            self.assertEqual(pdf.status_code, 200)
            self.assertTrue(pdf.content.startswith(b"%PDF-"))
            self.assertIn(b"OPT 2", pdf.content)
            headings = (b"Pannello e matrice", b"Schema di rete e porte", b"Schema di potenza")
            offsets = [pdf.content.index(heading) for heading in headings]
            self.assertEqual(offsets, sorted(offsets))
            self.assertEqual(pdf.content.count(b"/Type /Page\n"), 3)
            self.assertEqual(pdf.content.count(b"davide.pedrettibiagioni@gmail.com"), 3)
            self.assertEqual(pdf.content.count(b"+39 340 919 1257"), 3)
            edited = client.post(editor + "?kind=network&segment=S1", auth=auth,
                                 data={**network, "revision": 3, "main": "ethernet:2", "backup": "ethernet:3"})
            self.assertIn("ETH 2 M", edited.text)
            self.assertIn("ETH 3 B", edited.text)
            removed = client.post(editor + "?kind=power&segment=AC1", auth=auth,
                                  data={"token": token, "revision": 4, "action": "remove"})
            self.assertEqual(removed.status_code, 200)
            self.assertEqual(removed.url.path, editor)
            self.assertNotIn("segment", removed.url.params)
            self.assertIn('role="status">Tracciato rimosso.', removed.text)
            self.assertIn('id="wall-wiring-overview"', removed.text)
            self.assertNotIn("400 W", removed.text)
            network_only = client.get(path + "/wiring/pdf", auth=auth)
            self.assertIn(b"Nessun circuito salvato", network_only.content)
            self.assertEqual(network_only.content.count(b"/Type /Page\n"), 3)
        with TestClient(create_app(archive, *auth)) as restarted:
            self.assertIn("ETH 3 B", restarted.get(path + "/wiring", auth=auth).text)
