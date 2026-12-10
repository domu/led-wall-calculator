from io import BytesIO
import math
import textwrap
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas


_COPYRIGHT = "Davide Pedretti Biagioni"


def _point_on_page(
    point: dict[str, Any],
    origin_x: float,
    origin_y: float,
    wall_width: float,
    wall_height: float,
    scale: float,
) -> tuple[float, float]:
    return (
        origin_x + point["x"] * wall_width * scale,
        origin_y + (1 - point["y"]) * wall_height * scale,
    )


def _draw_polyline(
    pdf: canvas.Canvas,
    points: list[dict[str, Any]],
    color: colors.Color,
    origin_x: float,
    origin_y: float,
    wall_width: float,
    wall_height: float,
    scale: float,
    *,
    dashed: bool = False,
) -> None:
    if len(points) < 2:
        return
    pdf.setStrokeColor(color)
    pdf.setLineWidth(1.6)
    if dashed:
        pdf.setDash([5, 3])
    else:
        pdf.setDash()
    path = pdf.beginPath()
    path.moveTo(
        *_point_on_page(points[0], origin_x, origin_y, wall_width, wall_height, scale)
    )
    for point in points[1:]:
        path.lineTo(
            *_point_on_page(point, origin_x, origin_y, wall_width, wall_height, scale)
        )
    pdf.drawPath(path)
    pdf.setDash()


def _draw_sidebar_text(
    pdf: canvas.Canvas,
    text: str,
    x: float,
    y: float,
    *,
    width: int = 42,
    font_size: float = 6,
    leading: float = 8,
) -> float:
    pdf.setFont("Helvetica", font_size)
    for line in textwrap.wrap(text, width=width) or [""]:
        pdf.drawString(x, y, line)
        y -= leading
    return y


def build_layout_pdf(data: dict[str, Any], *, title: str) -> bytes:
    return _build_pdf(data, title=title, include_cabling=False)


def build_wiring_pdf(data: dict[str, Any], *, title: str) -> bytes:
    return _build_pdf(data, title=title, include_cabling=True)


