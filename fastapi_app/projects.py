import hmac
from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from export_filename import pdf_filename
from quote_pdf import build_quote_pdf

from .calculator import WallInput, calculate, wall_form_values
from .db import projects


class ProjectDetails(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=160)
    customer: str = Field(default="", max_length=160)
    notes: str = Field(default="", max_length=5000)


class ProjectStore:
    def __init__(self, engine):
        self.engine = engine

    def list(self):
        with self.engine.connect() as db:
            return db.execute(select(
                projects.c.id, projects.c.name, projects.c.customer, projects.c.updated_at,
            ).where(projects.c.deleted_at.is_(None)).order_by(projects.c.updated_at.desc(), projects.c.id.desc())).mappings().all()

    def get(self, project_id):
        with self.engine.connect() as db:
            return db.execute(select(projects).where(projects.c.id == project_id, projects.c.deleted_at.is_(None))).mappings().one_or_none()

    def save(self, details, configuration, project_id=None, revision=None, *, wiring=None):
        values = {
            **details.model_dump(), "configuration": configuration.model_dump(),
            "updated_at": datetime.now(timezone.utc).replace(tzinfo=None),
        }
        with self.engine.begin() as db:
            if project_id is None:
                result = db.execute(projects.insert().values(**values, revision=1, wiring=wiring))
                return result.inserted_primary_key[0]
            updated = db.execute(projects.update().where(
                projects.c.id == project_id, projects.c.revision == revision, projects.c.deleted_at.is_(None),
            ).values(**values, revision=projects.c.revision + 1))
            if updated.rowcount != 1:
                if db.scalar(select(projects.c.id).where(projects.c.id == project_id, projects.c.deleted_at.is_(None))) is None:
                    raise HTTPException(404, "Progetto non trovato.")
                raise HTTPException(409, "Il progetto è stato aggiornato. Riaprilo prima di salvare.")
            return project_id


    def duplicate(self, project_id):
        with self.engine.begin() as db:
            db.exec_driver_sql("BEGIN IMMEDIATE")
            record = db.execute(select(projects).where(projects.c.id == project_id, projects.c.deleted_at.is_(None))).mappings().one_or_none()
            if record is None:
                raise HTTPException(404, "Progetto non trovato.")
            copy = {key: record[key] for key in ("customer", "notes", "configuration", "wiring")}
            suffix = " (copia)"
            db.execute(projects.insert().values(
                **copy, name=record["name"][:160-len(suffix)] + suffix, revision=1,
                updated_at=datetime.now(timezone.utc).replace(tzinfo=None),
            ))

    def remove(self, project_id, revision):
        with self.engine.begin() as db:
            result = db.execute(projects.update().where(
                projects.c.id == project_id, projects.c.revision == revision, projects.c.deleted_at.is_(None),
            ).values(deleted_at=datetime.now(timezone.utc).replace(tzinfo=None), revision=projects.c.revision + 1))
            if result.rowcount != 1:
                if db.scalar(select(projects.c.id).where(projects.c.id == project_id, projects.c.deleted_at.is_(None))) is None:
                    raise HTTPException(404, "Progetto non trovato.")
                raise HTTPException(409, "Il progetto è stato aggiornato. Riaprilo prima di cancellarlo.")


    def save_wiring(self, project_id, revision, wiring, *, configuration=None):
        values = {"wiring": wiring, "updated_at": datetime.now(timezone.utc).replace(tzinfo=None)}
        if configuration is not None:
            values["configuration"] = configuration
        with self.engine.begin() as db:
            updated = db.execute(projects.update().where(
                projects.c.id == project_id, projects.c.revision == revision, projects.c.deleted_at.is_(None),
            ).values(**values, revision=projects.c.revision + 1))
            if updated.rowcount != 1:
                raise HTTPException(409, "Il progetto è stato aggiornato. Riaprilo prima di continuare.")


