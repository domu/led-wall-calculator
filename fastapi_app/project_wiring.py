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
    NETWORK_ROUTE_PRESETS,
    empty_wiring_plan,
    order_network_panels,
    validate_wiring_plan,
)

from .calculator import WallInput, calculate


CONTROLLERS = {item["model"]: item for item in novastar_products if item["ethernet_ports"]}
PRESETS = {key: value["label"] for key, value in NETWORK_ROUTE_PRESETS.items() if key != "manual"}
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


def build_wiring(geometry, settings):
    nx, ny, width, height, px, py, watts = geometry
    layout = build_panel_layout(nx, ny, width, height, px, py, watts or None)
    order = order_network_panels(layout, [panel["id"] for panel in layout], settings.preset)
    controller = CONTROLLERS[settings.controller]
    positions = {panel["id"]: {"x": (panel["column"] - 0.5) / nx, "y": (panel["row"] - 0.5) / ny}
                 for panel in layout}
    network_limit = ETHERNET_PORT_PIXEL_CAPACITY // (px * py)
    plan = empty_wiring_plan()
    plan["matrix_model"] = settings.controller
    warnings = []
    network_groups = []
    if network_limit:
        for index, start in enumerate(range(0, len(order), network_limit), 1):
            segment = f"S{index}"
            ids = order[start:start + network_limit]
            plan["network_segments"].append({"id": segment, "preset": settings.preset, "panel_ids": ids})
            port = index if index <= controller["ethernet_ports"] else None
            if port is not None:
                plan["port_assignments"].append({"port": port, "role": "M", "segment_id": segment})
            network_groups.append({"id": segment, "port": port, "panels": ids, "pixels": len(ids) * px * py})
        if len(network_groups) > controller["ethernet_ports"]:
            warnings.append("Alcuni segmenti non hanno una porta Ethernet disponibile.")
    else:
        warnings.append("Un solo cabinet supera il limite indicativo di pixel per porta Ethernet.")
    if nx * px > controller["max_resolution_width"] or ny * py > controller["max_resolution_height"]:
        warnings.append("La risoluzione supera le dimensioni massime dichiarate per il controller.")
    if len(order) * px * py > controller["total_pixels"]:
        warnings.append("Il totale dei pixel supera la capacità dichiarata del controller.")

    power_groups = []
    for index, start in enumerate(range(0, len(order), settings.cabinets_per_line), 1):
        ids = order[start:start + settings.cabinets_per_line]
        line = f"AC{index}"
        point = f"ingresso-{line}"
        plan["points"].append({"id": point, "kind": "power", **positions[ids[0]]})
        plan["power_segments"].append({
            "id": line, "source_point_id": point, "preset": settings.preset, "panel_ids": ids,
        })
        power_groups.append({"id": line, "panels": ids, "watts": len(ids) * watts if watts else None})
    if not watts:
        warnings.append("Imposta la potenza massima per cabinet nel progetto per stimare il carico delle linee.")
    plan = validate_wiring_plan(plan)
    return {
        "plan": plan, "network": network_groups, "power": power_groups,
        "warnings": warnings, "nx": nx, "ny": ny,
        "total_watts": nx * ny * watts if watts else None,
    }


def wiring_router(store, authorize, templates):
    router = APIRouter(prefix="/projects")

    def get_record(project_id):
        record = store.get(project_id)
        if record is None:
            raise HTTPException(404, "Progetto non trovato.")
        return record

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
                summary = build_wiring(geometry, WiringSettings.model_validate(values))
        return templates.TemplateResponse(request, "wiring.html", {
            "project": record, "token": token, "values": values, "summary": summary,
            "controllers": CONTROLLERS, "presets": PRESETS, "capacity": ETHERNET_PORT_PIXEL_CAPACITY,
            "error": error, "stale": stale, "geometry_error": geometry_error,
        }, status_code=status, headers={"Cache-Control": "no-store"})

    @router.get("/{project_id}/wiring", response_class=HTMLResponse)
    def wiring(request: Request, project_id: int, token: Annotated[str, Depends(authorize)]):
        return page(request, token, get_record(project_id))

    @router.post("/{project_id}/wiring", response_class=HTMLResponse)
    async def submit(request: Request, project_id: int, token: Annotated[str, Depends(authorize)]):

        async with request.form() as form:
            if not hmac.compare_digest(str(form.get("token", "")).encode(), token.encode()):
                raise HTTPException(403, "Modulo non valido.")
            values = {key: form.get(key) for key in WiringSettings.model_fields}
            revision = form.get("revision")
            save = form.get("action") == "save"
        record = await run_in_threadpool(get_record, project_id)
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
