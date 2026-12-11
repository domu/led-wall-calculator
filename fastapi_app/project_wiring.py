import hmac
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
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


NETWORK_COLORS = (
    ("#38bdf8", "#84a9bb"),
    ("#4ade80", "#86aa93"),
    ("#ffb84d", "#c1a477"),
    ("#c084fc", "#a68dbc"),
    ("#f472b6", "#bc8ca5"),
    ("#2dd4bf", "#7cacaa"),
)


def network_colors(index):
    main, backup = NETWORK_COLORS[index % len(NETWORK_COLORS)]
    return {"M": main, "B": backup}


def load_editor(record):
    geometry = wall_geometry(WallInput.model_validate(record["configuration"]))
    saved = record["wiring"]
    if saved and saved["geometry"] == geometry:
        return geometry, saved["plan"], saved["settings"]
    settings = saved["settings"] if saved else {"preset": "horizontal_snake_up", "cabinets_per_line": ""}
    return geometry, empty_wiring_plan(), settings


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
    for index, segment in enumerate(plan["network_segments"]):
        points = [centers[panel] for panel in segment["panel_ids"]]
        assignments = [port for port in plan["port_assignments"] if port["segment_id"] == segment["id"]]
        for port in assignments or [{"role": "M"}]:
            port_kind = "OPT" if port.get("port_type") == "optical" else "ETH"
            network_paths.append({
                "segment_id": segment["id"], "role": port["role"],
                "color": network_colors(index)[port["role"]],
                "port_label": f"{port_kind} {port['port']}" if "port" in port else "",
                "points": list(reversed(points)) if port["role"] == "B" else [*feed("network", segment["id"], []), *points],
            })
    power_paths = [{
        "segment_id": segment["id"],
        "points": [*feed("power", segment["id"], [sources[segment["source_point_id"]]]),
                   *(centers[panel] for panel in segment["panel_ids"])],
    } for segment in plan["power_segments"]]
    free_routes = [route for route in plan["routes"] if not route["id"].startswith("tratta-")]
    free_paths = [{
        "kind": route["kind"], "points": [sources[route["start_point_id"]],
                                          *route["waypoints"], sources[route["end_point_id"]]],
    } for route in free_routes]
    return {**plan, "routes": free_routes, "free_paths": free_paths,
            "wall_width_mm": nx * width, "wall_height_mm": ny * height,
            "panel_width_mm": width, "panel_height_mm": height, "panels": layout,
            "network_paths": network_paths, "power_paths": power_paths}


def diagram_preview(geometry, data):
    return {
        "columns": geometry[0], "rows": geometry[1],
        "network": data["network_paths"], "power": data["power_paths"], "free": data["free_paths"],
    }


