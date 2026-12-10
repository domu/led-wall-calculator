import math
from collections.abc import Callable
from typing import Any

from novastar_catalog import novastar_products


_WIRING_KINDS = {"power", "network"}
_COORDINATE_MIN = -0.1
_COORDINATE_MAX = 1.1
ETHERNET_PORT_PIXEL_CAPACITY = 650_000


def _order_horizontal_straight(
    panels_by_id: dict[str, dict[str, Any]],
    panel_ids: list[str],
) -> list[str]:
    return sorted(
        panel_ids,
        key=lambda panel_id: (
            panels_by_id[panel_id]["row"],
            panels_by_id[panel_id]["column"],
        ),
    )


def _order_vertical_straight(
    panels_by_id: dict[str, dict[str, Any]],
    panel_ids: list[str],
) -> list[str]:
    return sorted(
        panel_ids,
        key=lambda panel_id: (
            panels_by_id[panel_id]["column"],
            panels_by_id[panel_id]["row"],
        ),
    )


def _order_horizontal_snake_up(
    panels_by_id: dict[str, dict[str, Any]],
    panel_ids: list[str],
) -> list[str]:
    rows = sorted(
        {panels_by_id[panel_id]["row"] for panel_id in panel_ids},
        reverse=True,
    )
    ordered = []
    for row_index, row in enumerate(rows):
        row_panels = [
            panel_id
            for panel_id in panel_ids
            if panels_by_id[panel_id]["row"] == row
        ]
        row_panels.sort(
            key=lambda panel_id: panels_by_id[panel_id]["column"],
            reverse=bool(row_index % 2),
        )
        ordered.extend(row_panels)
    return ordered


def _start_at_panel(panel_ids: list[str], entry_panel_id: str) -> list[str]:
    if entry_panel_id not in panel_ids:
        raise ValueError("Il pannello di ingresso deve appartenere al segmento.")
    entry_index = panel_ids.index(entry_panel_id)
    return panel_ids[entry_index:] + panel_ids[:entry_index]


def order_selected_panels(
    panel_ids: list[str],
    entry_panel_id: str,
) -> list[str]:
    if len(panel_ids) != len(set(panel_ids)):
        raise ValueError("Un pannello non può comparire più di una volta nel segmento.")
    return _start_at_panel(panel_ids, entry_panel_id)


def _order_vertical_snake(panels_by_id, panel_ids):
    columns = sorted({panels_by_id[p]["column"] for p in panel_ids})
    return [p for i, col in enumerate(columns)
            for p in sorted((p for p in panel_ids if panels_by_id[p]["column"] == col),
                            key=lambda p: panels_by_id[p]["row"], reverse=bool(i % 2))]


NETWORK_ROUTE_PRESETS = {
    "manual": {"label": "Manuale", "order": lambda panels, ids: list(ids)},
    "vertical_snake": {"label": "S verticale", "order": _order_vertical_snake},
    "horizontal_straight": {
        "label": "Lineare orizzontale",
        "order": _order_horizontal_straight,
    },
    "vertical_straight": {
        "label": "Lineare verticale",
        "order": _order_vertical_straight,
    },
    "horizontal_snake_up": {
        "label": "S orizzontale",
        "order": _order_horizontal_snake_up,
    },
}


def empty_wiring_plan() -> dict[str, Any]:
    return {
        "points": [],
        "routes": [],
        "panel_segments": {},
        "matrix_model": None,
        "port_assignments": [],
        "network_segments": [],
        "power_segments": [],
    }


def next_network_segment_id(network_segments: list[dict[str, Any]]) -> str:
    used_ids = {
        segment["id"].strip().casefold()
        for segment in network_segments
        if isinstance(segment, dict)
        and isinstance(segment.get("id"), str)
    }
    suffix = 1
    while f"s{suffix}" in used_ids:
        suffix += 1
    return f"S{suffix}"


def next_power_segment_id(power_segments: list[dict[str, Any]]) -> str:
    used_ids = {
        segment["id"].strip().casefold()
        for segment in power_segments
        if isinstance(segment, dict)
        and isinstance(segment.get("id"), str)
    }
    suffix = 1
    while f"ac{suffix}" in used_ids:
        suffix += 1
    return f"AC{suffix}"