def _build_pdf(
    data: dict[str, Any],
    *,
    title: str,
    include_cabling: bool,
) -> bytes:
    wall_width = data.get("wall_width_mm")
    wall_height = data.get("wall_height_mm")
    panel_width = data.get("panel_width_mm")
    panel_height = data.get("panel_height_mm")
    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
        for value in (wall_width, wall_height, panel_width, panel_height)
    ):
        raise ValueError("Le dimensioni del wall e dei pannelli devono essere positive.")

    page_width, page_height = landscape(A4)
    margin = 28
    footer_height = 30
    sidebar_width = 210
    diagram_x = margin
    diagram_y = margin + footer_height
    diagram_width = page_width - 2 * margin - sidebar_width - 18
    diagram_height = page_height - diagram_y - margin - 38
    scale = min(
        diagram_width / (wall_width * 1.2),
        diagram_height / (wall_height * 1.2),
    )
    scaled_wall_width = wall_width * scale
    scaled_wall_height = wall_height * scale
    origin_x = (
        diagram_x + (diagram_width - scaled_wall_width * 1.2) / 2 + wall_width * scale * 0.1
    )
    origin_y = (
        diagram_y + (diagram_height - scaled_wall_height * 1.2) / 2 + wall_height * scale * 0.1
    )

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=(page_width, page_height), pageCompression=0)
    pdf.setTitle(title)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(margin, page_height - margin, title[:90])

    pdf.setFillColor(colors.HexColor("#0B6B57"))
    pdf.setStrokeColor(colors.HexColor("#123d35"))
    pdf.rect(
        origin_x,
        origin_y,
        scaled_wall_width,
        scaled_wall_height,
        fill=1,
        stroke=1,
    )

    panel_line_width = max(0.35, min(1.0, scale * 0.8))
    pdf.setStrokeColor(colors.white)
    pdf.setLineWidth(panel_line_width)
    for column in range(1, round(wall_width / panel_width)):
        x = origin_x + column * panel_width * scale
        pdf.line(x, origin_y, x, origin_y + scaled_wall_height)
    for row in range(1, round(wall_height / panel_height)):
        y = origin_y + scaled_wall_height - row * panel_height * scale
        pdf.line(origin_x, y, origin_x + scaled_wall_width, y)

    points = data.get("points", []) if include_cabling else []
    routes = data.get("routes", []) if include_cabling else []
    network_paths = data.get("network_paths", []) if include_cabling else []
    power_paths = data.get("power_paths", []) if include_cabling else []
    point_by_id = {point["id"]: point for point in points}
    for route in routes:
        start = point_by_id.get(route.get("start_point_id"))
        end = point_by_id.get(route.get("end_point_id"))
        if start is None or end is None:
            continue
        route_points = [start, *route.get("waypoints", []), end]
        route_color = (
            colors.HexColor("#dc2626")
            if route.get("kind") == "power"
            else colors.HexColor("#38bdf8")
        )
        _draw_polyline(
            pdf,
            route_points,
            route_color,
            origin_x,
            origin_y,
            wall_width,
            wall_height,
            scale,
            dashed=route.get("kind") == "power",
        )

    for power_path in power_paths:
        _draw_polyline(
            pdf,
            power_path["points"],
            colors.HexColor("#dc2626"),
            origin_x,
            origin_y,
            wall_width,
            wall_height,
            scale,
            dashed=True,
        )
        label_point = power_path["points"][len(power_path["points"]) // 2]
        label_x, label_y = _point_on_page(
            label_point,
            origin_x,
            origin_y,
            wall_width,
            wall_height,
            scale,
        )
        pdf.setFillColor(colors.HexColor("#dc2626"))
        pdf.setFont("Helvetica-Bold", 6)
        pdf.drawString(label_x + 2, label_y + 2, power_path["segment_id"])

    paths_by_segment: dict[str, list[dict[str, Any]]] = {}
    for network_path in network_paths:
        paths_by_segment.setdefault(network_path["segment_id"], []).append(network_path)
    for paths in paths_by_segment.values():
        for network_path in paths:
            path_points = [
                _point_on_page(
                    point, origin_x, origin_y, wall_width, wall_height, scale
                )
                for point in network_path["points"]
            ]
            offset = 2.8 if len(paths) > 1 and network_path["role"] == "B" else 0
            shifted_points = []
            for index, (x, y) in enumerate(path_points):
                previous = path_points[max(0, index - 1)]
                following = path_points[min(len(path_points) - 1, index + 1)]
                dx = following[0] - previous[0]
                dy = following[1] - previous[1]
                length = (dx * dx + dy * dy) ** 0.5 or 1
                shifted_points.append(
                    {
                        "x": (x - (dy / length) * offset - origin_x)
                        / (wall_width * scale),
                        "y": 1
                        - (y + (dx / length) * offset - origin_y)
                        / (wall_height * scale),
                    }
                )
            _draw_polyline(
                pdf,
                shifted_points,
                colors.HexColor(network_path.get("color", "#38bdf8")),
                origin_x,
                origin_y,
                wall_width,
                wall_height,
                scale,
                dashed=network_path["role"] == "B",
            )
            label_point = shifted_points[len(shifted_points) // 2]
            label_x, label_y = _point_on_page(
                label_point,
                origin_x,
                origin_y,
                wall_width,
                wall_height,
                scale,
            )
            pdf.setFillColor(
                colors.HexColor("#38bdf8")
            )
            pdf.setFont("Helvetica-Bold", 5.5)
            pdf.drawString(
                label_x + 2,
                label_y + (4 if network_path["role"] == "M" else -6),
                (
                    f"{network_path['port_label']} "
                    f"{network_path['role']} - {network_path['segment_id']}"
                    if network_path.get("port_label")
                    else network_path["segment_id"]
                )[:36],
            )

    for panel in data.get("panels", []):
        center_x = origin_x + (panel["column"] - 0.5) * panel_width * scale
        center_y = origin_y + scaled_wall_height - (
            panel["row"] - 0.5
        ) * panel_height * scale
        font_size = max(
            3,
            min(8, panel_width * scale * 0.3, panel_height * scale * 0.22),
        )
        pdf.setFillColor(colors.white)
        pdf.setFont("Helvetica", font_size)
        pdf.drawCentredString(center_x, center_y - font_size / 3, str(panel["id"]))
        segment_detail = (
            data.get("panel_segment_details", {}).get(panel["id"])
            if include_cabling
            else None
        )
        if segment_detail:
            detail_font_size = max(2.5, min(5, font_size * 0.75))
            pdf.setFont("Helvetica-Bold", detail_font_size)
            pdf.drawCentredString(
                center_x,
                center_y - font_size * 1.25,
                segment_detail[:36],
            )

    for point in points:
        point_x, point_y = _point_on_page(
            point, origin_x, origin_y, wall_width, wall_height, scale
        )
        point_color = (
            colors.HexColor("#dc2626")
            if point["kind"] == "power"
            else colors.HexColor("#38bdf8")
        )
        pdf.setFillColor(point_color)
        pdf.setStrokeColor(colors.white)
        pdf.circle(point_x, point_y, 3.2, fill=1, stroke=1)
        pdf.setFillColor(colors.black)
        pdf.setFont("Helvetica-Bold", 6)
        pdf.drawString(point_x + 4, point_y + 4, point["id"][:48])

    sidebar_x = diagram_x + diagram_width + 18
    sidebar_y = page_height - margin - 30
    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(sidebar_x, sidebar_y, "Configurazione")
    sidebar_y -= 18
    pdf.setFont("Helvetica", 8)
    summary = [
        f"Pannelli: {len(data.get('panels', []))}",
        f"Dimensione: {wall_width:g} x {wall_height:g} mm",
    ]
    if include_cabling:
        summary.extend(
            [
                f"Matrice: {data.get('matrix_model') or 'non selezionata'}",
                f"Punti corrente: {sum(p['kind'] == 'power' for p in points)}",
                f"Percorsi corrente: {sum(r.get('kind') == 'power' for r in routes)}",
                f"Segmenti elettrici: {len(power_paths)}",
                f"Segmenti rete: {len(data.get('network_segments', paths_by_segment))}",
            ]
        )
    for line in summary:
        pdf.drawString(sidebar_x, sidebar_y, line[:42])
        sidebar_y -= 12

    assignments = data.get("port_assignments", []) if include_cabling else []
    if assignments:
        sidebar_y -= 6
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(sidebar_x, sidebar_y, "Porte M (Main) / B (Backup)")
        sidebar_y -= 14
        pdf.setFont("Helvetica", 7)
        visible_assignments = assignments[:24]
        for assignment in visible_assignments:
            port_kind = "ETH" if assignment.get("port_type") == "ethernet" else "OPT"
            role_name = "Main" if assignment["role"] == "M" else "Backup"
            line = (
                f"{data.get('matrix_model') or 'MCTRL'} {port_kind} "
                f"{assignment['port']} ({assignment['role']} {role_name}) -> "
                f"{assignment['segment_id']}"
            )
            pdf.drawString(sidebar_x, sidebar_y, line[:42])
            sidebar_y -= 10
        if len(assignments) > len(visible_assignments):
            pdf.drawString(
                sidebar_x,
                sidebar_y,
                f"... altre {len(assignments) - len(visible_assignments)} porte",
            )
            sidebar_y -= 10

    legend = [
        ("Corrente", "#dc2626", True),
        ("Rete Main", "#38bdf8", False),
        ("Rete Backup", "#84a9bb", True),
        ("Punti rete", "#38bdf8", False),
    ]
    if include_cabling:
        sidebar_y -= 8
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(sidebar_x, sidebar_y, "Legenda")
        sidebar_y -= 14
        for label, color, dashed in legend:
            pdf.setStrokeColor(colors.HexColor(color))
            pdf.setLineWidth(1.8)
            if dashed:
                pdf.setDash([4, 2])
            else:
                pdf.setDash()
            pdf.line(sidebar_x, sidebar_y + 2, sidebar_x + 18, sidebar_y + 2)
            pdf.setDash()
            pdf.setFillColor(colors.black)
            pdf.setFont("Helvetica", 7)
            pdf.drawString(sidebar_x + 24, sidebar_y, label)
            sidebar_y -= 12

    pdf.setStrokeColor(colors.HexColor("#9ca3af"))
    pdf.setLineWidth(0.5)
    pdf.line(margin, 28, page_width - margin, 28)
    pdf.setFillColor(colors.HexColor("#374151"))
    pdf.setFont("Helvetica", 8)
    pdf.drawRightString(page_width - margin, 16, _COPYRIGHT)
    pdf.save()
    return buffer.getvalue()


def build_project_pdf(
    data: dict[str, Any] | None,
    *,
    title: str,
    report_sections: dict[str, list[dict[str, Any]]] | None = None,
    logo_path: str | None = None,
    footer: str = _COPYRIGHT,
) -> bytes:
    has_diagram = data is not None
    if data is None:
        if report_sections is None:
            raise ValueError("Per un PDF senza schema servono i dati del report.")
        data = dict.fromkeys(("wall_width_mm", "wall_height_mm", "panel_width_mm", "panel_height_mm"), 1)
    wall_width = data.get("wall_width_mm")
    wall_height = data.get("wall_height_mm")
    panel_width = data.get("panel_width_mm")
    panel_height = data.get("panel_height_mm")
    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
        for value in (wall_width, wall_height, panel_width, panel_height)
    ):
        raise ValueError("Le dimensioni del wall e dei pannelli devono essere positive.")

    points = data.get("points", [])
    routes = data.get("routes", [])
    power_paths = data.get("power_paths", [])
    network_paths = data.get("network_paths", [])
    has_power = bool(
        power_paths
        or data.get("power_segments")
        or any(item.get("kind") == "power" for item in [*points, *routes])
    )
    has_network = bool(
        network_paths
        or data.get("network_segments")
        or any(item.get("kind") == "network" for item in [*points, *routes])
    )
    if report_sections is not None:
        pages = [("Pannello e matrice", False, False),
                 ("Schema di rete e porte", False, True),
                 ("Schema di potenza", True, False)]
    else:
        pages = [("Layout LED wall", False, False)]
        if has_network:
            pages.append(("Schema di rete", False, True))
        if has_power:
            pages.append(("Schema di corrente", True, False))

    page_width, page_height = landscape(A4)
    margin = 28
    footer_height = 30
    sidebar_width = 210
    diagram_x = margin
    diagram_y = margin + footer_height
    diagram_width = page_width - 2 * margin - sidebar_width - 18
    header_height = 62 if report_sections is not None else 38
    diagram_height = page_height - diagram_y - margin - header_height
    scale = min(
        diagram_width / (wall_width * 1.2),
        diagram_height / (wall_height * 1.2),
    )
    scaled_wall_width = wall_width * scale
    scaled_wall_height = wall_height * scale
    origin_x = (
        diagram_x
        + (diagram_width - scaled_wall_width * 1.2) / 2
        + wall_width * scale * 0.1
    )
    origin_y = (
        diagram_y
        + (diagram_height - scaled_wall_height * 1.2) / 2
        + wall_height * scale * 0.1
    )

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=(page_width, page_height), pageCompression=0)
    pdf.setTitle(title)
    panel_line_width = max(0.35, min(1.0, scale * 0.8))
    point_by_id = {point["id"]: point for point in points}

    for page_number, (page_title, include_power, include_network) in enumerate(
        pages, start=1
    ):
        pdf.setFont("Helvetica-Bold", 16)
        if report_sections is not None:
            pdf.setFillColor(colors.HexColor("#13312e"))
            pdf.drawString(margin, page_height - margin - 8, page_title)
            pdf.setFont("Helvetica", 9)
            pdf.drawString(margin, page_height - margin - 24, title[:110])
            if logo_path:
                pdf.drawImage(logo_path, page_width - margin - 50, page_height - margin - 46,
                              width=50, height=50, preserveAspectRatio=True, anchor="c", mask="auto")
        else:
            pdf.drawString(margin, page_height - margin, f"{title[:70]} - {page_title}")
        if has_diagram:
            pdf.setFillColor(colors.HexColor("#0B6B57"))
            pdf.setStrokeColor(colors.HexColor("#123d35"))
            pdf.rect(
                origin_x,
                origin_y,
                scaled_wall_width,
                scaled_wall_height,
                fill=1,
                stroke=1,
            )
        pdf.setStrokeColor(colors.white)
        pdf.setLineWidth(panel_line_width)
        for column in range(1, round(wall_width / panel_width)):
            x = origin_x + column * panel_width * scale
            pdf.line(x, origin_y, x, origin_y + scaled_wall_height)
        for row in range(1, round(wall_height / panel_height)):
            y = origin_y + scaled_wall_height - row * panel_height * scale
            pdf.line(origin_x, y, origin_x + scaled_wall_width, y)

        for panel in data.get("panels", []):
            center_x = origin_x + (panel["column"] - 0.5) * panel_width * scale
            center_y = origin_y + scaled_wall_height - (
                panel["row"] - 0.5
            ) * panel_height * scale
            font_size = max(
                3,
                min(8, panel_width * scale * 0.3, panel_height * scale * 0.22),
            )
            pdf.setFillColor(colors.white)
            pdf.setFont("Helvetica", font_size)
            pdf.drawCentredString(center_x, center_y - font_size / 3, str(panel["id"]))
            detail_key = (
                "power_panel_segment_details"
                if include_power
                else "network_panel_segment_details"
            )
            segment_detail = (
                data.get(detail_key, data.get("panel_segment_details", {})).get(
                    panel["id"]
                )
                if include_power or include_network
                else None
            )
            if segment_detail:
                pdf.setFont("Helvetica-Bold", max(2.5, min(5, font_size * 0.75)))
                pdf.drawCentredString(
                    center_x,
                    center_y - font_size * 1.25,
                    segment_detail[:36],
                )

        visible_kinds = set()
        if include_power:
            visible_kinds.add("power")
        if include_network:
            visible_kinds.add("network")
        visible_points = [point for point in points if point["kind"] in visible_kinds]
        for route in routes:
            if route.get("kind") not in visible_kinds:
                continue
            start = point_by_id.get(route.get("start_point_id"))
            end = point_by_id.get(route.get("end_point_id"))
            if start is None or end is None:
                continue
            _draw_polyline(
                pdf,
                [start, *route.get("waypoints", []), end],
                colors.HexColor("#dc2626")
                if route["kind"] == "power"
                else colors.HexColor("#38bdf8"),
                origin_x,
                origin_y,
                wall_width,
                wall_height,
                scale,
                dashed=route["kind"] == "power",
            )

        if include_power:
            for power_path in power_paths:
                path_points = power_path["points"]
                _draw_polyline(
                    pdf,
                    path_points,
                    colors.HexColor("#dc2626"),
                    origin_x,
                    origin_y,
                    wall_width,
                    wall_height,
                    scale,
                    dashed=True,
                )
                label_point = path_points[len(path_points) // 2]
                label_x, label_y = _point_on_page(
                    label_point, origin_x, origin_y, wall_width, wall_height, scale
                )
                pdf.setFillColor(colors.HexColor("#dc2626"))
                pdf.setFont("Helvetica-Bold", 6)
                pdf.drawString(label_x + 2, label_y + 2, power_path["segment_id"])

        if include_network:
            paths_by_segment: dict[str, list[dict[str, Any]]] = {}
            for network_path in network_paths:
                paths_by_segment.setdefault(network_path["segment_id"], []).append(
                    network_path
                )
            for paths in paths_by_segment.values():
                for network_path in paths:
                    path_points = [
                        _point_on_page(
                            point, origin_x, origin_y, wall_width, wall_height, scale
                        )
                        for point in network_path["points"]
                    ]
                    offset = 2.8 if len(paths) > 1 and network_path["role"] == "B" else 0
                    shifted_points = []
                    for index, (x, y) in enumerate(path_points):
                        previous = path_points[max(0, index - 1)]
                        following = path_points[min(len(path_points) - 1, index + 1)]
                        dx = following[0] - previous[0]
                        dy = following[1] - previous[1]
                        length = (dx * dx + dy * dy) ** 0.5 or 1
                        shifted_points.append(
                            {
                                "x": (x - (dy / length) * offset - origin_x)
                                / (wall_width * scale),
                                "y": 1
                                - (y + (dx / length) * offset - origin_y)
                                / (wall_height * scale),
                            }
                        )
                    _draw_polyline(
                        pdf,
                        shifted_points,
                        colors.HexColor(network_path.get("color", "#38bdf8")),
                        origin_x,
                        origin_y,
                        wall_width,
                        wall_height,
                        scale,
                        dashed=network_path["role"] == "B",
                    )
                    label_point = shifted_points[len(shifted_points) // 2]
                    label_x, label_y = _point_on_page(
                        label_point,
                        origin_x,
                        origin_y,
                        wall_width,
                        wall_height,
                        scale,
                    )
                    pdf.setFillColor(
                        colors.HexColor("#38bdf8")
                    )
                    pdf.setFont("Helvetica-Bold", 5.5)
                    pdf.drawString(
                        label_x + 2,
                        label_y + (4 if network_path["role"] == "M" else -6),
                        f"{network_path.get('port_label', '')} "
                        f"{network_path['role']} - {network_path['segment_id']}"[:36],
                    )

        for point in visible_points:
            point_x, point_y = _point_on_page(
                point, origin_x, origin_y, wall_width, wall_height, scale
            )
            pdf.setFillColor(
                colors.HexColor("#dc2626")
                if point["kind"] == "power"
                else colors.HexColor("#38bdf8")
            )
            pdf.setStrokeColor(colors.white)
            pdf.circle(point_x, point_y, 3.2, fill=1, stroke=1)
            pdf.setFillColor(colors.black)
            pdf.setFont("Helvetica-Bold", 6)
            pdf.drawString(point_x + 4, point_y + 4, point["id"][:48])

        sidebar_x = diagram_x + diagram_width + 18
        sidebar_y = page_height - margin - header_height + 2
        pdf.setFillColor(colors.black)
        project_summary = (
            report_sections[page_title] if report_sections is not None
            else data.get("project_summary", []) if page_number == 1 else []
        )
        if project_summary:
            for section in project_summary:
                pdf.setFont("Helvetica-Bold", 9 if report_sections is not None else 8)
                pdf.drawString(sidebar_x, sidebar_y, section["title"][:42])
                sidebar_y -= 14 if report_sections is not None else 12
                pdf.setFont("Helvetica", 7)
                for line in section["lines"]:
                    pdf.drawString(sidebar_x, sidebar_y, line[:48 if report_sections is not None else 42])
                    sidebar_y -= 10 if report_sections is not None else 9
                sidebar_y -= 8 if report_sections is not None else 5
        elif not (include_power or include_network):
            pdf.setFont("Helvetica-Bold", 10)
            pdf.drawString(sidebar_x, sidebar_y, "Configurazione")
            sidebar_y -= 18
            pdf.setFont("Helvetica", 8)
            for line in (
                f"Pannelli: {len(data.get('panels', []))}",
                f"Dimensione: {wall_width:g} x {wall_height:g} mm",
            ):
                pdf.drawString(sidebar_x, sidebar_y, line[:42])
                sidebar_y -= 12
        if report_sections is None and (include_power or include_network):
            summary_lines = []
            if include_power:
                summary_lines.extend(
                    [
                        f"Punti corrente: {sum(point['kind'] == 'power' for point in visible_points)}",
                        f"Segmenti elettrici: {len(power_paths)}",
                    ]
                )
            if include_network:
                summary_lines.extend(
                    [
                        f"Matrice: {data.get('matrix_model') or 'non selezionata'}",
                        f"Percorsi rete: {len(network_paths)}",
                        f"Segmenti rete: {len(data.get('network_segments', []))}",
                    ]
                )
            pdf.setFont("Helvetica", 7)
            for line in summary_lines:
                sidebar_y = _draw_sidebar_text(
                    pdf, line, sidebar_x, sidebar_y, font_size=7, leading=9
                )
            segments = (
                data.get("power_segments", [])
                if include_power
                else data.get("network_segments", [])
            )
            for segment in segments:
                if sidebar_y < 85:
                    pdf.setFont("Helvetica", 6)
                    pdf.drawString(sidebar_x, sidebar_y, "Altri segmenti nel tracciato")
                    sidebar_y -= 9
                    break
                pdf.setFont("Helvetica-Bold", 7)
                pdf.drawString(
                    sidebar_x,
                    sidebar_y,
                    f"{segment['id']} · IN {segment['entry_panel_id']}"[:42],
                )
                sidebar_y -= 9
                if include_power:
                    sidebar_y = _draw_sidebar_text(
                        pdf,
                        f"Sorgente: {segment['source_point_id']}",
                        sidebar_x,
                        sidebar_y,
                    )
                sidebar_y = _draw_sidebar_text(
                    pdf,
                    "Pannelli: " + " -> ".join(segment["panel_ids"]),
                    sidebar_x,
                    sidebar_y,
                )
            assignments = data.get("port_assignments", []) if include_network else []
            if assignments:
                sidebar_y -= 4
                pdf.setFont("Helvetica-Bold", 8)
                pdf.drawString(sidebar_x, sidebar_y, "Porte Main / Backup")
                sidebar_y -= 12
                pdf.setFont("Helvetica", 6)
                for assignment in assignments[:24]:
                    port_kind = (
                        "ETH"
                        if assignment.get("port_type") == "ethernet"
                        else "OPT"
                    )
                    pdf.drawString(
                        sidebar_x,
                        sidebar_y,
                        (
                            f"{port_kind} {assignment['port']} "
                            f"({assignment['role']}) -> {assignment['segment_id']}"
                        )[:42],
                    )
                    sidebar_y -= 9
                if len(assignments) > 24:
                    pdf.drawString(
                        sidebar_x,
                        sidebar_y,
                        f"... altre {len(assignments) - 24} porte",
                    )
                    sidebar_y -= 9
        if include_power or include_network:
            legend = []
            if include_power:
                legend.append(("Corrente", "#dc2626", True))
            if include_network:
                legend.extend(
                    [
                        ("Rete Main", "#38bdf8", False),
                        ("Rete Backup", "#84a9bb", True),
                    ]
                )
            sidebar_y -= 8
            pdf.setFont("Helvetica-Bold", 9)
            pdf.drawString(sidebar_x, sidebar_y, "Legenda")
            sidebar_y -= 14
            for label, color, dashed in legend:
                pdf.setStrokeColor(colors.HexColor(color))
                pdf.setLineWidth(1.8)
                pdf.setDash([4, 2] if dashed else [])
                pdf.line(sidebar_x, sidebar_y + 2, sidebar_x + 18, sidebar_y + 2)
                pdf.setDash()
                pdf.setFillColor(colors.black)
                pdf.setFont("Helvetica", 7)
                pdf.drawString(sidebar_x + 24, sidebar_y, label)
                sidebar_y -= 12

        pdf.setStrokeColor(colors.HexColor("#9ca3af"))
        pdf.setLineWidth(0.5)
        pdf.line(margin, 28, page_width - margin, 28)
        pdf.setFillColor(colors.HexColor("#374151"))
        pdf.setFont("Helvetica", 8)
        pdf.drawString(margin, 16, f"Pagina {page_number} di {len(pages)}")
        pdf.drawRightString(page_width - margin, 16, footer)
        pdf.showPage()

    pdf.save()
    return buffer.getvalue()
