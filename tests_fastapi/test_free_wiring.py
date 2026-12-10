import json
import re
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from fastapi_app.archive import Archive
from fastapi_app.main import create_app
from panel_archive import PANEL_ARCHIVE_PATH


class FreeWiringTests(unittest.TestCase):
    def test_draw_both_link_types_in_unsaved_draft_and_export(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        archive = Archive(directory / "led-wall.sqlite3", PANEL_ARCHIVE_PATH)
        auth = ("admin", "initial-pass")
        with TestClient(create_app(archive, *auth)) as client:
            response = client.get("/projects/prepare?width=4&power=200", auth=auth)
            draft = response.url.path
            self.assertIn(f'href="{draft}/edit?kind=network">Editor rete dati', response.text)
            self.assertIn(f'href="{draft}/edit?kind=power">Editor alimentazione', response.text)
            self.assertNotIn("Riepilogo rete", response.text)
            self.assertNotIn("Riepilogo potenza", response.text)
            self.assertIn("Stampa progetto (PDF)", response.text)
            pdf = client.get(draft + "/pdf", auth=auth)
            self.assertEqual(pdf.status_code, 200)
            self.assertIn(b"Bozza non salvata", pdf.content)
            self.assertEqual(pdf.content.count(b"/Type /Page\n"), 3)
            self.assertIn(b"Nessun circuito salvato", pdf.content)
            self.assertEqual(client.get(draft + "/pdf").status_code, 401)
            point_ids = ("Punto-libero-1", "Punto-libero-2")
            drawing = {
                "points": [{"id": point_ids[0], "x": -0.05, "y": 0.1},
                           {"id": point_ids[1], "x": 0.55, "y": 0.6}],
                "routes": [{"id": "Collegamento-1", "start_point_id": point_ids[0],
                            "end_point_id": point_ids[1], "waypoints": [{"x": 0.2, "y": 0.4}]}],
            }
            token = None
            for index, kind in enumerate(("network", "power"), 1):
                route = draft + "/free?kind=" + kind
                editor_path = draft + "/edit"
                editor = client.get(editor_path + "?kind=" + kind, auth=auth)
                self.assertIn('id="wiring-editor"', editor.text)
                self.assertIn('id="disegno-libero"', editor.text)
                self.assertIn(f'action="{route}"', editor.text)
                self.assertIn("Mappa LED wall", editor.text)
                self.assertEqual(client.get(route, auth=auth).url.path, editor_path)
                self.assertIn(f'"pointPrefix": "Punto-libero-{kind}-"', editor.text)
                token = re.search(r'name="token" value="([^"]+)"', editor.text).group(1)
                update = {
                    "token": token, "revision": index, "drawing": json.dumps({
                        **drawing,
                        "points": [{**point, "id": point["id"] + f"-{kind}"} for point in drawing["points"]],
                        "routes": [{**drawing["routes"][0], "id": f"Collegamento-1-{kind}",
                                    "start_point_id": point_ids[0] + f"-{kind}",
                                    "end_point_id": point_ids[1] + f"-{kind}"}],
                    }),
                }
                updated = client.post(route, auth=auth, data=update)
                self.assertEqual(updated.status_code, 200)
                self.assertEqual(updated.url.path, editor_path)
                self.assertIn("Bozza non salvata", updated.text)
                self.assertIn(f'"kind": "{kind}"', updated.text)
                self.assertEqual(client.post(route, auth=auth, data=update).status_code, 409)
            self.assertIn("Nessun progetto salvato", client.get("/projects", auth=auth).text)
            self.assertIn("Collegamento-1-network", client.get(draft + "/free?kind=network", auth=auth).text)
            self.assertEqual(client.post(draft + "/free?kind=power", auth=auth, data={
                "token": token, "revision": 3, "drawing": json.dumps(drawing),
            }).status_code, 200)
            bad = {**drawing, "points": drawing["points"][:1]}
            self.assertEqual(client.post(draft + "/free?kind=power", auth=auth, data={
                "token": token, "revision": 4, "drawing": json.dumps(bad),
            }).status_code, 422)
            pdf = client.get(draft + "/pdf", auth=auth)
            self.assertEqual(pdf.status_code, 200)
            self.assertEqual(pdf.content.count(b"/Type /Page\n"), 3)
            self.assertIn(b"Collegamenti liberi: 1", pdf.content)
            saved = client.post(draft, auth=auth, data={
                "token": token, "revision": 4, "action": "save_project", "name": "Disegno libero prova",
            })
            self.assertIn("Stampa progetto (PDF)", saved.text)
            pdf = client.get(saved.url.path + "/pdf", auth=auth)
            self.assertEqual(pdf.status_code, 200)
            self.assertTrue(pdf.content.startswith(b"%PDF-"))