def calculate_ethernet_port_usage(
    panel_layout: list[dict[str, Any]],
    network_segments: list[dict[str, Any]],
    port_assignments: list[dict[str, Any]],
    ethernet_port_count: int,
) -> list[dict[str, Any]]:
    panel_pixels = {
        str(panel["id"]): int(panel["pixel_count"])
        for panel in panel_layout
    }
    pixels_by_segment = {
        segment["id"]: sum(
            panel_pixels.get(panel_id, 0) for panel_id in segment["panel_ids"]
        )
        for segment in network_segments
    }
    assignments_by_port = {
        assignment["port"]: assignment
        for assignment in port_assignments
        if assignment.get("port_type", "ethernet") == "ethernet"
    }
    usage = []
    for port in range(1, ethernet_port_count + 1):
        assignment = assignments_by_port.get(port)
        pixel_count = (
            pixels_by_segment.get(assignment["segment_id"], 0)
            if assignment
            else 0
        )
        usage.append(
            {
                "port": port,
                "role": assignment["role"] if assignment else None,
                "segment_id": assignment["segment_id"] if assignment else None,
                "pixel_count": pixel_count,
                "remaining_pixels": ETHERNET_PORT_PIXEL_CAPACITY - pixel_count,
                "utilization_percent": (
                    pixel_count / ETHERNET_PORT_PIXEL_CAPACITY * 100
                ),
            }
        )
    return usage


def order_network_panels(
    panel_layout: list[dict[str, Any]],
    panel_ids: list[str],
    preset: str,
    entry_panel_id: str | None = None,
) -> list[str]:
    preset_definition = NETWORK_ROUTE_PRESETS.get(preset)
    if preset_definition is None:
        raise ValueError(f"Preset di rete sconosciuto: {preset}.")
    if len(panel_ids) != len(set(panel_ids)):
        raise ValueError("Un pannello non può comparire più di una volta nel segmento.")

    panels_by_id = {str(panel["id"]): panel for panel in panel_layout}
    missing_panels = [panel_id for panel_id in panel_ids if panel_id not in panels_by_id]
    if missing_panels:
        raise ValueError("Il segmento contiene pannelli non presenti nel layout.")

    orderer: Callable[[dict[str, dict[str, Any]], list[str]], list[str]] = (
        preset_definition["order"]
    )
    ordered_panel_ids = orderer(panels_by_id, panel_ids)
    return (
        ordered_panel_ids
        if entry_panel_id is None
        else _start_at_panel(ordered_panel_ids, entry_panel_id)
    )


def panel_center_path(
    panel_layout: list[dict[str, Any]],
    panel_ids: list[str],
) -> list[dict[str, float]]:
    if not panel_ids:
        return []
    panels_by_id = {str(panel["id"]): panel for panel in panel_layout}
    missing_panels = [panel_id for panel_id in panel_ids if panel_id not in panels_by_id]
    if missing_panels:
        raise ValueError("Il percorso contiene pannelli non presenti nel layout.")
    columns = max(panel["column"] for panel in panel_layout)
    rows = max(panel["row"] for panel in panel_layout)
    return [
        {
            "x": (panels_by_id[panel_id]["column"] - 0.5) / columns,
            "y": (panels_by_id[panel_id]["row"] - 0.5) / rows,
        }
        for panel_id in panel_ids
    ]


def power_segment_path(
    panel_layout: list[dict[str, Any]],
    panel_ids: list[str],
    source_point: dict[str, Any],
) -> list[dict[str, float]]:
    panel_path = panel_center_path(panel_layout, panel_ids)
    source_coordinates = {
        "x": float(source_point["x"]),
        "y": float(source_point["y"]),
    }
    if panel_path and source_coordinates == panel_path[0]:
        return panel_path
    return [source_coordinates, *panel_path]


def _validate_coordinate(value: Any, label: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not _COORDINATE_MIN <= value <= _COORDINATE_MAX
    ):
        raise ValueError(
            f"La coordinata '{label}' deve essere compresa tra "
            f"{_COORDINATE_MIN} e {_COORDINATE_MAX}."
        )
    return float(value)


