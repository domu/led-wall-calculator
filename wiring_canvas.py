from typing import Any

import streamlit as st


_WIRING_CANVAS = st.components.v2.component(
    "led_wall_wiring_canvas",
    html="""
    <div class="wiring-canvas-root">
      <div class="wiring-canvas-scroll">
        <svg class="wiring-canvas" role="img"></svg>
      </div>
    </div>
    """,
    css="""
    .wiring-canvas-scroll {
      max-height: 640px;
      overflow: auto;
      padding: 10px;
      border: 1px solid rgba(127, 140, 150, .45);
      border-radius: 10px;
    }
    .wiring-canvas {
      display: block;
      background: #f7f9fa;
      border: 1px solid #aeb8bf;
      border-radius: 4px;
    }
    """,
    js="""
    const SVG_NS = "http://www.w3.org/2000/svg"

    function element(tag, attributes = {}) {
      const node = document.createElementNS(SVG_NS, tag)
      for (const [name, value] of Object.entries(attributes)) {
        node.setAttribute(name, String(value))
      }
      return node
    }

    function addText(parent, x, y, value, attributes = {}) {
      const node = element("text", {
        x,
        y,
        "text-anchor": "middle",
        "dominant-baseline": "central",
        ...attributes,
      })
      node.textContent = value
      parent.appendChild(node)
      return node
    }

    function offsetPolyline(points, offset, displayWidth, displayHeight) {
      const scaledPoints = points.map(point => ({
        x: point.x * displayWidth,
        y: point.y * displayHeight,
      }))
      return scaledPoints.map((point, index) => {
        const previous = scaledPoints[Math.max(0, index - 1)]
        const next = scaledPoints[Math.min(scaledPoints.length - 1, index + 1)]
        const dx = next.x - previous.x
        const dy = next.y - previous.y
        const length = Math.hypot(dx, dy) || 1
        return {
          x: (point.x - (dy / length) * offset) / displayWidth,
          y: (point.y + (dx / length) * offset) / displayHeight,
        }
      })
    }

    export default function (component) {
      const { data, parentElement, setTriggerValue } = component
      const svg = parentElement.querySelector("svg.wiring-canvas")
      if (!svg || !data) return

      const wallWidth = data.wall_width_mm
      const wallHeight = data.wall_height_mm
      const marginX = wallWidth * 0.1
      const marginY = wallHeight * 0.1
      const scale = data.display_width_px / wallWidth
      const markerRadius = 8 / scale
      const labelSize = 12 / scale
      svg.replaceChildren()
      svg.setAttribute(
        "viewBox",
        `${-marginX} ${-marginY} ${wallWidth + 2 * marginX} ${wallHeight + 2 * marginY}`,
      )
      svg.setAttribute("width", Math.round(data.display_width_px * 1.2))
      svg.setAttribute("height", Math.round(data.display_height_px * 1.2))
      svg.setAttribute("aria-label", data.aria_label)
      svg.style.cursor = data.mode === "view" ? "default" : "crosshair"

      const wall = element("rect", {
        x: 0,
        y: 0,
        width: wallWidth,
        height: wallHeight,
        fill: "#0B6B57",
        stroke: "#123d35",
        "stroke-width": 2 / scale,
      })
      svg.appendChild(wall)

      for (const panel of data.panels) {
        const x = panel.column * data.panel_width_mm
        const y = panel.row * data.panel_height_mm
        svg.appendChild(element("line", {
          x1: x,
          y1: 0,
          x2: x,
          y2: wallHeight,
          stroke: "rgba(255,255,255,.82)",
          "stroke-width": 2 / scale,
          "pointer-events": "none",
        }))
        svg.appendChild(element("line", {
          x1: 0,
          y1: y,
          x2: wallWidth,
          y2: y,
          stroke: "rgba(255,255,255,.82)",
          "stroke-width": 2 / scale,
          "pointer-events": "none",
        }))
        const segmentInfo = data.panel_segment_details[panel.id]
        const centerX = x - data.panel_width_mm / 2
        const centerY = y - data.panel_height_mm / 2
        addText(svg, centerX, centerY - labelSize * 0.55, panel.id, {
          fill: "#ffffff",
          "font-size": labelSize,
          "font-family": "sans-serif",
          "pointer-events": "none",
        })
        if (segmentInfo) {
          addText(svg, centerX, centerY + labelSize * 0.8, segmentInfo, {
            fill: "#d9f99d",
            "font-size": labelSize * 0.85,
            "font-family": "sans-serif",
            "font-weight": "700",
            "pointer-events": "none",
          })
        }
      }

      const pointsById = Object.fromEntries(data.points.map(point => [point.id, point]))
      for (const route of data.routes) {
        const start = pointsById[route.start_point_id]
        const end = pointsById[route.end_point_id]
        if (!start || !end) continue
        const routePoints = [
          start,
          ...route.waypoints,
          end,
        ].map(point => `${point.x * wallWidth},${point.y * wallHeight}`).join(" ")
        const color = route.kind === "power" ? "#dc2626" : "#38bdf8"
        svg.appendChild(element("polyline", {
          points: routePoints,
          fill: "none",
          stroke: color,
          "stroke-width": 4 / scale,
          "stroke-linecap": "round",
          "stroke-linejoin": "round",
          "stroke-dasharray": route.kind === "power" ? `${10 / scale} ${7 / scale}` : "none",
          "pointer-events": "none",
        }))
        const endX = end.x * wallWidth
        const endY = end.y * wallHeight
        addText(svg, endX, endY - markerRadius * 2, route.id, {
          fill: color,
          stroke: "#ffffff",
          "stroke-width": 3 / scale,
          "paint-order": "stroke",
          "font-size": labelSize,
          "font-family": "sans-serif",
          "pointer-events": "none",
        })
      }

      for (const path of data.power_paths ?? []) {
        const points = offsetPolyline(
          path.points,
          0,
          data.display_width_px,
          data.display_height_px,
        )
        const coordinates = points
          .map(point => `${point.x * wallWidth},${point.y * wallHeight}`)
          .join(" ")
        svg.appendChild(element("polyline", {
          points: coordinates,
          fill: "none",
          stroke: "#dc2626",
          "stroke-width": 4 / scale,
          "stroke-linecap": "round",
          "stroke-linejoin": "round",
          "stroke-dasharray": `${10 / scale} ${7 / scale}`,
          "pointer-events": "none",
        }))
        const labelPoint = points[Math.floor(points.length / 2)]
        addText(svg, labelPoint.x * wallWidth, labelPoint.y * wallHeight, path.segment_id, {
          fill: "#dc2626",
          stroke: "#ffffff",
          "stroke-width": 3 / scale,
          "paint-order": "stroke",
          "font-size": labelSize,
          "font-family": "sans-serif",
          "font-weight": "700",
          "pointer-events": "none",
        })
      }

      const networkPathsBySegment = {}
      for (const path of data.network_paths) {
        networkPathsBySegment[path.segment_id] ??= []
        networkPathsBySegment[path.segment_id].push(path)
      }
      for (const paths of Object.values(networkPathsBySegment)) {
        for (const path of paths) {
          const offset = paths.length > 1 ? (path.role === "M" ? -3 : 3) : 0
          const points = offsetPolyline(
            path.points,
            offset,
            data.display_width_px,
            data.display_height_px,
          )
          const color = "#38bdf8"
          const coordinates = points
            .map(point => `${point.x * wallWidth},${point.y * wallHeight}`)
            .join(" ")
          svg.appendChild(element("polyline", {
            points: coordinates,
            fill: "none",
            stroke: color,
            "stroke-width": 4 / scale,
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
            "stroke-dasharray": path.role === "B" ? `${8 / scale} ${5 / scale}` : "none",
            "pointer-events": "none",
          }))
          const labelPoint = points[Math.floor(points.length / 2)]
          const pathLabel = path.port_label
            ? `${data.matrix_model ?? "MCTRL"} · ${path.port_label} (${path.role}) → ${path.segment_id}`
            : path.segment_id
          addText(
            svg,
            labelPoint.x * wallWidth,
            labelPoint.y * wallHeight
              + (path.role === "M" ? -labelSize : labelSize),
            pathLabel,
            {
              fill: color,
              stroke: "#ffffff",
              "stroke-width": 3 / scale,
              "paint-order": "stroke",
              "font-size": labelSize,
              "font-family": "sans-serif",
              "font-weight": "700",
              "pointer-events": "none",
            },
          )
        }
      }

      for (const point of data.points) {
        const color = point.kind === "power" ? "#dc2626" : "#38bdf8"
        const x = point.x * wallWidth
        const y = point.y * wallHeight
        svg.appendChild(element("circle", {
          cx: x,
          cy: y,
          r: markerRadius,
          fill: color,
          stroke: "#ffffff",
          "stroke-width": 2 / scale,
          "pointer-events": "none",
        }))
        addText(svg, x, y - markerRadius * 2, point.id, {
          fill: color,
          stroke: "#ffffff",
          "stroke-width": 3 / scale,
          "paint-order": "stroke",
          "font-size": labelSize,
          "font-family": "sans-serif",
          "font-weight": "700",
          "pointer-events": "none",
        })
      }

      if (data.mode !== "view") {
        svg.onclick = event => {
          const point = svg.createSVGPoint()
          point.x = event.clientX
          point.y = event.clientY
          const location = point.matrixTransform(svg.getScreenCTM().inverse())
          setTriggerValue("canvas_click", {
            x: Number((location.x / wallWidth).toFixed(5)),
            y: Number((location.y / wallHeight).toFixed(5)),
          })
        }
      } else {
        svg.onclick = null
      }
    }
    """,
)


def render_wiring_canvas(
    data: dict[str, Any],
    *,
    key: str,
) -> Any:
    return _WIRING_CANVAS(
        data=data,
        key=key,
        on_canvas_click_change=lambda: None,
    )
