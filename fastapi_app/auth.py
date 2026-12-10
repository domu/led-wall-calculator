import hashlib
import hmac
import re
import secrets
import time
from threading import Lock
from urllib.parse import urlencode, urlsplit

from fastapi import Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBasic


SESSION_COOKIE = "led_wall_session"
SESSION_SECONDS = 12 * 60 * 60
PRIVATE_PATH = re.compile(r"/(?:profile|panels(?:/export)?|projects(?:/new|/prepare|/\d+(?:/delete|/wiring(?:/edit|/pdf)?)?)?)")


def destination(value):
    try:
        parts = urlsplit(value)
    except ValueError:
        return "/projects"
    if parts.scheme or parts.netloc or not PRIVATE_PATH.fullmatch(parts.path):
        return "/projects"
    return parts.path + ("?" + parts.query if parts.query else "")


def configure_access(app, templates, username, password):
    basic = HTTPBasic(auto_error=False)
    sessions = {}
    session_lock = Lock()
    form_token = hmac.new(password.encode(), b"panel-archive-form", hashlib.sha256).hexdigest()
    private = {"Cache-Control": "no-store"}

    def valid_credentials(user, supplied):
        user_ok = hmac.compare_digest(user.encode(), username.encode())
        password_ok = hmac.compare_digest(supplied.encode(), password.encode())
        return user_ok and password_ok

    def current_session(request):
        key = request.cookies.get(SESSION_COOKIE, "")
        with session_lock:
            return key if sessions.get(key, 0) > time.monotonic() else ""

    def start_session(request):
        session = secrets.token_urlsafe(32)
        now = time.monotonic()
        with session_lock:
            for expired in [key for key, expires in sessions.items() if expires <= now]:
                sessions.pop(expired)
            sessions.pop(request.cookies.get(SESSION_COOKIE, ""), None)
            sessions[session] = now + SESSION_SECONDS
        return session

    def secure_cookie(request):
        return request.url.scheme == "https" or request.url.hostname not in {"localhost", "127.0.0.1", "::1"}

    def logout_token(session):
        return hmac.new(session.encode(), b"led-wall-logout", hashlib.sha256).hexdigest()

    def active_user(request):
        session = current_session(request)
        return {
            "active_user": username if session else getattr(request.state, "active_user", None),
            "logout_token": logout_token(session) if session else None,
        }

    templates.context_processors.append(active_user)

    def login_page(request, next_url, error=None, status=200):
        return templates.TemplateResponse(request, "login.html", {
            "next_url": next_url, "error": error,
        }, status_code=status, headers=private)

    @app.get("/login")
    def login(request: Request, next: str = "/projects"):
        return login_page(request, destination(next))

    @app.post("/login")
    async def sign_in(request: Request):
        async with request.form() as form:
            next_url = destination(str(form.get("next", "")))
            user = str(form.get("username", "")).strip()
            supplied = str(form.get("password", ""))
        if not password:
            return login_page(request, next_url, "L’accesso all’area riservata è da configurare.", 503)
        if not valid_credentials(user, supplied):
            return login_page(request, next_url, "Nome utente o password non corretti.", 401)
        session = start_session(request)
        response = RedirectResponse(next_url, status_code=303, headers=private)
        response.set_cookie(
            SESSION_COOKIE, session, max_age=SESSION_SECONDS,
            secure=secure_cookie(request),
            httponly=True, samesite="lax",
        )
        return response

    async def authorize(request: Request):
        if not password:
            raise HTTPException(503, "Accesso all’area riservata da configurare.")
        if current_session(request):
            return form_token
        if "text/html" in request.headers.get("accept", ""):
            target = destination(str(request.url.path) + ("?" + request.url.query if request.url.query else ""))
            raise HTTPException(303, headers={**private, "Location": "/login?" + urlencode({"next": target})})
        credentials = await basic(request)
        if credentials and valid_credentials(credentials.username, credentials.password):
            request.state.active_user = username
            return form_token
        raise HTTPException(401, "Accesso riservato.", headers={"WWW-Authenticate": 'Basic realm="LED Wall Calculator"'})

    @app.get("/profile", dependencies=[Depends(authorize)])
    def profile(request: Request):
        return templates.TemplateResponse(request, "profile.html", {"account_name": username}, headers=private)

    @app.post("/logout")
    async def sign_out(request: Request):
        session = current_session(request)
        if session:
            async with request.form() as form:
                token = str(form.get("token", ""))
            if not hmac.compare_digest(token.encode(), logout_token(session).encode()):
                raise HTTPException(403, "Modulo non valido.")
            with session_lock:
                sessions.pop(session, None)
        response = RedirectResponse("/", status_code=303, headers=private)
        response.delete_cookie(SESSION_COOKIE, secure=secure_cookie(request), httponly=True, samesite="lax")
        return response

    return authorize
