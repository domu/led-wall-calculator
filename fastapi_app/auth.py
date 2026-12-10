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
from starlette.concurrency import run_in_threadpool

from .accounts import ROLES
from .wiring_workspaces import DRAFT_ID


SESSION_COOKIE = "led_wall_session"
SESSION_SECONDS = 12 * 60 * 60
PRIVATE_PATH = re.compile(
    rf"/(?:profile|users|panels(?:/export)?|projects(?:/new|/prepare|/\d+(?:/delete|/wiring(?:/edit|/free|/pdf)?)?"
    rf"|/{DRAFT_ID}/wiring(?:/edit|/free|/pdf)?)?)"
)
PRIVATE = {"Cache-Control": "no-store"}


def destination(value):
    try:
        parts = urlsplit(value)
    except ValueError:
        return "/projects"
    if parts.scheme or parts.netloc or not PRIVATE_PATH.fullmatch(parts.path):
        return "/projects"
    return parts.path + ("?" + parts.query if parts.query else "")


def verify_form_token(value, expected):
    if not hmac.compare_digest(str(value).encode(), expected.encode()):
        raise HTTPException(403, "Modulo non valido.")


def configure_access(app, templates, accounts):
    basic = HTTPBasic(auto_error=False)
    sessions = {}
    session_lock = Lock()

    def session_user(request):
        key = request.cookies.get(SESSION_COOKIE, "")
        with session_lock:
            info = sessions.get(key)
        if info and info[2] > time.monotonic():
            user = accounts.get(info[0])
            if user and user["active"] and user["auth_version"] == info[1]:
                return user
        return None

    def start_session(request, user):
        key = secrets.token_urlsafe(32)
        now = time.monotonic()
        with session_lock:
            for expired in [key for key, info in sessions.items() if info[2] <= now]:
                sessions.pop(expired)
            sessions.pop(request.cookies.get(SESSION_COOKIE, ""), None)
            sessions[key] = (user["id"], user["auth_version"], now + SESSION_SECONDS)
        return key

    def secure_cookie(request):
        return request.url.scheme == "https" or request.url.hostname not in {"localhost", "127.0.0.1", "::1"}

    def cookie_token(request, purpose):
        return hmac.new(request.cookies.get(SESSION_COOKIE, "").encode(), purpose, hashlib.sha256).hexdigest()

    def end_session(request, target):
        with session_lock:
            sessions.pop(request.cookies.get(SESSION_COOKIE, ""), None)
        response = RedirectResponse(target, status_code=303, headers=PRIVATE)
        response.delete_cookie(SESSION_COOKIE, secure=secure_cookie(request), httponly=True, samesite="lax")
        return response

    def active_user(request):
        user = getattr(request.state, "user", None) or session_user(request)
        browser_session = bool(user and request.cookies.get(SESSION_COOKIE) and session_user(request))
        return {
            "active_user": user["username"] if user else None,
            "is_admin": bool(user and user["role"] == "admin"),
            "can_export_pdf": bool(user and user["can_pdf"]),
            "logout_token": cookie_token(request, b"led-wall-logout") if browser_session else None,
        }

    templates.context_processors.append(active_user)

    def login_page(request, next_url, error=None, status=200, password_changed=False):
        return templates.TemplateResponse(request, "login.html", {
            "next_url": next_url, "error": error, "password_changed": password_changed,
        }, status_code=status, headers=PRIVATE)

    @app.get("/login")
    def login(request: Request, next: str = "/projects", password_changed: bool = False):
        return login_page(request, destination(next), password_changed=password_changed)

    @app.post("/login")
    async def sign_in(request: Request):
        async with request.form() as form:
            next_url = destination(str(form.get("next", "")))
            name = str(form.get("username", ""))
            password = str(form.get("password", ""))
        user = await run_in_threadpool(accounts.authenticate, name, password)
        if not user:
            if not await run_in_threadpool(accounts.configured):
                return login_page(request, next_url, "L’accesso all’area riservata è da configurare.", 503)
            return login_page(request, next_url, "Nome utente o password non corretti.", 401)
        key = start_session(request, user)
        response = RedirectResponse(next_url, status_code=303, headers=PRIVATE)
        response.set_cookie(SESSION_COOKIE, key, max_age=SESSION_SECONDS, secure=secure_cookie(request), httponly=True, samesite="lax")
        return response

    async def authorize(request: Request):
        user = await run_in_threadpool(session_user, request)
        if user:
            request.state.user = user
            return cookie_token(request, b"led-wall-form")
        if not await run_in_threadpool(accounts.configured):
            raise HTTPException(503, "Accesso all’area riservata da configurare.")
        if "text/html" in request.headers.get("accept", ""):
            target = destination(str(request.url.path) + ("?" + request.url.query if request.url.query else ""))
            raise HTTPException(303, headers={**PRIVATE, "Location": "/login?" + urlencode({"next": target})})
        credentials = await basic(request)
        if credentials:
            user = await run_in_threadpool(accounts.authenticate, credentials.username, credentials.password)
            if user:
                request.state.user = user
                return user["csrf_secret"]
        raise HTTPException(401, "Accesso riservato.", headers={"WWW-Authenticate": 'Basic realm="LED Wall Calculator"'})

    def require_admin(request: Request, token: str = Depends(authorize)):
        if request.state.user["role"] != "admin":
            raise HTTPException(403, "Operazione riservata agli amministratori.")
        return token

    def require_pdf(request: Request, token: str = Depends(authorize)):
        if not request.state.user["can_pdf"]:
            raise HTTPException(403, "L’account non è abilitato a scaricare i PDF tecnici.")
        return token

    def profile_page(request, token, error=None, status=200):
        return templates.TemplateResponse(request, "profile.html", {
            "account": request.state.user, "roles": ROLES, "token": token, "error": error,
        }, status_code=status, headers=PRIVATE)

    @app.get("/profile")
    def profile(request: Request, token: str = Depends(authorize)):
        return profile_page(request, token)

    @app.post("/profile/password")
    async def change_password(request: Request, token: str = Depends(authorize)):
        async with request.form() as form:
            verify_form_token(form.get("token", ""), token)
            current = str(form.get("current_password", ""))
            new = str(form.get("new_password", ""))
            confirmation = str(form.get("confirm_password", ""))
        if new != confirmation:
            return profile_page(request, token, "Le due nuove password non coincidono.", 422)
        try:
            await run_in_threadpool(accounts.change_password, request.state.user, current, new)
        except ValueError as exc:
            return profile_page(request, token, str(exc), 422)
        return end_session(request, "/login?next=%2Fprofile&password_changed=1")

    @app.post("/logout")
    async def sign_out(request: Request):
        if await run_in_threadpool(session_user, request):
            async with request.form() as form:
                verify_form_token(form.get("token", ""), cookie_token(request, b"led-wall-logout"))
        return end_session(request, "/")

    return authorize, require_admin, require_pdf