def project_router(store, authorize, require_pdf, templates, render_calculator):
    router = APIRouter(prefix="/projects", dependencies=[Depends(authorize)])
    protected = {"Cache-Control": "no-store"}

    def editor(request, token, values, details=None, project_id=None, revision=None,
               result=None, error=None, status=200):
        return render_calculator(request, values, result, error, status, project={
            "id": project_id, "revision": revision, "token": token, "details": details or {},
            "can_pdf": request.state.user["can_pdf"],
        })

    @router.get("", response_class=HTMLResponse)
    def listing(request: Request, token: Annotated[str, Depends(authorize)]):
        return templates.TemplateResponse(request, "projects.html",
                                          {"projects": store.list(), "token": token}, headers=protected)

    @router.get("/new", response_class=HTMLResponse)
    def new(request: Request, token: Annotated[str, Depends(authorize)]):
        data = WallInput()
        return editor(request, token, data.model_dump(), result=calculate(data))

    @router.get("/{project_id}", response_class=HTMLResponse)
    def detail(request: Request, project_id: int, token: Annotated[str, Depends(authorize)]):
        record = store.get(project_id)
        if record is None:
            raise HTTPException(404, "Progetto non trovato.")
        data = WallInput.model_validate(record["configuration"])
        return editor(request, token, data.model_dump(), record, project_id, record["revision"], calculate(data))

    @router.post("/{project_id}/quote.pdf")
    def quote_pdf(
        project_id: int,
        token: Annotated[str, Depends(require_pdf)],
        form_token: Annotated[str, Form(alias="token")],
        cabinet_price: Annotated[Decimal, Form(ge=0, max_digits=10, decimal_places=2)],
        controller: Annotated[str, Form(max_length=100)] = "",
        controller_price: Annotated[Decimal, Form(ge=0, max_digits=10, decimal_places=2)] = Decimal("0"),
        installation_price: Annotated[Decimal, Form(ge=0, max_digits=10, decimal_places=2)] = Decimal("0"),
    ):
        if not hmac.compare_digest(form_token.encode(), token.encode()):
            raise HTTPException(403, "Modulo non valido.")
        controller = controller.strip()
        if controller_price and not controller:
            raise HTTPException(422, "Indica il controller per aggiungerne il prezzo.")
        record = store.get(project_id)
        if record is None:
            raise HTTPException(404, "Progetto non trovato.")
        try:
            configuration = WallInput.model_validate(record["configuration"])
            result = calculate(configuration)
        except ValueError as exc:
            raise HTTPException(422, "Controlla la configurazione del progetto.") from exc
        if result is None:
            raise HTTPException(422, "Nessun cabinet intero rientra nelle dimensioni.")
        pdf = build_quote_pdf(
            record["customer"], result["width"], result["height"], result["nx"] * result["ny"],
            cabinet_price, controller, controller_price, "", installation_price, record["notes"],
            environment=configuration.environment, maintenance=configuration.maintenance,
            pitch=configuration.pitch, product_code=result["product"],
        )
        filename = pdf_filename("preventivo-led-wall", record["customer"])
        return Response(pdf, media_type="application/pdf", headers={
            **protected, "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}",
        })

    async def save(request, token, project_id=None):
        async with request.form() as form:
            if not hmac.compare_digest(str(form.get("token", "")).encode(), token.encode()):
                raise HTTPException(403, "Modulo non valido.")
            values = wall_form_values(form)
            details = {key: str(form.get(key, "")) for key in ProjectDetails.model_fields}
            revision = str(form.get("revision", ""))
            preview = form.get("action") == "preview"
        try:
            data = WallInput.model_validate(values)
            result = calculate(data)
            if result is None:
                raise ValueError("Nessun cabinet intero rientra nelle dimensioni.")
        except ValidationError:
            return editor(request, token, values, details, project_id, revision,
                          error="Controlla i valori del LED wall.", status=422)
        except ValueError as exc:
            return editor(request, token, values, details, project_id, revision, error=str(exc), status=422)
        if preview:
            return editor(request, token, values, details, project_id, revision, result)
        try:
            validated = ProjectDetails.model_validate(details)
            current_revision = int(revision) if project_id is not None else None
        except (ValidationError, ValueError):
            return editor(request, token, values, details, project_id, revision, result,
                          error="Indica un nome valido e controlla la lunghezza dei campi.", status=422)
        saved_id = await run_in_threadpool(store.save, validated, data, project_id, current_revision)
        return RedirectResponse(f"/projects/{saved_id}", status_code=303)

    @router.post("/new", response_class=HTMLResponse)
    async def create(request: Request, token: Annotated[str, Depends(authorize)]):
        return await save(request, token)

    @router.post("/{project_id}", response_class=HTMLResponse)
    async def update(request: Request, project_id: int, token: Annotated[str, Depends(authorize)]):
        return await save(request, token, project_id)

    @router.post("/{project_id}/duplicate")
    async def duplicate(request: Request, project_id: int, token: Annotated[str, Depends(authorize)]):
        async with request.form() as form:
            if not hmac.compare_digest(str(form.get("token", "")).encode(), token.encode()):
                raise HTTPException(403, "Modulo non valido.")
        await run_in_threadpool(store.duplicate, project_id)
        return RedirectResponse("/projects", status_code=303)

    @router.get("/{project_id}/delete", response_class=HTMLResponse)
    def confirm_delete(request: Request, project_id: int, token: Annotated[str, Depends(authorize)]):
        record = store.get(project_id)
        if record is None:
            raise HTTPException(404, "Progetto non trovato.")
        return templates.TemplateResponse(request, "project_delete.html",
                                          {"project": record, "token": token}, headers=protected)

    @router.post("/{project_id}/delete")
    async def delete_project(request: Request, project_id: int, token: Annotated[str, Depends(authorize)]):
        async with request.form() as form:
            if not hmac.compare_digest(str(form.get("token", "")).encode(), token.encode()):
                raise HTTPException(403, "Modulo non valido.")
            try:
                revision = int(form.get("revision"))
            except (TypeError, ValueError):
                raise HTTPException(422, "Versione del progetto non valida.")
        await run_in_threadpool(store.remove, project_id, revision)
        return RedirectResponse("/projects", status_code=303)

    return router
