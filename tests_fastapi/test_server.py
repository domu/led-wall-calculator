import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from panel_archive import load_panel_archive


class ServerTests(unittest.TestCase):
    def test_http_and_persistence_across_processes(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        password = directory / "password"
        password.write_text("test-password")
        env = {
            **os.environ,
            "LED_WALL_DB": str(directory / "panels.sqlite3"),
            "LED_WALL_ARCHIVE_USER": "admin",
            "LED_WALL_ARCHIVE_PASSWORD_FILE": str(password),
        }
        authorization = base64.b64encode(b"admin:test-password").decode()

        def request(path, data=None):
            data = urlencode(data).encode() if data else None
            req = Request(f"http://127.0.0.1:18085{path}", data=data,
                          headers={"Authorization": f"Basic {authorization}"})
            with urlopen(req, timeout=2) as response:
                return response.read().decode()

        def start():
            server = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "fastapi_app.main:create_app", "--factory", "--port", "18085"],
                env=env,
            )
            self.addCleanup(stop, server)
            for _ in range(50):
                if server.poll() is not None:
                    self.fail("Uvicorn si è chiuso durante l’avvio.")
                try:
                    self.assertEqual(json.loads(request("/healthz")), {"status": "ok"})
                    return server
                except URLError:
                    time.sleep(0.1)
            self.fail("Uvicorn non risponde al controllo di avvio.")

        def stop(server):
            if server.poll() is None:
                server.terminate()
                server.wait(timeout=5)

        server = start()
        self.assertIn("1600 × 1000 px", request("/"))
        self.assertIn("canvas", request("/static/calculator.js"))
        initial = json.loads(request("/panels/export"))
        self.assertEqual(initial, load_panel_archive())
        token = re.search(r'name="token" value="([^"]+)"', request("/panels")).group(1)
        self.assertIn("Profilo persistente", request("/panels", {
            **initial[0], "name": "Profilo persistente", "token": token,
        }))
        stop(server)
        start()
        saved = json.loads(request("/panels/export"))
        self.assertEqual(saved, [*initial, {**initial[0], "name": "Profilo persistente"}])
