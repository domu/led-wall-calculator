from typing import Annotated, Literal
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field, ValidationError
from starlette.concurrency import run_in_threadpool

from wiring_plan import validate_wiring_plan

from .auth import PRIVATE, verify_form_token
from .project_wiring import load_editor


POINT_PREFIX = "Punto-libero-"
LINK_PREFIX = "Collegamento-"


class Coordinate(BaseModel):
    x: float = Field(ge=-0.1, le=1.1)
    y: float = Field(ge=-0.1, le=1.1)


class Point(Coordinate):
    id: str = Field(pattern=r"^Punto-libero-[A-Za-z0-9_-]{1,40}$")


class Link(BaseModel):
    id: str = Field(pattern=r"^Collegamento-[A-Za-z0-9_-]{1,40}$")
    start_point_id: str = Field(max_length=100)
    end_point_id: str = Field(max_length=100)
    waypoints: list[Coordinate] = Field(default_factory=list, max_length=80)
    segment_id: str | None = Field(default=None, max_length=100)


class FreeDrawing(BaseModel):
    points: list[Point] = Field(max_length=250)
    routes: list[Link] = Field(max_length=250)


def is_free_point(point):
    return point["id"].startswith(POINT_PREFIX)


def is_free_route(route):
    return route["id"].startswith(LINK_PREFIX)


def replace_free_drawing(plan, kind, updated):
    kept_points = [point for point in plan["points"] if point["kind"] != kind or not is_free_point(point)]
    kept_routes = [route for route in plan["routes"] if route["kind"] != kind or not is_free_route(route)]
    points = [*kept_points, *({**point.model_dump(), "kind": kind} for point in updated.points)]
    routes = kept_routes[:]
    point_ids = {point["id"] for point in points}
    segment_ids = {segment["id"] for segment in plan["network_segments"]}
    for link in updated.routes:
        route = link.model_dump(exclude={"segment_id"})
        route["kind"] = kind
        if kind == "network":
            if link.segment_id and link.segment_id not in segment_ids:
                raise ValueError("Il segmento di rete selezionato non esiste.")
            route["segment_id"] = link.segment_id or link.id
        routes.append(route)
    if any(segment["source_point_id"] not in point_ids for segment in plan["power_segments"]):
        raise ValueError("Il punto corrente è usato da un circuito e non può essere rimosso.")
    return validate_wiring_plan({**plan, "points": points, "routes": routes})


def free_drawing_data(geometry, plan, diagram, kind):
    return {
        "columns": geometry[0], "rows": geometry[1],
        "points": [{**point, "editable": is_free_point(point)}
                   for point in plan["points"] if point["kind"] == kind],
        "routes": [route for route in diagram["routes"] if route["kind"] == kind and is_free_route(route)],
        "segments": [segment["id"] for segment in plan["network_segments"]] if kind == "network" else [],
        "paths": diagram[f"{kind}_paths"], "kind": kind,
        "pointPrefix": f"{POINT_PREFIX}{kind}-", "linkPrefix": f"{LINK_PREFIX}{kind}-",
    }


def editor_location(project_id, kind, segment=None):
    query = {"kind": kind}
    if segment:
        query["segment"] = segment
    return f"/projects/{project_id}/wiring/edit?{urlencode(query)}#disegno-libero"


def free_wiring_router(workspaces, authorize):
    router = APIRouter(prefix="/projects")

    @router.get("/{project_id}/wiring/free")
    def drawing(request: Request, project_id: str, kind: Literal["network", "power"],
                _: Annotated[str, Depends(authorize)]):
        workspaces.get(project_id, request.state.user["id"])
        return RedirectResponse(editor_location(project_id, kind), status_code=303, headers=PRIVATE)

    @router.post("/{project_id}/wiring/free")
    async def save(request: Request, project_id: str, kind: Literal["network", "power"],
                   token: Annotated[str, Depends(authorize)], segment: str | None = None):
        async with request.form() as form:
            verify_form_token(form.get("token", ""), token)
            revision = form.get("revision")
            raw = str(form.get("drawing", ""))
        owner = request.state.user["id"]
        record = await run_in_threadpool(workspaces.get, project_id, owner)
        if revision != str(record["revision"]):
            raise HTTPException(409, "Il progetto è stato aggiornato. Riapri il disegno prima di salvare.")
        try:
            update = FreeDrawing.model_validate_json(raw)
            geometry, plan, settings = load_editor(record)
            edited = replace_free_drawing(plan, kind, update)
        except ValidationError as exc:
            raise HTTPException(422, "Controlla punti, collegamenti e tappe del disegno.") from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        await run_in_threadpool(workspaces.save_wiring, project_id, owner, record["revision"], {
            "settings": settings, "geometry": geometry, "plan": edited,
        })
        active_segment = next((item["id"] for item in edited[f"{kind}_segments"]
                               if item["id"] == segment), None)
        return RedirectResponse(editor_location(project_id, kind, active_segment), status_code=303, headers=PRIVATE)

    return router
