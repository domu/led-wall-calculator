from io import BytesIO
import math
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
            colors.HexColor("#f97316")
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
            colors.HexColor("#f97316"),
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
        pdf.setFillColor(colors.HexColor("#c2410c"))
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
            offset = 1.4 if len(paths) > 1 and network_path["role"] == "B" else (
                -1.4 if len(paths) > 1 else 0
            )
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
                colors.HexColor("#34d399")
                if network_path["role"] == "M"
                else colors.HexColor("#f472b6"),
                origin_x,
                origin_y,
                wall_width,
                wall_height,
                scale,
                dashed=network_path["role"] == "B",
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
            colors.HexColor("#f97316")
            if point["kind"] == "power"
            else colors.HexColor("#0284c7")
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
        ("Corrente", "#f97316", True),
        ("Rete Main", "#34d399", False),
        ("Rete Backup", "#f472b6", True),
        ("Punti rete", "#0284c7", False),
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