def validate_wiring_plan(plan: Any) -> dict[str, Any]:
    if plan is None:
        return empty_wiring_plan()
    if not isinstance(plan, dict):
        raise ValueError("Il cablaggio del progetto deve essere un oggetto.")

    raw_points = plan.get("points", [])
    raw_routes = plan.get("routes", [])
    raw_panel_segments = plan.get("panel_segments", {})
    raw_port_assignments = plan.get("port_assignments", [])
    raw_network_segments = plan.get("network_segments", [])
    raw_power_segments = plan.get("power_segments", [])
    if not isinstance(raw_points, list) or not isinstance(raw_routes, list):
        raise ValueError("Punti e percorsi del cablaggio devono essere liste.")
    if not isinstance(raw_panel_segments, dict):
        raise ValueError("I segmenti dei pannelli devono essere un oggetto.")
    if not isinstance(raw_port_assignments, list) or not isinstance(
        raw_network_segments, list
    ):
        raise ValueError("Porte e segmenti di rete devono essere liste.")
    if not isinstance(raw_power_segments, list):
        raise ValueError("I segmenti di alimentazione devono essere una lista.")

    points = []
    point_by_id = {}
    for point in raw_points:
        if not isinstance(point, dict):
            raise ValueError("Ogni punto di collegamento deve essere un oggetto.")
        point_id = point.get("id")
        kind = point.get("kind")
        if not isinstance(point_id, str) or not point_id.strip():
            raise ValueError("Ogni punto di collegamento deve avere un ID.")
        point_id = point_id.strip()
        if point_id in point_by_id:
            raise ValueError(f"L'ID punto '{point_id}' è duplicato.")
        if not isinstance(kind, str) or kind not in _WIRING_KINDS:
            raise ValueError("Il tipo punto deve essere 'power' oppure 'network'.")
        normalized_point = {
            "id": point_id,
            "kind": kind,
            "x": _validate_coordinate(point.get("x"), "x"),
            "y": _validate_coordinate(point.get("y"), "y"),
        }
        points.append(normalized_point)
        point_by_id[normalized_point["id"]] = normalized_point

    routes = []
    route_ids = set()
    for route in raw_routes:
        if not isinstance(route, dict):
            raise ValueError("Ogni percorso cavo deve essere un oggetto.")
        route_id = route.get("id")
        kind = route.get("kind")
        start_point_id = route.get("start_point_id")
        end_point_id = route.get("end_point_id")
        if not isinstance(route_id, str) or not route_id.strip():
            raise ValueError("Ogni percorso cavo deve avere un ID.")
        route_id = route_id.strip()
        if route_id in route_ids:
            raise ValueError(f"L'ID percorso '{route_id}' è duplicato.")
        if not isinstance(kind, str) or kind not in _WIRING_KINDS:
            raise ValueError("Il tipo percorso deve essere 'power' oppure 'network'.")
        if (
            not isinstance(start_point_id, str)
            or not isinstance(end_point_id, str)
            or start_point_id == end_point_id
        ):
            raise ValueError("Il percorso deve collegare due punti distinti.")
        start_point_id = start_point_id.strip()
        end_point_id = end_point_id.strip()
        if start_point_id == end_point_id:
            raise ValueError("Il percorso deve collegare due punti distinti.")
        start_point = point_by_id.get(start_point_id)
        end_point = point_by_id.get(end_point_id)
        if start_point is None or end_point is None:
            raise ValueError("Il percorso fa riferimento a un punto inesistente.")
        if start_point["kind"] != kind or end_point["kind"] != kind:
            raise ValueError("I punti iniziale e finale devono essere dello stesso tipo del cavo.")

        raw_waypoints = route.get("waypoints", [])
        if not isinstance(raw_waypoints, list):
            raise ValueError("Le tappe del percorso devono essere una lista.")
        waypoints = []
        for waypoint in raw_waypoints:
            if not isinstance(waypoint, dict):
                raise ValueError("Ogni tappa del percorso deve essere un oggetto.")
            waypoints.append(
                {
                    "x": _validate_coordinate(waypoint.get("x"), "x"),
                    "y": _validate_coordinate(waypoint.get("y"), "y"),
                }
            )

        normalized_route = {
            "id": route_id,
            "kind": kind,
            "start_point_id": start_point_id,
            "end_point_id": end_point_id,
            "waypoints": waypoints,
        }
        if kind == "network":
            segment_id = route.get("segment_id")
            if not isinstance(segment_id, str) or not segment_id.strip():
                raise ValueError("Ogni percorso di rete deve avere un ID segmento.")
            normalized_route["segment_id"] = segment_id.strip()
        routes.append(normalized_route)
        route_ids.add(route_id)

    panel_segments = {}
    for panel_id, segment_id in raw_panel_segments.items():
        if (
            not isinstance(panel_id, str)
            or not panel_id.strip()
            or not isinstance(segment_id, str)
            or not segment_id.strip()
        ):
            raise ValueError("Pannello e segmento devono avere un ID non vuoto.")
        panel_segments[panel_id.strip()] = segment_id.strip()

    matrix_model = plan.get("matrix_model")
    if matrix_model is not None and (
        not isinstance(matrix_model, str)
        or matrix_model not in {product["model"] for product in novastar_products}
    ):
        raise ValueError("La matrice selezionata non è presente nel catalogo MCTRL.")

    port_assignments = []
    seen_ports = set()
    seen_segment_roles = set()
    port_count_by_model = {
        product["model"]: {
            "ethernet": product["ethernet_ports"],
            "optical": product["optical_ports"],
        }
        for product in novastar_products
    }
    for assignment in raw_port_assignments:
        if not isinstance(assignment, dict):
            raise ValueError("Ogni configurazione porta deve essere un oggetto.")
        port = assignment.get("port")
        port_type = assignment.get("port_type", "ethernet")
        role = assignment.get("role")
        segment_id = assignment.get("segment_id")
        if isinstance(port, bool) or not isinstance(port, int) or port <= 0:
            raise ValueError("Il numero porta deve essere un intero positivo.")
        if not isinstance(port_type, str) or port_type not in {"ethernet", "optical"}:
            raise ValueError("Il tipo porta deve essere ethernet oppure optical.")
        if not isinstance(role, str) or role not in {"M", "B"}:
            raise ValueError("Il ruolo della porta deve essere M (Main) oppure B (Backup).")
        if not isinstance(segment_id, str) or not segment_id.strip():
            raise ValueError("Ogni porta configurata deve avere un ID segmento.")
        port_key = (port_type, port)
        if port_key in seen_ports:
            raise ValueError(f"La porta {port_type} {port} è assegnata più di una volta.")
        segment_role = (segment_id.strip().casefold(), role)
        if segment_role in seen_segment_roles:
            raise ValueError(
                f"Il segmento '{segment_id.strip()}' ha più di una porta {role}."
            )
        if matrix_model is None:
            raise ValueError("Seleziona una matrice MCTRL prima di assegnare le porte.")
        if port > port_count_by_model[matrix_model][port_type]:
            raise ValueError(
                f"La porta {port_type} {port} non è disponibile sulla {matrix_model}."
            )
        seen_ports.add(port_key)
        seen_segment_roles.add(segment_role)
        port_assignments.append(
            {
                "port_type": port_type,
                "port": port,
                "role": role,
                "segment_id": segment_id.strip(),
            }
        )

    network_segments = []
    segment_ids = set()
    assigned_panel_ids = {}
    for segment in raw_network_segments:
        if not isinstance(segment, dict):
            raise ValueError("Ogni segmento di rete deve essere un oggetto.")
        segment_id = segment.get("id")
        preset = segment.get("preset")
        panel_ids = segment.get("panel_ids")
        if not isinstance(segment_id, str) or not segment_id.strip():
            raise ValueError("Ogni segmento di rete deve avere un ID.")
        segment_id = segment_id.strip()
        if segment_id.casefold() in segment_ids:
            raise ValueError(f"L'ID segmento '{segment_id}' è duplicato.")
        if not isinstance(preset, str) or preset not in NETWORK_ROUTE_PRESETS:
            raise ValueError("Il preset del segmento di rete non è valido.")
        if (
            not isinstance(panel_ids, list)
            or not panel_ids
            or any(not isinstance(panel_id, str) or not panel_id.strip() for panel_id in panel_ids)
        ):
            raise ValueError("Ogni segmento deve contenere almeno un ID pannello.")
        normalized_panel_ids = [panel_id.strip() for panel_id in panel_ids]
        if len(normalized_panel_ids) != len(set(normalized_panel_ids)):
            raise ValueError("Un pannello non può comparire più di una volta nel segmento.")
        for panel_id in normalized_panel_ids:
            panel_key = panel_id.casefold()
            if panel_key in assigned_panel_ids:
                raise ValueError(
                    f"Il pannello '{panel_id}' è già assegnato al segmento "
                    f"'{assigned_panel_ids[panel_key]}'."
                )
            assigned_panel_ids[panel_key] = segment_id
        entry_panel_id = segment.get("entry_panel_id", normalized_panel_ids[0])
        if not isinstance(entry_panel_id, str) or not entry_panel_id.strip():
            raise ValueError("Ogni segmento deve avere un pannello di ingresso.")
        entry_panel_id = entry_panel_id.strip()
        normalized_panel_ids = _start_at_panel(
            normalized_panel_ids,
            entry_panel_id,
        )
        network_segments.append(
            {
                "id": segment_id,
                "preset": preset,
                "entry_panel_id": entry_panel_id,
                "panel_ids": normalized_panel_ids,
            }
        )
        segment_ids.add(segment_id.casefold())

    power_segments = []
    power_segment_ids = set()
    powered_panel_ids = set()
    for segment in raw_power_segments:
        if not isinstance(segment, dict):
            raise ValueError("Ogni segmento di alimentazione deve essere un oggetto.")
        segment_id = segment.get("id")
        source_point_id = segment.get("source_point_id")
        preset = segment.get("preset")
        panel_ids = segment.get("panel_ids")
        if not isinstance(segment_id, str) or not segment_id.strip():
            raise ValueError("Ogni segmento di alimentazione deve avere un ID.")
        segment_id = segment_id.strip()
        if segment_id.casefold() in power_segment_ids:
            raise ValueError(f"L'ID segmento elettrico '{segment_id}' è duplicato.")
        if not isinstance(source_point_id, str) or not source_point_id.strip():
            raise ValueError("Ogni segmento di alimentazione deve avere un punto sorgente.")
        source_point_id = source_point_id.strip()
        source_point = point_by_id.get(source_point_id)
        if source_point is None or source_point["kind"] != "power":
            raise ValueError(
                "Il punto sorgente deve essere un punto di corrente esistente."
            )
        if not isinstance(preset, str) or preset not in NETWORK_ROUTE_PRESETS:
            raise ValueError("Il preset del segmento elettrico non è valido.")
        if (
            not isinstance(panel_ids, list)
            or not panel_ids
            or any(
                not isinstance(panel_id, str) or not panel_id.strip()
                for panel_id in panel_ids
            )
        ):
            raise ValueError(
                "Ogni segmento di alimentazione deve contenere almeno un pannello."
            )
        normalized_panel_ids = [panel_id.strip() for panel_id in panel_ids]
        if len(normalized_panel_ids) != len(set(normalized_panel_ids)):
            raise ValueError(
                "Un pannello non può comparire più di una volta nel segmento elettrico."
            )
        for panel_id in normalized_panel_ids:
            panel_key = panel_id.casefold()
            if panel_key in powered_panel_ids:
                raise ValueError(
                    f"Il pannello '{panel_id}' è già assegnato a un segmento elettrico."
                )
            powered_panel_ids.add(panel_key)
        entry_panel_id = segment.get("entry_panel_id", normalized_panel_ids[0])
        if not isinstance(entry_panel_id, str) or not entry_panel_id.strip():
            raise ValueError(
                "Ogni segmento di alimentazione deve avere un pannello di ingresso."
            )
        entry_panel_id = entry_panel_id.strip()
        normalized_panel_ids = _start_at_panel(
            normalized_panel_ids,
            entry_panel_id,
        )
        normalized = {
            "id": segment_id,
            "source_point_id": source_point_id,
            "preset": preset,
            "entry_panel_id": entry_panel_id,
            "panel_ids": normalized_panel_ids,
        }
        limit = segment.get("limit_watts")
        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, (int, float)) or not math.isfinite(limit) or limit <= 0:
                raise ValueError("Il limite della linea deve essere una potenza positiva in W.")
            normalized["limit_watts"] = limit
        power_segments.append(normalized)
        power_segment_ids.add(segment_id.casefold())

    return {
        "points": points,
        "routes": routes,
        "panel_segments": panel_segments,
        "matrix_model": matrix_model,
        "port_assignments": port_assignments,
        "network_segments": network_segments,
        "power_segments": power_segments,
    }
