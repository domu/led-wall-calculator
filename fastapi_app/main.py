from datetime import datetime, timezone
import hmac
from hashlib import sha256
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from led_products import MAINTENANCE, PRODUCTS
from .accounts import Accounts
from .archive import Archive
from .auth import configure_access
from .deployment import deployment_router
from .free_wiring import free_wiring_router
from .calculator import WallInput, calculate, wall_form_values
from .project_wiring import wiring_router
from .projects import ProjectStore, project_router
from .wiring_editor import editor_router
from .wiring_workspaces import WiringWorkspaces
from .user_routes import users_router


APP_DIR = Path(__file__).parent
PANEL_FIELDS = {
    "name": ("Nome del pannello", str),
    "manufacturer": ("Produttore", str),
    "project": ("Progetto associato", str),
    "width_mm": ("Larghezza (mm)", float),
    "height_mm": ("Altezza (mm)", float),
    "pixel_pitch_mm": ("Pixel pitch (mm)", float),
    "max_absorption_w": ("Assorbimento massimo (W)", float),
    "panels_across": ("Pannelli orizzontali", int),
    "panels_down": ("Pannelli verticali", int),
}
PUBLIC_PRODUCTS = {code: {k: v for k, v in product.items() if k != "cost_m2"} for code, product in PRODUCTS.items()}


def create_app(archive=None, username=None, password=None):
    if archive is None:
        archive = Archive(Path(os.getenv("LED_WALL_DB", "data/led-wall.sqlite3")),
                          Path(os.getenv("LED_WALL_SEED", APP_DIR.parent / "panel_archive.json")))
    username = username if username is not None else os.getenv("LED_WALL_ARCHIVE_USER", "admin")
    if password is None:
        secret_file = os.getenv("LED_WALL_ARCHIVE_PASSWORD_FILE")
        password = Path(secret_file).read_text().rstrip("\r\n") if secret_file else ""

    accounts = Accounts(archive.engine)

    @asynccontextmanager
    async def lifespan(app):
        await run_in_threadpool(archive.initialize)
        await run_in_threadpool(accounts.seed, username, password)
        yield

    app = FastAPI(title="LED Wall Calculator", lifespan=lifespan)
    app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
    templates = Jinja2Templates(directory=APP_DIR / "templates")
    asset_versions = {
        name: sha256((APP_DIR / "static" / name).read_bytes()).hexdigest()[:12]
        for name in ("style.css", "calculator.js", "wiring_overview.js", "wiring_free.js", "wiring_editor.js",
                     "deployment.js")
    }
    templates.env.globals["asset_versions"] = asset_versions
    app.include_router(deployment_router(os.getenv("LED_WALL_RELEASE_VERSION", "")))
    authorize, require_admin, require_pdf = configure_access(app, templates, accounts)

    def commercial(request, values, result=None, error=None, status=200, project=None):
        partial = request.headers.get("X-LED-Partial") == "summary"
        return templates.TemplateResponse(request, "wall_summary.html" if partial else "commercial.html", {
            "values": {**WallInput().model_dump(), **values}, "result": result, "error": error, "products": PUBLIC_PRODUCTS,
            "maintenance_options": MAINTENANCE, "project": project,
            "calculated_at": datetime.now(timezone.utc).isoformat(timespec="seconds") if result else None,
        }, status_code=status, headers={"Cache-Control": "no-store"})

    @app.get("/healthz")
    def health():
        archive.check()
        return {"status": "ok"}

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request):
        data = WallInput()
        return commercial(request, data.model_dump(), calculate(data))

    @app.post("/", response_class=HTMLResponse)
    async def submit(request: Request):
        async with request.form() as form:
            values = wall_form_values(form)
            values["preset"] = form.get("preset", "")
        try:
            data = WallInput.model_validate(values)
            result = calculate(data)
        except ValidationError:
            return commercial(request, values, error="Controlla i valori numerici e le opzioni selezionate.", status=422)
        except ValueError as exc:
            return commercial(request, values, error=str(exc), status=422)
        return commercial(request, values, result, error=None if result else "Nessun cabinet intero rientra nelle dimensioni.")

    @app.post("/api/calculate")
    def calculate_api(data: WallInput):
        try:
            return {"result": calculate(data)}
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    def archive_page(request, token, profile=None, panel_id=None, error=None, status=200):
        return templates.TemplateResponse(request, "archive.html", {
            "profiles": archive.profiles(), "fields": PANEL_FIELDS, "token": token,
            "profile": profile or {"panels_across": 4, "panels_down": 3},
            "panel_id": panel_id, "error": error,
        }, status_code=status, headers={"Cache-Control": "no-store"})

    @app.get("/panels", response_class=HTMLResponse)
    def panels(request: Request, token: Annotated[str, Depends(authorize)], edit: int | None = None):
        profile = archive.get(edit) if edit is not None else None
        if edit is not None and profile is None:
            raise HTTPException(404, "Profilo non trovato.")
        return archive_page(request, token, profile, edit)

    @app.get("/panels/export")
    def export_panels(_: Annotated[str, Depends(require_admin)]):
        return JSONResponse([profile for _, profile in archive.profiles()], headers={
            "Content-Disposition": 'attachment; filename="panel_archive.json"',
            "Cache-Control": "no-store",
        })

    @app.post("/panels", response_class=HTMLResponse)
    async def save_panel(request: Request, token: Annotated[str, Depends(authorize)]):
        async with request.form() as form:
            if not hmac.compare_digest(str(form.get("token", "")).encode(), token.encode()):
                raise HTTPException(403, "Modulo non valido.")
            try:
                panel_id = int(form["panel_id"]) if form.get("panel_id") else None
            except (TypeError, ValueError):
                raise HTTPException(422, "Identificativo pannello non valido.")
            raw = {key: str(form.get(key, "")).strip() for key in PANEL_FIELDS}
        try:
            profile = {key: convert(raw[key]) for key, (_, convert) in PANEL_FIELDS.items()}
            await run_in_threadpool(archive.save, profile, panel_id)
        except ValueError:
            return await run_in_threadpool(archive_page, request, token, raw, panel_id,
                                           "Controlla nome, produttore, progetto e valori positivi.", 422)
        except IntegrityError:
            return await run_in_threadpool(archive_page, request, token, raw, panel_id,
                                           "Esiste già un profilo con questo nome, produttore e progetto.", 409)
        except LookupError:
            raise HTTPException(404, "Profilo non trovato.")
        return RedirectResponse("/panels", status_code=303)

    projects = ProjectStore(archive.engine)
    workspaces = WiringWorkspaces(projects)
    app.include_router(wiring_router(workspaces, authorize, templates, commercial))
    app.include_router(project_router(projects, authorize, require_pdf, templates, commercial))
    app.include_router(editor_router(workspaces, authorize, templates, require_pdf))
    app.include_router(free_wiring_router(workspaces, authorize))
    app.include_router(users_router(accounts, require_admin, templates))
    return app
