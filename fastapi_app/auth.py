import hashlib
import hmac
import re
import secrets
import time
from urllib.parse import urlencode, urlsplit

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBasic


SESSION_COOKIE = "led_wall_session"
SESSION_SECONDS = 12 * 60 * 60
PRIVATE_PATH = re.compile(r"/(?:panels(?:/export)?|projects(?:/new|/prepare|/\d+(?:/delete|/wiring(?:/edit|/pdf)?)?)?)")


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
    session_key = secrets.token_bytes(32)
    form_token = hmac.new(password.encode(), b"panel-archive-form", hashlib.sha256).hexdigest()
    private = {"Cache-Control": "no-store"}

    def valid_credentials(user, supplied):
        user_ok = hmac.compare_digest(user.encode(), username.encode())
        password_ok = hmac.compare_digest(supplied.encode(), password.encode())
        return user_ok and password_ok

    def signature(expires):
        return hmac.new(session_key, expires.encode(), hashlib.sha256).hexdigest()

    def valid_session(value):
        expires, _, signed = value.partition(".")
        return (expires.isascii() and expires.isdecimal() and len(expires) <= 12
                and int(expires) > time.time()
                and hmac.compare_digest(signed.encode(), signature(expires).encode()))

    def active_user(request):
        return {"active_user": getattr(request.state, "active_user", None) or (
            username if password and valid_session(request.cookies.get(SESSION_COOKIE, "")) else None
        )}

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
        expires = str(int(time.time()) + SESSION_SECONDS)
        response = RedirectResponse(next_url, status_code=303, headers=private)
        response.set_cookie(
            SESSION_COOKIE, f"{expires}.{signature(expires)}", max_age=SESSION_SECONDS,
            secure=request.url.scheme == "https" or request.url.hostname not in {"localhost", "127.0.0.1", "::1"},
            httponly=True, samesite="lax",
        )
        return response

    async def authorize(request: Request):
        if not password:
            raise HTTPException(503, "Accesso all’area riservata da configurare.")
        if valid_session(request.cookies.get(SESSION_COOKIE, "")):
            return form_token
        if "text/html" in request.headers.get("accept", ""):
            target = destination(str(request.url.path) + ("?" + request.url.query if request.url.query else ""))
            raise HTTPException(303, headers={**private, "Location": "/login?" + urlencode({"next": target})})
        credentials = await basic(request)
        if credentials and valid_credentials(credentials.username, credentials.password):
            request.state.active_user = username
            return form_token
        raise HTTPException(401, "Accesso riservato.", headers={"WWW-Authenticate": 'Basic realm="LED Wall Calculator"'})

    return authorize
