import hmac
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field, model_validator
from starlette.concurrency import run_in_threadpool

from novastar_catalog import novastar_products
from wall_layout import build_panel_layout
from wiring_plan import (
    ETHERNET_PORT_PIXEL_CAPACITY,
    calculate_ethernet_port_usage,
    NETWORK_ROUTE_PRESETS,
    empty_wiring_plan,
    order_network_panels,
    validate_wiring_plan,
)

from .calculator import WallInput, calculate, wall_form_values
from .projects import ProjectDetails


CONTROLLERS = {item["model"]: item for item in novastar_products if item["ethernet_ports"]}
PRESETS = {key: value["label"] for key, value in NETWORK_ROUTE_PRESETS.items()}
MAX_CABINETS = 2500


class WiringSettings(BaseModel):
    controller: str
    preset: str = "horizontal_snake_up"
    cabinets_per_line: int = Field(ge=1, le=MAX_CABINETS)

    @model_validator(mode="after")
    def check_options(self):
        if self.controller not in CONTROLLERS or self.preset not in PRESETS:
            raise ValueError("Scegli un controller e un percorso disponibili.")
        return self


def wall_geometry(data):
    result = calculate(data)
    if result is None:
        raise ValueError("Il progetto non contiene cabinet.")
    nx, ny = result["nx"], result["ny"]
    px, py = result["resolution_x"] // nx, result["resolution_y"] // ny
    if not px or not py:
        raise ValueError("Imposta una risoluzione di almeno un pixel per cabinet.")
    if nx * ny > MAX_CABINETS:
        raise ValueError(f"Questa anteprima supporta fino a {MAX_CABINETS} cabinet.")
    return [nx, ny, data.cw, data.ch, px, py, data.power]


def layout_for(geometry):
    nx, ny, width, height, px, py, watts = geometry
    return build_panel_layout(nx, ny, width, height, px, py, watts or None)


def build_wiring(geometry, settings):
    nx, ny, _, _, px, py, _ = geometry
    layout = layout_for(geometry)
    order = order_network_panels(layout, [panel["id"] for panel in layout], settings.preset)
    controller = CONTROLLERS[settings.controller]
    positions = {panel["id"]: {"x": (panel["column"] - 0.5) / nx, "y": (panel["row"] - 0.5) / ny}
                 for panel in layout}
    network_limit = ETHERNET_PORT_PIXEL_CAPACITY // (px * py)
    plan = empty_wiring_plan()
    plan["matrix_model"] = settings.controller
    if network_limit:
        for index, start in enumerate(range(0, len(order), network_limit), 1):
            segment = f"S{index}"
            ids = order[start:start + network_limit]
            plan["network_segments"].append({"id": segment, "preset": settings.preset, "panel_ids": ids})
            port = index if index <= controller["ethernet_ports"] else None
            if port is not None:
                plan["port_assignments"].append({"port": port, "role": "M", "segment_id": segment})
    for index, start in enumerate(range(0, len(order), settings.cabinets_per_line), 1):
        ids = order[start:start + settings.cabinets_per_line]
        line = f"AC{index}"
        point = f"ingresso-{line}"
        plan["points"].append({"id": point, "kind": "power", **positions[ids[0]]})
        plan["power_segments"].append({
            "id": line, "source_point_id": point, "preset": settings.preset, "panel_ids": ids,
        })
    return summarize_wiring(geometry, validate_wiring_plan(plan), layout=layout)


def summarize_wiring(geometry, plan, *, layout=None):
    nx, ny, _, _, px, py, watts = geometry
    layout = layout if layout is not None else layout_for(geometry)
    controller = CONTROLLERS.get(plan["matrix_model"])
    warnings = []
    network_groups = []
    for segment in plan["network_segments"]:
        assignments = [port for port in plan["port_assignments"] if port["segment_id"] == segment["id"]]
        main = next((port for port in assignments if port["role"] == "M"), None)
        network_groups.append({
            "id": segment["id"], "port": main["port"] if main else None,
            "ports": assignments, "panels": segment["panel_ids"], "pixels": len(segment["panel_ids"]) * px * py,
        })
    usage = calculate_ethernet_port_usage(
        layout, plan["network_segments"], plan["port_assignments"], controller["ethernet_ports"],
    ) if controller else []
    if px * py > ETHERNET_PORT_PIXEL_CAPACITY:
        warnings.append("Un solo cabinet supera il limite indicativo di pixel per porta Ethernet.")
    if any(not group["port"] for group in network_groups):
        warnings.append("Alcuni segmenti non hanno una porta principale assegnata.")
    if any(port["remaining_pixels"] < 0 for port in usage):
        warnings.append("Una o più porte Ethernet superano la capacità di riferimento.")
    if controller and (nx * px > controller["max_resolution_width"] or ny * py > controller["max_resolution_height"]):
        warnings.append("La risoluzione supera le dimensioni massime dichiarate per il controller.")
    if controller and nx * ny * px * py > controller["total_pixels"]:
        warnings.append("Il totale dei pixel supera la capacità dichiarata del controller.")
    if not watts:
        warnings.append("Imposta la potenza massima per cabinet nel progetto per stimare il carico delle linee.")
    power = [{"id": segment["id"], "panels": segment["panel_ids"],
              "watts": len(segment["panel_ids"]) * watts if watts else None}
             for segment in plan["power_segments"]]
    return {
        "plan": plan, "network": network_groups, "power": power, "usage": usage,
        "warnings": warnings, "nx": nx, "ny": ny,
        "network_covered": sum(len(group["panels"]) for group in network_groups),
        "power_covered": sum(len(group["panels"]) for group in power),
        "total_watts": nx * ny * watts if watts else None,
    }


