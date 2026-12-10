import {paintGrid, paintPath} from "./wiring_diagram.js";

const canvas = document.querySelector("#wall-wiring-overview");
const data = JSON.parse(document.querySelector("#wall-diagram-data").textContent);
const ctx = canvas.getContext("2d");
paintGrid(ctx, data.columns, data.rows);
for (const path of data.network) {
  paintPath(ctx, path.points, "#57cfff", path.role === "B");
}
for (const path of data.power) {
  paintPath(ctx, path.points, "#ff9d89", true);
}

for (const path of data.free || []) {
  paintPath(ctx, path.points, path.kind === "network" ? "#57cfff" : "#ff9d89", path.kind === "power");
}

const tabs = [...document.querySelectorAll(".wiring-tabs a")];
const tabList = document.querySelector(".wiring-tabs");
tabList.setAttribute("role", "tablist");

function activate(tab, changeUrl = false) {
  for (const link of tabs) {
    const active = link === tab;
    const pane = document.getElementById(link.hash.slice(1));
    link.setAttribute("role", "tab");
    link.setAttribute("aria-selected", String(active));
    link.setAttribute("aria-controls", pane.id);
    link.tabIndex = active ? 0 : -1;
    pane.setAttribute("role", "tabpanel");
    pane.setAttribute("aria-labelledby", link.id);
    pane.hidden = !active;
  }
  if (changeUrl && tab.hash !== location.hash) {
    history.replaceState(null, "", tab.hash);
  }
}

for (const [index, tab] of tabs.entries()) {
  tab.addEventListener("click", (event) => {
    event.preventDefault();
    activate(tab, true);
  });
  tab.addEventListener("keydown", (event) => {
    const options = {ArrowRight: (index + 1) % tabs.length, ArrowLeft: (index + tabs.length - 1) % tabs.length,
                     Home: 0, End: tabs.length - 1};
    if (!(event.key in options)) return;
    event.preventDefault();
    const next = tabs[options[event.key]];
    activate(next, true);
    next.focus();
  });
}
function activateFromUrl() {
  activate(tabs.find((tab) => tab.hash === location.hash) || tabs[0]);
}
activateFromUrl();
window.addEventListener("hashchange", activateFromUrl);

const cabinetDialog = document.querySelector("#cabinet-list-dialog");
const cabinetContent = document.querySelector("#cabinet-list-content");
for (const button of document.querySelectorAll("[data-cabinet-list]")) {
  button.addEventListener("click", () => {
    cabinetContent.replaceChildren(button.nextElementSibling.content.cloneNode(true));
    cabinetDialog.showModal();
  });
}

const powerForm = document.querySelector(".overview-power-form");
if (powerForm) {
  const count = Number(powerForm.dataset.cabinetCount);
  const cabinet = powerForm.elements.power;
  const wall = powerForm.elements.wall_power;
  const source = powerForm.elements.power_source;
  function sync(from, to, factor, key) {
    source.value = key;
    to.value = from.value === "" || !from.validity.valid ? ""
      : Number((from.valueAsNumber * factor).toPrecision(12)).toString();
  }
  cabinet.addEventListener("input", () => sync(cabinet, wall, count, "cabinet"));
  wall.addEventListener("input", () => sync(wall, cabinet, 1 / count, "wall"));
}
