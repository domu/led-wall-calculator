import {diagramPosition, paintGrid, paintNetworkPath, paintPath} from "./wiring_diagram.js?v=network-colors";

const form = document.querySelector("#wiring-editor");
const data = JSON.parse(document.querySelector("#wiring-data").textContent);
const cabinetButtons = [...document.querySelectorAll("[data-cabinet]")];
const canvas = document.querySelector("#wiring-preview");
const ctx = canvas.getContext("2d");

const availableCabinets = new Set(cabinetButtons.filter((button) => !button.disabled)
  .map((button) => button.dataset.cabinet));
const integerFormat = new Intl.NumberFormat("it-IT");
const wattsFormat = new Intl.NumberFormat("it-IT", {maximumFractionDigits: 2});
const percentFormat = new Intl.NumberFormat("it-IT", {style: "percent", maximumFractionDigits: 2});

function showPortLoad(cabinetCount) {
  const pixels = cabinetCount * data.cabinetPixels;
  const usage = percentFormat.format(pixels / data.ethernetCapacity);
  document.querySelector("#circuit-pixels").textContent = integerFormat.format(pixels) + " px";
  document.querySelector("#ethernet-usage").textContent = usage;
  document.querySelector("#ethernet-preview").hidden = Boolean(form.elements.main.value || form.elements.backup.value);
  for (const name of ["main", "backup"]) {
    const port = form.elements[name].value;
    const load = document.querySelector("#" + name + "-load");
    load.hidden = !port;
    load.querySelector("dd").textContent = port.startsWith("ethernet:")
      ? usage : "Capacità non disponibile";
  }
}

function showPowerLoad(cabinetCount) {
  if (data.cabinetWatts > 0) {
    document.querySelector("#line-watts").textContent = wattsFormat.format(cabinetCount * data.cabinetWatts) + " W";
  }
  if (data.cabinetsPerLine > 0) {
    document.querySelector("#line-usage").textContent = percentFormat.format(cabinetCount / data.cabinetsPerLine);
  }
}

function panelIds() {
  return form.elements.panels.value.toUpperCase().split(/[\s,]+/).filter(Boolean);
}

function updateSelection() {
  const selected = new Set(panelIds().filter((id) => availableCabinets.has(id)));
  if (data.kind === "network") showPortLoad(selected.size);
  else showPowerLoad(selected.size);
  for (const button of cabinetButtons) {
    button.setAttribute("aria-pressed", selected.has(button.dataset.cabinet));
  }
  paintGrid(ctx, data.columns, data.rows);
  for (const path of data.paths) {
    if (path.segment_id === data.selected) continue;
    if (data.kind === "network") paintNetworkPath(ctx, path);
    else paintPath(ctx, path.points, "#a9c1c2");
  }
  const points = [...selected].map((id) => {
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
  if (data.kind === "power") {
    paintPath(ctx, draft, "#ff9d89");
  } else {
    if (form.elements.main.value || !form.elements.backup.value) {
      paintNetworkPath(ctx, {points: draft, role: "M", color: data.networkColors.M});
    }
    if (form.elements.backup.value) {
      paintNetworkPath(ctx, {points: points.slice().reverse(), role: "B", color: data.networkColors.B});
    }
  }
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
  const selects = [...form.querySelectorAll("[data-port]")];
  const occupied = new Set(data.paths.filter((path) => path.segment_id !== data.selected)
    .flatMap((path) => {
      const match = /^(ETH|OPT) (\d+)$/.exec(path.port_label);
      return match ? [(match[1] === "ETH" ? "ethernet:" : "optical:") + match[2]] : [];
    }));

  function loadPorts(initial) {
    const controller = data.controllers[form.elements.controller.value];
    const current = Object.fromEntries(selects.map((select) => [
      select.name, initial ? data[select.name] : select.value,
    ]));
    for (const select of selects) {
      const other = select.name === "main" ? current.backup : current.main;
      select.replaceChildren(new Option("Non assegnata", ""));
      if (!controller) continue;
      for (const [kind, label] of [["ethernet", "ETH"], ["optical", "OPT"]]) {
        for (let port = 1; port <= controller[kind + "_ports"]; port++) {
          const value = kind + ":" + port;
          if (!occupied.has(value) && value !== other) {
            select.add(new Option(label + " " + port, value, false, value === current[select.name]));
          }
        }
      }
    }
  }

  for (const select of [form.elements.controller, ...selects]) select.addEventListener("change", () => {
    loadPorts(false);
    updateSelection();
  });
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
  const {x, y} = diagramPosition(canvas, event.clientX, event.clientY);
  const field = form.elements.waypoints;
  field.value = [field.value.trim(), (x * 100).toFixed(1) + "; " + (y * 100).toFixed(1)].filter(Boolean).join("\n");
  updateSelection();
});
for (const name of ["waypoints", "source_x", "source_y", "source"]) {
  form.elements[name]?.addEventListener("input", updateSelection);
}