def diagram_data(geometry, plan):
    nx, ny, width, height, _, _, _ = geometry
    layout = layout_for(geometry)
    centers = {panel["id"]: {"x": (panel["column"] - 0.5) / nx, "y": (panel["row"] - 0.5) / ny}
               for panel in layout}
    sources = {point["id"]: point for point in plan["points"]}
    routes = {route["id"]: route for route in plan["routes"]}

    def feed(kind, segment_id, default):
        route = routes.get(f"tratta-{kind}-{segment_id}")
        return [sources[route["start_point_id"]], *route["waypoints"]] if route else default

    network_paths = []
    for segment in plan["network_segments"]:
        points = [centers[panel] for panel in segment["panel_ids"]]
        assignments = [port for port in plan["port_assignments"] if port["segment_id"] == segment["id"]]
        for port in assignments or [{"role": "M"}]:
            port_kind = "OPT" if port.get("port_type") == "optical" else "ETH"
            network_paths.append({
                "segment_id": segment["id"], "role": port["role"],
                "port_label": f"{port_kind} {port['port']}" if "port" in port else "",
                "points": list(reversed(points)) if port["role"] == "B" else [*feed("network", segment["id"], []), *points],
            })
    power_paths = [{
        "segment_id": segment["id"],
        "points": [*feed("power", segment["id"], [sources[segment["source_point_id"]]]),
                   *(centers[panel] for panel in segment["panel_ids"])],
    } for segment in plan["power_segments"]]
    return {**plan, "routes": [route for route in plan["routes"] if not route["id"].startswith("tratta-")],
            "wall_width_mm": nx * width, "wall_height_mm": ny * height,
            "panel_width_mm": width, "panel_height_mm": height, "panels": layout,
            "network_paths": network_paths, "power_paths": power_paths}


def find_project(store, project_id):
    record = store.get(project_id)
    if record is None:
        raise HTTPException(404, "Progetto non trovato.")
    return record


def wiring_router(store, authorize, templates):
    router = APIRouter(prefix="/projects")

    def page(request, token, record, values=None, summary=None, error=None, status=200):
        saved = record["wiring"]
        geometry_error = None
        try:
            geometry = wall_geometry(WallInput.model_validate(record["configuration"]))
        except ValueError as exc:
            geometry = None
            geometry_error = str(exc)
        stale = bool(saved and saved["geometry"] != geometry)
        if values is None:
            values = saved["settings"] if saved else {"preset": "horizontal_snake_up"}
            if saved and not stale:
                summary = summarize_wiring(geometry, saved["plan"])
        diagram = None
        if geometry:
            plan = summary["plan"] if summary else empty_wiring_plan()
            data = diagram_data(geometry, plan)
            diagram = {
                "columns": geometry[0], "rows": geometry[1],
                "network": data["network_paths"], "power": data["power_paths"],
            }
        return templates.TemplateResponse(request, "wiring.html", {
            "project": record, "token": token, "values": values, "summary": summary,
            "controllers": CONTROLLERS, "presets": PRESETS, "capacity": ETHERNET_PORT_PIXEL_CAPACITY,
            "error": error, "stale": stale, "geometry_error": geometry_error, "diagram": diagram,
            "stored": values is not None and saved and not stale and summary and summary["plan"] == saved["plan"],
        }, status_code=status, headers={"Cache-Control": "no-store"})

    @router.get("/{project_id}/wiring", response_class=HTMLResponse)
    def wiring(request: Request, project_id: int, token: Annotated[str, Depends(authorize)]):
        return page(request, token, find_project(store, project_id))

    @router.post("/{project_id}/wiring", response_class=HTMLResponse)
    async def submit(request: Request, project_id: int, token: Annotated[str, Depends(authorize)]):
        async with request.form() as form:
            if not hmac.compare_digest(str(form.get("token", "")).encode(), token.encode()):
                raise HTTPException(403, "Modulo non valido.")
            values = {key: form.get(key) for key in WiringSettings.model_fields}
            revision = form.get("revision")
            save = form.get("action") == "save"
        record = await run_in_threadpool(find_project, store, project_id)
        if revision != str(record["revision"]):
            raise HTTPException(409, "Il progetto è stato aggiornato. Riaprilo prima di continuare.")
        try:
            settings = WiringSettings.model_validate(values)
        except ValueError:
            return page(request, token, record, values, error="Controlla controller, percorso e cabinet per linea.", status=422)
        try:
            geometry = wall_geometry(WallInput.model_validate(record["configuration"]))
            summary = build_wiring(geometry, settings)
        except ValueError as exc:
            return page(request, token, record, values, error=str(exc), status=422)
        if not save:
            return page(request, token, record, values, summary)
        await run_in_threadpool(store.save_wiring, project_id, record["revision"], {
            "settings": settings.model_dump(), "geometry": geometry, "plan": summary["plan"],
        })
        return RedirectResponse(f"/projects/{project_id}/wiring", status_code=303)

    return router


