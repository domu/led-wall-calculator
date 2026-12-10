import {paintGrid, paintWiringPaths} from "./wiring_diagram.js?v=separate-paths";

const canvas = document.querySelector("#wall-wiring-overview");
const data = JSON.parse(document.querySelector("#wall-diagram-data").textContent);
const ctx = canvas.getContext("2d");
paintGrid(ctx, data.columns, data.rows);
paintWiringPaths(ctx, [
  ...data.network.map((path) => ({...path, dashed: path.role === "B"})),
  ...data.power.map((path) => ({...path, color: "#ff9d89", dashed: true})),
  ...(data.free || []).map((path) => ({
    ...path, color: path.kind === "network" ? "#57cfff" : "#ff9d89", dashed: path.kind === "power",
  })),
]);

const tabs = [...document.querySelectorAll(".wiring-tabs a")];
const tabList = document.querySelector(".wiring-tabs");
tabList.setAttribute("role", "tablist");

const panes = [...document.querySelectorAll(".wiring-pane")];

function activate(paneId, changeUrl = false) {
  const activeTab = tabs.find((tab) => tab.hash === "#" + paneId);
  for (const link of tabs) {
    const active = link === activeTab;
    const pane = document.getElementById(link.hash.slice(1));
    link.setAttribute("role", "tab");
    link.setAttribute("aria-selected", String(active));
    link.setAttribute("aria-controls", pane.id);
    link.tabIndex = link === (activeTab || tabs[0]) ? 0 : -1;
    pane.setAttribute("role", "tabpanel");
    pane.setAttribute("aria-labelledby", link.id);
  }
  for (const pane of panes) pane.hidden = pane.id !== paneId;
  if (changeUrl && "#" + paneId !== location.hash) {
    history.replaceState(null, "", "#" + paneId);
  }
}

for (const [index, tab] of tabs.entries()) {
  tab.addEventListener("click", (event) => {
    event.preventDefault();
    activate(tab.hash.slice(1), true);
  });
  tab.addEventListener("keydown", (event) => {
    const options = {ArrowRight: (index + 1) % tabs.length, ArrowLeft: (index + tabs.length - 1) % tabs.length,
                     Home: 0, End: tabs.length - 1};
    if (!(event.key in options)) return;
    event.preventDefault();
    const next = tabs[options[event.key]];
    activate(next.hash.slice(1), true);
    next.focus();
  });
}
function activateFromUrl() {
  const pane = panes.find((section) => "#" + section.id === location.hash);
  activate(pane?.id || tabs[0].hash.slice(1));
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

const matrixForm = document.querySelector("#matrix-form");
matrixForm.elements.controller.addEventListener("change", () => {
  matrixForm.requestSubmit(document.querySelector("#select-controller"));
});

const powerForm = document.querySelector(".overview-power-form");
if (powerForm) {
  const count = Number(powerForm.dataset.cabinetCount);
  const cabinet = powerForm.elements.power;
  const wall = powerForm.elements.wall_power;
  const source = powerForm.elements.power_source;
  const status = document.querySelector("#power-update-status");
  const wattsFormat = new Intl.NumberFormat("it-IT", {maximumFractionDigits: 2});
  const readableWatts = (watts) => watts == null ? "—" : wattsFormat.format(watts) + " W";
  let timer;
  let saving;
  let pending = false;

  function savePower() {
    pending = true;
    if (!saving) saving = sendPower().finally(() => { saving = undefined; });
    return saving;
  }

  async function sendPower() {
    try {
      while (pending) {
        pending = false;
        const basis = source.value === "wall" ? wall : cabinet;
        if (basis.value === "" || !basis.validity.valid) continue;
        status.textContent = "Aggiornamento…";
        const response = await fetch(powerForm.action, {
          method: "POST", headers: {"X-LED-Overview": "power"},
          body: new URLSearchParams(new FormData(powerForm)),
        });
        if (!response.ok || response.redirected) throw new Error("Aggiornamento non riuscito");
        const result = await response.json();
        for (const revision of document.querySelectorAll('input[name="revision"]')) {
          revision.value = result.revision;
        }
        const total = document.querySelector("[data-wall-watts]");
        if (total) total.textContent = readableWatts(result.total);
        for (const cell of document.querySelectorAll("[data-circuit-watts]")) {
          cell.textContent = readableWatts(result.circuits[cell.dataset.circuitWatts]);
        }
        status.textContent = "Potenza aggiornata.";
      }
    } catch {
      status.textContent = "Potenza non aggiornata. Controlla il valore oppure ricarica la pagina.";
    }
  }

  function sync(from, to, factor, key) {
    source.value = key;
    to.value = from.value === "" || !from.validity.valid ? ""
      : Number((from.valueAsNumber * factor).toPrecision(12)).toString();
    clearTimeout(timer);
    if (from.value !== "" && from.validity.valid) {
      status.textContent = "Modifica in corso…";
      timer = setTimeout(() => { timer = undefined; savePower(); }, 500);
    } else {
      timer = undefined;
      status.textContent = "Inserisci una potenza tra zero e il massimo consentito.";
    }
  }
  function flushPower() {
    if (!timer) return saving;
    clearTimeout(timer);
    timer = undefined;
    return savePower();
  }

  powerForm.addEventListener("submit", (event) => {
    event.preventDefault();
    flushPower();
  });
  matrixForm.addEventListener("submit", async (event) => {
    if (!saving && !timer) return;
    event.preventDefault();
    const submitter = event.submitter;
    await flushPower();
    matrixForm.requestSubmit(submitter);
  });
  document.querySelector("#print-wiring-pdf")?.addEventListener("click", async (event) => {
    if (!saving && !timer) return;
    event.preventDefault();
    const url = event.currentTarget.href;
    await flushPower();
    location.assign(url);
  });
  document.querySelector(".wiring-draft-save")?.addEventListener("submit", async (event) => {
    if (!saving && !timer) return;
    event.preventDefault();
    const publisher = event.currentTarget;
    const submitter = event.submitter;
    await flushPower();
    if (!status.textContent.startsWith("Potenza non aggiornata")) publisher.requestSubmit(submitter);
  });
  cabinet.addEventListener("input", () => sync(cabinet, wall, count, "cabinet"));
  wall.addEventListener("input", () => sync(wall, cabinet, 1 / count, "wall"));
}
