import math


def calculate_display_cell_size(
    panel_width_mm: int,
    panel_height_mm: int,
    zoom_percent: int,
) -> tuple[int, int]:
    """Scale a displayed panel while preserving its physical aspect ratio."""
    for label, value in (
        ("larghezza pannello", panel_width_mm),
        ("altezza pannello", panel_height_mm),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{label.capitalize()} deve essere maggiore di zero.")
    if (
        isinstance(zoom_percent, bool)
        or not isinstance(zoom_percent, int)
        or not 0 <= zoom_percent <= 100
    ):
        raise ValueError("Lo zoom deve essere compreso tra 0 e 100.")

    width_px = max(1, round(64 * zoom_percent / 100))
    height_px = max(1, round(width_px * panel_height_mm / panel_width_mm))
    return width_px, height_px


def build_panel_layout(
    panels_across: int,
    panels_down: int,
    panel_width_mm: int,
    panel_height_mm: int,
    panel_width_px: int,
    panel_height_px: int,
    max_absorption_w: float | None,
) -> list[dict[str, int | float | str | None]]:
    """Build panel placements independently from their visual or PDF rendering."""
    values = {
        "pannelli in larghezza": panels_across,
        "pannelli in altezza": panels_down,
        "larghezza pannello": panel_width_mm,
        "altezza pannello": panel_height_mm,
        "pixel in larghezza": panel_width_px,
        "pixel in altezza": panel_height_px,
    }
    for label, value in values.items():
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{label.capitalize()} deve essere maggiore di zero.")
    if max_absorption_w is not None and (
        isinstance(max_absorption_w, bool)
        or not isinstance(max_absorption_w, (int, float))
        or not math.isfinite(max_absorption_w)
        or max_absorption_w <= 0
    ):
        raise ValueError("L'assorbimento massimo deve essere maggiore di zero.")

    layout = []
    for row in range(panels_down):
        for column in range(panels_across):
            layout.append(
                {
                    "id": f"P{row + 1}-{column + 1}",
                    "row": row + 1,
                    "column": column + 1,
                    "x_mm": column * panel_width_mm,
                    "y_mm": row * panel_height_mm,
                    "width_mm": panel_width_mm,
                    "height_mm": panel_height_mm,
                    "width_px": panel_width_px,
                    "height_px": panel_height_px,
                    "pixel_count": panel_width_px * panel_height_px,
                    "max_absorption_w": max_absorption_w,
                }
            )
    return layout


def find_panel_at(
    panel_layout: list[dict[str, int | float | str | None]],
    x_normalized: float,
    y_normalized: float,
) -> str | None:
    """Return the panel ID under a normalized top-left-origin canvas position."""
    if (
        isinstance(x_normalized, bool)
        or isinstance(y_normalized, bool)
        or not isinstance(x_normalized, (int, float))
        or not isinstance(y_normalized, (int, float))
        or not math.isfinite(x_normalized)
        or not math.isfinite(y_normalized)
        or not 0 <= x_normalized < 1
        or not 0 <= y_normalized < 1
        or not panel_layout
    ):
        return None

    panel_bounds = []
    for panel in panel_layout:
        values = (
            panel.get("x_mm"),
            panel.get("y_mm"),
            panel.get("width_mm"),
            panel.get("height_mm"),
        )
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            for value in values
        ):
            return None
        x_mm, y_mm, width_mm, height_mm = (float(value) for value in values)
        if width_mm <= 0 or height_mm <= 0:
            return None
        panel_bounds.append(
            (str(panel.get("id", "")), x_mm, y_mm, width_mm, height_mm)
        )

    wall_width_mm = max(x + width for _, x, _, width, _ in panel_bounds)
    wall_height_mm = max(y + height for _, _, y, _, height in panel_bounds)
    x_mm = x_normalized * wall_width_mm
    y_mm = y_normalized * wall_height_mm
    for panel_id, panel_x, panel_y, width_mm, height_mm in panel_bounds:
        if (
            panel_x <= x_mm < panel_x + width_mm
            and panel_y <= y_mm < panel_y + height_mm
        ):
            return panel_id or None
    return None
