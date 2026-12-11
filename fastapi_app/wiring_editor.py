import hmac
from copy import deepcopy
from typing import Annotated, Literal
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from starlette.concurrency import run_in_threadpool

from wiring_plan import (
    ETHERNET_PORT_PIXEL_CAPACITY,
    next_network_segment_id,
    next_power_segment_id,
    order_network_panels,
    validate_wiring_plan,
)

from .free_wiring import free_drawing_data
from .project_wiring import CONTROLLERS, PRESETS, diagram_data, diagram_preview, layout_for, load_editor, network_colors
from .wiring_report import build_wiring_report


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
        if remove:
            plan["routes"] = [
                {**route, "segment_id": route["id"]}
                if route["kind"] == "network" and route.get("segment_id") == segment_id else route
                for route in plan["routes"]
            ]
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
        limit = fields.get("limit_watts", current.get("limit_watts", "") if current else "")
        if limit != "":
            try:
                segment["limit_watts"] = float(limit)
            except ValueError as exc:
                raise ValueError("Inserisci un limite della linea valido in W.") from exc
    feed_path(plan, layout, kind, segment, fields)
    segments.append(segment)
    return validate_wiring_plan(plan)


def editor_router(workspaces, authorize, templates, require_pdf):
    router = APIRouter(prefix="/projects")
    private = {"Cache-Control": "no-store"}

    def editor(request, token, record, kind, segment_id=None, values=None, error=None, status=200, applied=False, removed=False):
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
                "controller": settings.get("controller", plan["matrix_model"] or ""),
                "preset": current["preset"] if current else "manual",
                "entry": current["entry_panel_id"] if current else "",
                "panels": " ".join(current["panel_ids"]) if current else "",
                "source": current.get("source_point_id", "") if current else "",
            }
            if kind == "power":
                limit = current.get("limit_watts") if current else None
                if limit is None and geometry[6] and settings.get("cabinets_per_line"):
                    limit = geometry[6] * settings["cabinets_per_line"]
                values["limit_watts"] = limit if limit is not None else ""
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
        segment_index = next((index for index, segment in enumerate(segments)
                              if segment["id"] == segment_id), len(segments))
        return templates.TemplateResponse(request, "wiring_editor.html", {
            "project": record, "token": token, "kind": kind, "segment_id": segment_id,
            "applied": applied and record.get("is_draft") and current is not None,
            "removed": removed and current is None,
            "free_drawing": free_drawing_data(geometry, plan, data, kind),
            "segments": segments, "values": values, "controllers": CONTROLLERS,
            "sources": [point for point in plan["points"] if point["kind"] == "power"],
            "presets": PRESETS, "error": error, "columns": geometry[0], "rows": geometry[1],
            "panels": data["panels"], "occupied": occupied, "diagram": diagram_preview(geometry, data),
            "network_colors": network_colors(segment_index),
            "cabinet_pixels": geometry[4] * geometry[5], "ethernet_capacity": ETHERNET_PORT_PIXEL_CAPACITY,
            "cabinet_watts": geometry[6],
        }, status_code=status, headers=private)

    @router.get("/{project_id}/wiring/edit", response_class=HTMLResponse)
    def edit(request: Request, project_id: str, kind: Literal["network", "power"],
             token: Annotated[str, Depends(authorize)], segment: str | None = None, applied: bool = False, removed: bool = False):
        record = workspaces.get(project_id, request.state.user["id"])
        return editor(request, token, record, kind, segment, applied=applied, removed=removed)

    @router.post("/{project_id}/wiring/edit", response_class=HTMLResponse)
    async def save(request: Request, project_id: str, kind: Literal["network", "power"],
                   token: Annotated[str, Depends(authorize)], segment: str | None = None):
        async with request.form() as form:
            revision = form.get("revision")
            if not hmac.compare_digest(str(form.get("token", "")).encode(), token.encode()):
                raise HTTPException(403, "Modulo non valido.")
            values = {key: str(form.get(key, "")) for key in
                      ("panels", "entry", "preset", "controller", "main", "backup", "source", "source_x", "source_y", "waypoints")}
            if "limit_watts" in form:
                values["limit_watts"] = str(form["limit_watts"]).strip()
            remove = form.get("action") == "remove"
        owner = request.state.user["id"]
        record = await run_in_threadpool(workspaces.get, project_id, owner)
        if revision != str(record["revision"]):
            raise HTTPException(409, "Il progetto è stato aggiornato. Riaprilo prima di continuare.")
        try:
            geometry, plan, settings = load_editor(record)
            plan = edit_segment(plan, layout_for(geometry), kind, segment, values, remove=remove)
        except ValueError as exc:
            return editor(request, token, record, kind, segment, values, str(exc), 422)
        if kind == "network" and not remove and plan["matrix_model"]:
            settings = {**settings, "controller": plan["matrix_model"]}
        await run_in_threadpool(workspaces.save_wiring, project_id, owner, record["revision"], {
            "settings": settings, "geometry": geometry, "plan": plan,
        })
        if remove:
            query = urlencode({"kind": kind, "removed": 1})
            return RedirectResponse(f"/projects/{project_id}/wiring/edit?{query}#schema-led-wall",
                                    status_code=303, headers=private)
        if record.get("is_draft"):
            saved_segment = plan[f"{kind}_segments"][-1]["id"]
            query = urlencode({"kind": kind, "segment": saved_segment, "applied": 1})
            return RedirectResponse(f"/projects/{project_id}/wiring/edit?{query}#schema-led-wall",
                                    status_code=303, headers=private)
        tab = "rete" if kind == "network" else "potenza"
        return RedirectResponse(f"/projects/{project_id}/wiring#{tab}", status_code=303)

    @router.get("/{project_id}/wiring/pdf")
    def pdf(request: Request, project_id: str, _: Annotated[str, Depends(require_pdf)]):
        record = workspaces.get(project_id, request.state.user["id"])
        try:
            geometry, plan, _ = load_editor(record)
        except ValueError:
            content = build_wiring_report(record, None, None)
        else:
            content = build_wiring_report(record, geometry, plan)
        return Response(content, media_type="application/pdf", headers={
            **private, "Content-Disposition": f'attachment; filename="cablaggio-progetto-{project_id}.pdf"',
        })

    return router
