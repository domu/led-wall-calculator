import {diagramPosition, paintGrid, paintNetworkPath, paintPath, paintPoint} from "./wiring_diagram.js?v=network-colors";

const drawingMenu = document.querySelector("#disegno-libero");
if (location.hash === "#disegno-libero") drawingMenu.open = true;

const data = JSON.parse(document.querySelector("#free-data").textContent);
const canvas = document.querySelector("#free-map");
const ctx = canvas.getContext("2d");
const form = document.querySelector("#free-form");
const elements = Object.fromEntries([...document.querySelectorAll("[id^=free-]")].map((node) => [node.id.slice(5), node]));
const points = data.points;
const routes = data.routes;
const color = data.kind === "network" ? "#57cfff" : "#ff9d89";
let mode = "";

function setMode(next) {
  mode = mode === next ? "" : next;
  elements.place.setAttribute("aria-pressed", String(mode === "point"));
  elements.waypoint.setAttribute("aria-pressed", String(mode === "waypoint"));
  canvas.classList.toggle("placing-waypoints", Boolean(mode));
  elements.status.textContent = mode === "point" ? "Tocca la posizione del punto."
    : mode === "waypoint" ? "Tocca le tappe in ordine, poi applica il collegamento." : "";
}

function pointById(id) {
  return points.find((point) => point.id === id);
}

function editablePoint() {
  const point = pointById(elements.point.value);
  return point?.editable ? point : null;
}

function routeById(id) {
  return routes.find((route) => route.id === id);
}

function labelPoint(point) {
  return point.editable ? point.id.replace(data.pointPrefix, "P") : point.id;
}

function labelRoute(route) {
  return route.id.replace(data.linkPrefix, "Collegamento ");
}

function fillOptions(control, blank, items, label, selection = control.value) {
  control.replaceChildren(new Option(blank, ""));
  for (const item of items) {
    control.add(new Option(label(item), item.id, false, item.id === selection));
  }
}

function decimal(text) {
  return text.trim() === "" ? NaN : Number(text.trim().replace(",", "."));
}

function coordinates(x, y) {
  const left = decimal(x);
  const top = decimal(y);
  if (!Number.isFinite(left) || !Number.isFinite(top) || left < -10 || left > 110 || top < -10 || top > 110) {
    return null;
  }
  return {x: left / 100, y: top / 100};
}

function waypoints() {
  const lines = elements.waypoints.value.split("\n").filter((line) => line.trim());
  if (lines.length > 80) return null;
  const result = lines.map((line) => {
    const pair = line.split(";");
    return pair.length === 2 ? coordinates(pair[0], pair[1]) : null;
  });
  return result.every(Boolean) ? result : null;
}

function pointsFor(route) {
  return [pointById(route.start_point_id), ...route.waypoints, pointById(route.end_point_id)].filter(Boolean);
}

function paint() {
  paintGrid(ctx, data.columns, data.rows);
  for (const path of data.paths) {
    if (data.kind === "network") paintNetworkPath(ctx, path);
    else paintPath(ctx, path.points, "#76989a");
  }
  for (const route of routes) {
    if (route.id !== elements.route.value) paintPath(ctx, pointsFor(route), color, data.kind === "power");
  }
  const start = pointById(elements.start.value);
  const end = pointById(elements.end.value);
  if (start) paintPath(ctx, [start, ...(waypoints() || []), end].filter(Boolean), "#ffdf80", true);
  for (const point of points) {
    paintPoint(ctx, point, point.id === elements.point.value ? "#ffdf80" : color, labelPoint(point));
  }
  const candidate = coordinates(elements.x.value, elements.y.value);
  if (candidate) paintPoint(ctx, candidate, "#ffdf80", "");
}

function readPoint() {
  const point = pointById(elements.point.value);
  elements.x.value = point ? +(point.x * 100).toFixed(3) : "";
  elements.y.value = point ? +(point.y * 100).toFixed(3) : "";
  elements.x.disabled = Boolean(point && !point.editable);
  elements.y.disabled = elements.x.disabled;
  elements.place.disabled = elements.x.disabled;
  elements["apply-point"].disabled = elements.x.disabled;
  elements["remove-point"].disabled = !point?.editable;
  paint();
}

function readRoute() {
  const route = routeById(elements.route.value);
  elements.start.value = route?.start_point_id || "";
  elements.end.value = route?.end_point_id || "";
  elements.waypoints.value = route?.waypoints.map((point) =>
    +(point.x * 100).toFixed(3) + "; " + (+(point.y * 100).toFixed(3))).join("\n") || "";
  if (elements.segment) elements.segment.value = data.segments.includes(route?.segment_id) ? route.segment_id : "";
  elements["remove-route"].disabled = !route;
  paint();
}

