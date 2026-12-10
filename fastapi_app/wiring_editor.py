import hmac
from copy import deepcopy
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from starlette.concurrency import run_in_threadpool

from wiring_pdf import build_wiring_pdf
from wiring_plan import (
    empty_wiring_plan,
    next_network_segment_id,
    next_power_segment_id,
    order_network_panels,
    validate_wiring_plan,
)

from .calculator import WallInput
from .project_wiring import CONTROLLERS, PRESETS, find_project, layout_for, wall_geometry


def load_editor(record):
    geometry = wall_geometry(WallInput.model_validate(record["configuration"]))
    saved = record["wiring"]
    if saved and saved["geometry"] == geometry:
        return geometry, saved["plan"], saved["settings"]
    settings = saved["settings"] if saved else {"preset": "horizontal_snake_up", "cabinets_per_line": ""}
    return geometry, empty_wiring_plan(), settings


def coordinate_pair(x, y):
    if not x and not y:
        return None
    if not x or not y:
        raise ValueError("Indica entrambe le coordinate del punto.")
    try:
        return {"x": float(x.replace(",", ".")) / 100, "y": float(y.replace(",", ".")) / 100}
    except ValueError as exc:
        raise ValueError("Inserisci coordinate numeriche.") from exc


def feed_path(plan, layout, kind, segment, fields):
    segment_id = segment["id"]
    route_id = f"tratta-{kind}-{segment_id}"
    start_id, end_id = f"{route_id}-inizio", f"{route_id}-fine"
    path_lines = fields.get("waypoints", "").splitlines()
    if len(path_lines) > 40:
        raise ValueError("Puoi inserire fino a 40 tappe per circuito.")
    waypoints = []
    for line in path_lines:
        if line.strip():
            x, separator, y = line.partition(";")
            if not separator:
                raise ValueError("Inserisci le tappe nel formato X; Y, una per riga.")
            point = coordinate_pair(x.strip(), y.strip())
            if point is None:
                raise ValueError("Inserisci entrambe le coordinate per ogni tappa.")
            waypoints.append(point)
    if kind == "network":
        start = coordinate_pair(fields.get("source_x", "").strip(), fields.get("source_y", "").strip())
        if start is None:
            if waypoints:
                raise ValueError("Indica il punto di partenza della tratta di rete.")
            return
        plan["points"].append({"id": start_id, "kind": kind, **start})
    elif waypoints:
        start_id = segment["source_point_id"]
    else:
        return

    cabinet = next(panel for panel in layout if panel["id"] == segment["entry_panel_id"])
    columns = max(panel["column"] for panel in layout)
    rows = max(panel["row"] for panel in layout)
    plan["points"].append({"id": end_id, "kind": kind,
                           "x": (cabinet["column"] - 0.5) / columns, "y": (cabinet["row"] - 0.5) / rows})
    route = {"id": route_id, "kind": kind, "start_point_id": start_id,
             "end_point_id": end_id, "waypoints": waypoints}
    if kind == "network":
        route["segment_id"] = segment_id
    plan["routes"].append(route)


def edit_segment(plan, layout, kind, segment_id, fields, *, remove=False):
    plan = deepcopy(plan)
    segments = plan[f"{kind}_segments"]
    current = next((segment for segment in segments if segment["id"] == segment_id), None)
    if segment_id and current is None:
        raise ValueError("Il circuito selezionato non esiste.")
    if remove and current is None:
        raise ValueError("Seleziona un circuito da rimuovere.")
    if current:
        segments.remove(current)
        route_id = f"tratta-{kind}-{segment_id}"
        generated_points = {f"{route_id}-inizio", f"{route_id}-fine"}
        plan["routes"] = [route for route in plan["routes"] if route["id"] != route_id]
        plan["points"] = [point for point in plan["points"] if point["id"] not in generated_points]

    if kind == "network":
        plan["port_assignments"] = [assignment for assignment in plan["port_assignments"]
                                    if assignment["segment_id"] != segment_id]
        plan["routes"] = [route for route in plan["routes"] if route.get("segment_id") != segment_id]
        plan["panel_segments"] = {panel: segment for panel, segment in plan["panel_segments"].items()
                                  if segment != segment_id}
    if remove:
        return validate_wiring_plan(plan)

    selected = fields.get("panels", "").replace(",", " ").upper().split()
    if not selected:
        raise ValueError("Seleziona almeno un cabinet.")
    entry = fields.get("entry", "").strip().upper() or selected[0]
    preset = fields.get("preset", "manual")
    ordered = order_network_panels(layout, selected, preset, entry)
    if kind == "network":
        segment_id = segment_id or next_network_segment_id(segments)
        controller = fields.get("controller")
        if controller not in CONTROLLERS:
            raise ValueError("Seleziona un controller.")
        plan["matrix_model"] = controller
        for role, key in (("M", "main"), ("B", "backup")):
            choice = fields.get(key, "")
            if choice:
                port_type, separator, number = choice.partition(":")
                if not separator or not number.isascii() or not number.isdecimal() or len(number) > 3:
                    raise ValueError("Porta del controller non valida.")
                plan["port_assignments"].append({
                    "port_type": port_type, "port": int(number), "role": role, "segment_id": segment_id,
                })
        segment = {"id": segment_id, "preset": preset, "entry_panel_id": entry, "panel_ids": ordered}
    else:
        segment_id = segment_id or next_power_segment_id(segments)
        source_id = fields.get("source", "")
        if source_id:
            if not any(point["kind"] == "power" and point["id"] == source_id for point in plan["points"]):
                raise ValueError("Seleziona un punto corrente esistente.")
        else:
            cabinet = next(panel for panel in layout if panel["id"] == entry)
            columns = max(panel["column"] for panel in layout)
            rows = max(panel["row"] for panel in layout)
            position = coordinate_pair(fields.get("source_x", "").strip(), fields.get("source_y", "").strip())
            if position is None:
                position = {"x": (cabinet["column"] - 0.5) / columns, "y": (cabinet["row"] - 0.5) / rows}
            source_id = f"ingresso-{segment_id}"
            taken = {point["id"] for point in plan["points"]}
            original_id = source_id
            suffix = 2
            while source_id in taken:
                source_id = f"{original_id}-{suffix}"
                suffix += 1
            plan["points"].append({"id": source_id, "kind": "power", **position})
        segment = {"id": segment_id, "preset": preset, "entry_panel_id": entry, "panel_ids": ordered,
                   "source_point_id": source_id}
    feed_path(plan, layout, kind, segment, fields)
    segments.append(segment)
    return validate_wiring_plan(plan)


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