def draft_router(store, authorize, templates, commercial):
    router = APIRouter(prefix="/projects")

    def render(request, token, data, geometry, settings=None, details=None, summary=None, error=None, status=200):
        plan = summary["plan"] if summary else empty_wiring_plan()
        paths = diagram_data(geometry, plan)
        return templates.TemplateResponse(request, "wiring.html", {
            "draft": data.model_dump(exclude_none=True), "wall_result": calculate(data),
            "project": details or {}, "token": token, "values": settings or {"preset": "horizontal_snake_up"},
            "summary": summary, "controllers": CONTROLLERS, "presets": PRESETS,
            "capacity": ETHERNET_PORT_PIXEL_CAPACITY, "error": error,
            "diagram": {"columns": geometry[0], "rows": geometry[1],
                        "network": paths["network_paths"], "power": paths["power_paths"]},
        }, status_code=status, headers={"Cache-Control": "no-store"})

    def prepare_form(request, token, inputs):
        values = wall_form_values(inputs)
        try:
            data = WallInput.model_validate(values)
            geometry = wall_geometry(data)
        except ValueError:
            return commercial(request, values, error="Controlla dimensioni e risoluzione del LED wall.", status=422)
        return render(request, token, data, geometry)

    @router.get("/prepare", response_class=HTMLResponse)
    def prepare(request: Request, token: Annotated[str, Depends(authorize)]):
        return prepare_form(request, token, request.query_params)

    @router.post("/prepare", response_class=HTMLResponse)
    async def prepare_post(request: Request, token: Annotated[str, Depends(authorize)]):
        async with request.form() as form:
            return prepare_form(request, token, form)

    @router.post("/draft/wiring", response_class=HTMLResponse)
    async def draft(request: Request, token: Annotated[str, Depends(authorize)]):
        async with request.form() as form:
            if not hmac.compare_digest(str(form.get("token", "")).encode(), token.encode()):
                raise HTTPException(403, "Modulo non valido.")
            values = wall_form_values(form)
            details = {key: str(form.get(key, "")) for key in ProjectDetails.model_fields}
            settings = {key: form.get(key, "") for key in WiringSettings.model_fields}
            action = form.get("action")
        try:
            data = WallInput.model_validate(values)
            geometry = wall_geometry(data)
        except ValueError:
            return commercial(request, values, error="Controlla dimensioni e risoluzione del LED wall.", status=422)
        summary = None
        wiring = None
        if action == "preview" or settings["controller"] or settings["cabinets_per_line"]:
            try:
                selected = WiringSettings.model_validate(settings)
                summary = build_wiring(geometry, selected)
                wiring = {"settings": selected.model_dump(), "geometry": geometry, "plan": summary["plan"]}
            except ValueError:
                return render(request, token, data, geometry, settings, details,
                              error="Controlla controller, percorso e cabinet per linea.", status=422)
        if action == "preview":
            return render(request, token, data, geometry, settings, details, summary)
        try:
            project = ProjectDetails.model_validate(details)
        except ValueError:
            return render(request, token, data, geometry, settings, details, summary,
                          error="Indica un nome valido per il progetto.", status=422)
        saved_id = await run_in_threadpool(store.save, project, data, wiring=wiring)
        return RedirectResponse(f"/projects/{saved_id}/wiring", status_code=303)

    return router