function refresh(pointSelection = elements.point.value, routeSelection = elements.route.value) {
  fillOptions(elements.point, "Nuovo punto", points, labelPoint, pointSelection);
  fillOptions(elements.start, "Seleziona un punto", points, labelPoint);
  fillOptions(elements.end, "Seleziona un punto", points, labelPoint);
  fillOptions(elements.route, "Nuovo collegamento", routes, labelRoute, routeSelection);
}

function report(message = "") {
  elements.error.textContent = message;
  elements.error.hidden = !message;
}

function nextId(prefix, items) {
  const existing = new Set(items.map((item) => item.id));
  let index = 1;
  while (existing.has(prefix + index)) index++;
  return prefix + index;
}

elements.point.addEventListener("change", readPoint);
elements.route.addEventListener("change", readRoute);
for (const name of ["x", "y", "start", "end", "waypoints"]) {
  elements[name].addEventListener("input", paint);
}
elements.place.addEventListener("click", () => setMode("point"));
elements.waypoint.addEventListener("click", () => setMode("waypoint"));

canvas.addEventListener("click", (event) => {
  if (!mode) return;
  const point = diagramPosition(canvas, event.clientX, event.clientY);
  if (point.x < -.1 || point.x > 1.1 || point.y < -.1 || point.y > 1.1) {
    report("Scegli una posizione all’interno o vicino alla griglia.");
    return;
  }
  report();
  const x = (point.x * 100).toFixed(1);
  const y = (point.y * 100).toFixed(1);
  if (mode === "point") {
    elements.x.value = x;
    elements.y.value = y;
    setMode("point");
  } else {
    elements.waypoints.value = [elements.waypoints.value.trim(), x + "; " + y].filter(Boolean).join("\n");
  }
  paint();
});

elements["apply-point"].addEventListener("click", () => {
  const position = coordinates(elements.x.value, elements.y.value);
  if (!position) {
    report("Indica due coordinate tra -10% e 110%.");
    return;
  }
  const point = editablePoint();
  if (!point && points.filter((item) => item.editable).length >= 250) {
    report("Il disegno ha già 250 punti liberi.");
    return;
  }
  report();
  const id = point?.id || nextId(data.pointPrefix, points);
  if (point) Object.assign(point, position);
  else points.push({id, ...position, editable: true});
  refresh(id);
  readPoint();
});

elements["remove-point"].addEventListener("click", () => {
  const point = editablePoint();
  if (!point) return;
  if (routes.some((route) => [route.start_point_id, route.end_point_id].includes(point.id))) {
    report("Rimuovi prima i collegamenti che usano questo punto.");
    return;
  }
  report();
  points.splice(points.indexOf(point), 1);
  refresh("");
  readPoint();
});

elements["apply-route"].addEventListener("click", () => {
  const start = elements.start.value;
  const end = elements.end.value;
  const stops = waypoints();
  if (!start || !end || start === end || !stops) {
    report("Scegli due punti distinti e controlla le coordinate delle tappe.");
    return;
  }
  const current = routeById(elements.route.value);
  if (!current && routes.length >= 250) {
    report("Il disegno ha già 250 collegamenti.");
    return;
  }
  report();
  const id = current?.id || nextId(data.linkPrefix, routes);
  const change = {id, start_point_id: start, end_point_id: end, waypoints: stops,
                  segment_id: elements.segment?.value || null};
  if (current) Object.assign(current, change);
  else routes.push(change);
  refresh(elements.point.value, id);
  readRoute();
});

elements["remove-route"].addEventListener("click", () => {
  const route = routeById(elements.route.value);
  if (!route) return;
  report();
  routes.splice(routes.indexOf(route), 1);
  refresh(elements.point.value, "");
  readRoute();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  report();
  form.elements.drawing.value = JSON.stringify({
    points: points.filter((point) => point.editable),
    routes: routes.map((route) => ({
      ...route, segment_id: data.segments.includes(route.segment_id) ? route.segment_id : null,
    })),
  });
  elements.save.disabled = true;
  try {
    const response = await fetch(form.action, {method: "POST", body: new URLSearchParams(new FormData(form))});
    if (response.redirected) {
      const destination = new URL(response.url);
      if (destination.pathname.endsWith("/wiring/edit")) destination.hash = "disegno-libero";
      if (destination.pathname === location.pathname && destination.search === location.search) {
        history.replaceState(null, "", "#disegno-libero");
        location.reload();
      } else {
        location.assign(destination);
      }
    } else {
      const result = await response.json();
      report(typeof result.detail === "string" ? result.detail : "Impossibile salvare il disegno.");
    }
  } catch {
    report("Impossibile salvare il disegno. Riprova.");
  } finally {
    elements.save.disabled = false;
  }
});

refresh();
readPoint();
readRoute();