def editor_router(store, authorize, templates):
    router = APIRouter(prefix="/projects")
    private = {"Cache-Control": "no-store"}

    def editor(request, token, record, kind, segment_id=None, values=None, error=None, status=200):
        try:
            geometry, plan, settings = load_editor(record)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        segments = plan[f"{kind}_segments"]
        current = next((segment for segment in segments if segment["id"] == segment_id), None)
        if segment_id and current is None:
            raise HTTPException(404, "Circuito non trovato.")
        if values is None:
            values = {
                "controller": plan["matrix_model"] or settings.get("controller", ""),
                "preset": current["preset"] if current else "manual",
                "entry": current["entry_panel_id"] if current else "",
                "panels": " ".join(current["panel_ids"]) if current else "",
                "source": current.get("source_point_id", "") if current else "",
            }
            saved_feed = next((route for route in plan["routes"]
                               if route["id"] == f"tratta-{kind}-{segment_id}"), None)
            if saved_feed:
                values["waypoints"] = "\n".join(f"{point['x'] * 100:g}; {point['y'] * 100:g}"
                                                  for point in saved_feed["waypoints"])
                if kind == "network":
                    start = next(point for point in plan["points"] if point["id"] == saved_feed["start_point_id"])
                    values.update(source_x=f"{start['x'] * 100:g}", source_y=f"{start['y'] * 100:g}")
            for assignment in plan["port_assignments"]:
                if assignment["segment_id"] == segment_id:
                    values["main" if assignment["role"] == "M" else "backup"] = (
                        f"{assignment['port_type']}:{assignment['port']}"
                    )
        data = diagram_data(geometry, plan)
        occupied = {panel for segment in segments if segment["id"] != segment_id for panel in segment["panel_ids"]}
        if kind == "power":
            paths = data["power_paths"]
        else:
            paths = data["network_paths"]
        return templates.TemplateResponse(request, "wiring_editor.html", {
            "project": record, "token": token, "kind": kind, "segment_id": segment_id,
            "segments": segments, "values": values, "controllers": CONTROLLERS,
            "sources": [point for point in plan["points"] if point["kind"] == "power"],
            "presets": PRESETS, "error": error, "columns": geometry[0], "rows": geometry[1],
            "panels": data["panels"], "occupied": occupied, "paths": paths,
        }, status_code=status, headers=private)

    @router.get("/{project_id}/wiring/edit", response_class=HTMLResponse)
    def edit(request: Request, project_id: int, kind: Literal["network", "power"],
             token: Annotated[str, Depends(authorize)], segment: str | None = None):
        return editor(request, token, find_project(store, project_id), kind, segment)

    @router.post("/{project_id}/wiring/edit", response_class=HTMLResponse)
    async def save(request: Request, project_id: int, kind: Literal["network", "power"],
                   token: Annotated[str, Depends(authorize)], segment: str | None = None):
        async with request.form() as form:
            revision = form.get("revision")
            if not hmac.compare_digest(str(form.get("token", "")).encode(), token.encode()):
                raise HTTPException(403, "Modulo non valido.")
            values = {key: str(form.get(key, "")) for key in
                      ("panels", "entry", "preset", "controller", "main", "backup", "source", "source_x", "source_y", "waypoints")}
            remove = form.get("action") == "remove"
        record = await run_in_threadpool(find_project, store, project_id)
        if revision != str(record["revision"]):
            raise HTTPException(409, "Il progetto è stato aggiornato. Riaprilo prima di continuare.")
        try:
            geometry, plan, settings = load_editor(record)
            plan = edit_segment(plan, layout_for(geometry), kind, segment, values, remove=remove)
        except ValueError as exc:
            return editor(request, token, record, kind, segment, values, str(exc), 422)
        if plan["matrix_model"]:
            settings = {**settings, "controller": plan["matrix_model"]}
        await run_in_threadpool(store.save_wiring, project_id, record["revision"], {
            "settings": settings, "geometry": geometry, "plan": plan,
        })
        return RedirectResponse(f"/projects/{project_id}/wiring", status_code=303)

    @router.get("/{project_id}/wiring/pdf")
    def pdf(project_id: int, _: Annotated[str, Depends(authorize)]):
        record = find_project(store, project_id)
        try:
            geometry, plan, _ = load_editor(record)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        if not (plan["network_segments"] or plan["power_segments"]):
            raise HTTPException(404, "Salva uno schema aggiornato prima di esportarlo.")
        content = build_wiring_pdf(diagram_data(geometry, plan), title=f"Cablaggio · {record['name']}")
        return Response(content, media_type="application/pdf", headers={
            **private, "Content-Disposition": f'attachment; filename="cablaggio-progetto-{project_id}.pdf"',
        })

    return router
