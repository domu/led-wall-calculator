const form = document.querySelector("#wiring-editor");
const data = JSON.parse(document.querySelector("#wiring-data").textContent);
const cabinetButtons = [...document.querySelectorAll("[data-cabinet]")];
const canvas = document.querySelector("#wiring-preview");
const ctx = canvas.getContext("2d");

function panelIds() {
  return form.elements.panels.value.toUpperCase().split(/[\s,]+/).filter(Boolean);
}

function drawPath(points, color, dashed = false) {
  if (!points.length) return;
  const screen = (point) => [28 + point.x * 584, 24 + point.y * 312];
  ctx.beginPath();
  ctx.setLineDash(dashed ? [8, 4] : []);
  ctx.strokeStyle = ctx.fillStyle = color;
  ctx.lineWidth = 3;
  points.forEach((point, index) => {
    const [x, y] = screen(point);
    if (index) ctx.lineTo(x, y);
    else ctx.moveTo(x, y);
  });
  ctx.stroke();
  const [x, y] = screen(points[0]);
  ctx.beginPath();
  ctx.arc(x, y, 4, 0, Math.PI * 2);
  ctx.fill();
}

function updateSelection() {
  const ids = panelIds();
  const selected = new Set(ids);
  for (const button of cabinetButtons) {
    button.setAttribute("aria-pressed", selected.has(button.dataset.cabinet));
  }
  ctx.fillStyle = "#132b2c";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.strokeStyle = "#517174";
  ctx.lineWidth = 1;
  ctx.setLineDash([]);
  for (let column = 0; column <= data.columns; column++) {
    const x = 28 + column * 584 / data.columns;
    ctx.beginPath(); ctx.moveTo(x, 24); ctx.lineTo(x, 336); ctx.stroke();
  }
  for (let row = 0; row <= data.rows; row++) {
    const y = 24 + row * 312 / data.rows;
    ctx.beginPath(); ctx.moveTo(28, y); ctx.lineTo(612, y); ctx.stroke();
  }
  for (const path of data.paths) {
    if (path.segment_id !== data.selected) drawPath(path.points, "#a9c1c2", path.role === "B");
  }
  const points = ids.map((id) => {
    const match = /^P(\d+)-(\d+)$/.exec(id);
    return match && {x: (Number(match[2]) - .5) / data.columns, y: (Number(match[1]) - .5) / data.rows};
  }).filter(Boolean);

  const numeric = (value) => Number(value.trim().replace(",", "."));
  const stops = form.elements.waypoints.value.split("\n").flatMap((line) => {
    const pair = line.split(";");
    if (pair.length !== 2 || pair.some((value) => !value.trim() || !Number.isFinite(numeric(value)))) return [];
    return [{x: numeric(pair[0]) / 100, y: numeric(pair[1]) / 100}];
  });
  const x = form.elements.source_x.value;
  const y = form.elements.source_y.value;
  const source = data.sources.find((point) => point.id === form.elements.source?.value)
    || (x && y ? {x: numeric(x) / 100, y: numeric(y) / 100} : null);
  const draft = source ? [source, ...stops, ...points] : [...stops, ...points];
  drawPath(draft, data.kind === "network" ? "#57cfff" : "#ff9d89");
}

for (const button of cabinetButtons) {
  button.addEventListener("click", () => {
    const id = button.dataset.cabinet;
    const ids = panelIds();
    form.elements.panels.value = (ids.includes(id) ? ids.filter((panel) => panel !== id) : [...ids, id]).join(" ");
    updateSelection();
  });
}
form.elements.panels.addEventListener("input", updateSelection);

if (data.kind === "network") {
  function loadPorts(initial) {
    const controller = data.controllers[form.elements.controller.value];
    for (const select of form.querySelectorAll("[data-port]")) {
      const current = initial ? data[select.name] : select.value;
      select.replaceChildren(new Option("Non assegnata", ""));
      if (!controller) continue;
      for (const [kind, label] of [["ethernet", "ETH"], ["optical", "OPT"]]) {
        for (let port = 1; port <= controller[kind + "_ports"]; port++) {
          const value = kind + ":" + port;
          select.add(new Option(label + " " + port, value, false, value === current));
        }
      }
    }
  }
  form.elements.controller.addEventListener("change", () => loadPorts(false));
  loadPorts(true);
}
updateSelection();

const waypointTool = document.querySelector("#wiring-add-waypoint");
waypointTool.addEventListener("click", () => {
  const active = waypointTool.getAttribute("aria-pressed") !== "true";
  waypointTool.setAttribute("aria-pressed", active);
  waypointTool.textContent = active ? "Termina aggiunta tappe" : "Aggiungi tappe dalla mappa";
  canvas.classList.toggle("placing-waypoints", active);
});
canvas.addEventListener("click", (event) => {
  if (waypointTool.getAttribute("aria-pressed") !== "true") return;
  const bounds = canvas.getBoundingClientRect();
  const x = ((event.clientX - bounds.left) * canvas.width / bounds.width - 28) / 584 * 100;
  const y = ((event.clientY - bounds.top) * canvas.height / bounds.height - 24) / 312 * 100;
  const field = form.elements.waypoints;
  field.value = [field.value.trim(), x.toFixed(1) + "; " + y.toFixed(1)].filter(Boolean).join("\n");
  updateSelection();
});
for (const name of ["waypoints", "source_x", "source_y", "source"]) {
  form.elements[name]?.addEventListener("input", updateSelection);
}