def wiring_router(workspaces, authorize, templates, commercial):
    router = APIRouter(prefix="/projects")

    def page(request, token, record, values=None, summary=None, error=None, status=200):
        saved = record["wiring"]
        configuration = WallInput.model_validate(record["configuration"])
        geometry_error = None
        try:
            geometry = wall_geometry(configuration)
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
            data = diagram_data(geometry, summary["plan"] if summary else empty_wiring_plan())
            diagram = diagram_preview(geometry, data)
        return templates.TemplateResponse(request, "wiring.html", {
            "project": record, "token": token, "values": values, "summary": summary,
            "controllers": CONTROLLERS, "presets": PRESETS, "capacity": ETHERNET_PORT_PIXEL_CAPACITY,
            "error": error, "stale": stale, "geometry_error": geometry_error, "diagram": diagram,
            "stored": saved and not stale and summary and summary["plan"] == saved["plan"],
            "draft": record.get("is_draft"), "wall_result": calculate(configuration),
            "wall": configuration, "overview_editable": True,
        }, status_code=status, headers={"Cache-Control": "no-store"})

    def prepare_form(request, inputs):
        values = wall_form_values(inputs)
        try:
            data = WallInput.model_validate(values)
            wall_geometry(data)
        except ValueError:
            return commercial(request, values, error="Controlla dimensioni e risoluzione del LED wall.", status=422)
        key = workspaces.create_draft(request.state.user["id"], data)
        return RedirectResponse(f"/projects/{key}/wiring", status_code=303, headers={"Cache-Control": "no-store"})

    @router.get("/prepare", response_class=HTMLResponse)
    def prepare(request: Request, _: Annotated[str, Depends(authorize)]):
        return prepare_form(request, request.query_params)

    @router.post("/prepare", response_class=HTMLResponse)
    async def prepare_post(request: Request, _: Annotated[str, Depends(authorize)]):
        async with request.form() as form:
            return prepare_form(request, form)

    @router.get("/{project_id}/wiring", response_class=HTMLResponse)
    def wiring(request: Request, project_id: str, token: Annotated[str, Depends(authorize)]):
        return page(request, token, workspaces.get(project_id, request.state.user["id"]))

    @router.post("/{project_id}/wiring", response_class=HTMLResponse)
    async def submit(request: Request, project_id: str, token: Annotated[str, Depends(authorize)]):
        async with request.form() as form:
            if not hmac.compare_digest(str(form.get("token", "")).encode(), token.encode()):
                raise HTTPException(403, "Modulo non valido.")
            values = {key: form.get(key) for key in WiringSettings.model_fields}
            details = {key: str(form.get(key, "")) for key in ProjectDetails.model_fields}
            revision = form.get("revision")
            action = form.get("action")
            updates = {key: form[key] for key in ("power", "px", "py") if form.get(key) not in ("", None)}
            total_power = form.get("wall_power")
            power_source = form.get("power_source")
        owner = request.state.user["id"]
        record = await run_in_threadpool(workspaces.get, project_id, owner)
        if revision != str(record["revision"]):
            raise HTTPException(409, "Il progetto è stato aggiornato. Riaprilo prima di continuare.")
        configuration = WallInput.model_validate(record["configuration"])
        if action == "save_project" and record.get("is_draft"):
            try:
                project = ProjectDetails.model_validate(details)
            except ValueError:
                return page(request, token, {**record, **details}, error="Indica un nome valido per il progetto.", status=422)
            key = await run_in_threadpool(workspaces.publish, project_id, owner, record["revision"], project, configuration)
            return RedirectResponse(f"/projects/{key}/wiring", status_code=303)
        if action == "complete_overview":
            try:
                before = wall_geometry(configuration)
                if total_power not in ("", None) and (power_source == "wall" or "power" not in updates):
                    updates["power"] = float(total_power) / (before[0] * before[1])
                completed = WallInput.model_validate({**configuration.model_dump(), **updates})
                after = wall_geometry(completed)
            except ValueError:
                return page(request, token, record, error="Controlla potenza e pixel nativi. Per la risoluzione indica entrambi i valori.", status=422)
            wiring = record["wiring"]
            plan_is_current = wiring and wiring["geometry"] == before
            if plan_is_current:
                # The cabinet positions are unchanged. Reuse the circuits and recalculate their loads.
                wiring = {**wiring, "geometry": after}
            await run_in_threadpool(workspaces.save_wiring, project_id, owner, record["revision"], wiring,
                                    configuration=completed.model_dump())
            if request.headers.get("X-LED-Overview") == "power":
                watts = completed.power
                circuits = wiring["plan"]["power_segments"] if plan_is_current else []
                return JSONResponse({
                    "revision": record["revision"] + 1,
                    "total": watts * after[0] * after[1] if watts else None,
                    "circuits": {segment["id"]: len(segment["panel_ids"]) * watts if watts else None
                                 for segment in circuits},
                }, headers={"Cache-Control": "no-store"})
            return RedirectResponse(f"/projects/{project_id}/wiring#panoramica", status_code=303)
        if action == "select_controller":
            controller = values["controller"]
            if controller not in CONTROLLERS and controller != "":
                return page(request, token, record, values, error="Scegli una matrice disponibile.", status=422)
            geometry, plan, settings = load_editor(record)
            settings = {**settings, "controller": controller}
            if values["preset"] in PRESETS:
                settings["preset"] = values["preset"]
            limit = values["cabinets_per_line"]
            if limit == "":
                settings["cabinets_per_line"] = ""
            elif isinstance(limit, str) and limit.isascii() and limit.isdecimal() and len(limit) <= 4:
                if 1 <= int(limit) <= MAX_CABINETS:
                    settings["cabinets_per_line"] = int(limit)
            wiring = record["wiring"] or {"geometry": geometry, "plan": plan}
            await run_in_threadpool(workspaces.save_wiring, project_id, owner, record["revision"],
                                    {**wiring, "settings": settings})
            return RedirectResponse(f"/projects/{project_id}/wiring#matrice", status_code=303)
        if action not in {"preview", "save"}:
            raise HTTPException(422, "Azione sconosciuta.")
        try:
            settings = WiringSettings.model_validate(values)
        except ValueError:
            return page(request, token, record, values, error="Controlla controller, percorso e cabinet per linea.", status=422)
        try:
            geometry = wall_geometry(configuration)
            summary = build_wiring(geometry, settings)
        except ValueError as exc:
            return page(request, token, record, values, error=str(exc), status=422)
        if action == "preview" and not record.get("is_draft"):
            return page(request, token, record, values, summary)
        await run_in_threadpool(workspaces.save_wiring, project_id, owner, record["revision"], {
            "settings": settings.model_dump(), "geometry": geometry, "plan": summary["plan"],
        })
        return RedirectResponse(f"/projects/{project_id}/wiring#riepilogo", status_code=303)

    return router
