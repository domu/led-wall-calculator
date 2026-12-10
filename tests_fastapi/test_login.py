import re
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from fastapi_app.archive import Archive
from fastapi_app.main import create_app
from panel_archive import PANEL_ARCHIVE_PATH


class BrowserLoginTests(unittest.TestCase):
    def test_mobile_browser_login_with_a_space_in_the_password(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        archive = Archive(directory / "panels.sqlite3", PANEL_ARCHIVE_PATH)
        with TestClient(create_app(archive, "admin", "example 2026"), base_url="https://wall.test") as client:
            headers = {"Accept": "text/html"}
            login = client.get("/projects", headers=headers)
            self.assertEqual(login.status_code, 200)
            self.assertIn("Accedi all’area riservata", login.text)
            self.assertNotIn("WWW-Authenticate", login.headers)
            wrong = client.post("/login", data={"username": "admin", "password": "example2026"})
            self.assertEqual(wrong.status_code, 401)
            self.assertIn("Nome utente o password non corretti.", wrong.text)
            self.assertNotIn("WWW-Authenticate", wrong.headers)
            result = client.post("/login", data={
                "username": "admin", "password": "example 2026", "next": "/panels",
            }, follow_redirects=False)
            self.assertEqual(result.status_code, 303)
            self.assertEqual(result.headers["location"], "/panels")
            self.assertIn("Secure", result.headers["set-cookie"])
            self.assertIn("HttpOnly", result.headers["set-cookie"])
            self.assertIn("Profili salvati", client.get("/panels", headers=headers, auth=("admin", "old")).text)
            self.assertIn("Progetti salvati", client.get("/projects", headers=headers).text)
            remote = client.post("/login", data={
                "username": "admin", "password": "example 2026", "next": "//example.org",
            }, follow_redirects=False)
            self.assertEqual(remote.headers["location"], "/projects")

    def test_profile_and_logout_revoke_the_current_browser_session(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        archive = Archive(directory / "panels.sqlite3", PANEL_ARCHIVE_PATH)
        with TestClient(create_app(archive, "admin", "example 2026"), base_url="https://wall.test") as client:
            html = {"Accept": "text/html"}
            unsigned = client.get("/profile", headers=html, follow_redirects=False)
            self.assertEqual(unsigned.status_code, 303)
            self.assertIn("next=%2Fprofile", unsigned.headers["location"])
            client.post("/login", data={"username": "admin", "password": "example 2026", "next": "/profile"})
            profile = client.get("/profile", headers=html)
            self.assertIn("Profilo utente", profile.text)
            self.assertIn("<dd>admin</dd>", profile.text)
            token = re.search(r'action="/logout"[^>]*>\s*<input[^>]*value="([^"]+)"', profile.text).group(1)
            session = client.cookies.get("led_wall_session")
            self.assertEqual(client.post("/logout", data={"token": "wrong"}).status_code, 403)
            logout = client.post("/logout", data={"token": token}, follow_redirects=False)
            self.assertEqual(logout.status_code, 303)
            self.assertEqual(logout.headers["location"], "/")
            self.assertIn("Max-Age=0", logout.headers["set-cookie"])
            self.assertNotIn("Profilo · Utente", client.get("/").text)
            denied = client.get("/projects", headers={
                **html, "Cookie": f"led_wall_session={session}",
            }, follow_redirects=False)
            self.assertEqual(denied.status_code, 303)
            self.assertTrue(denied.headers["location"].startswith("/login"))
