import {diagramPaths, paintGrid, paintWiringPaths} from "./wiring_diagram.js?v=shared-project";

const canvas = document.querySelector("#wall-wiring-overview");
const data = JSON.parse(document.querySelector("#wall-diagram-data").textContent);
const ctx = canvas.getContext("2d");
paintGrid(ctx, data.columns, data.rows);
paintWiringPaths(ctx, diagramPaths(data));

const links = [...document.querySelectorAll('.wiring-navigation a[href^="#"]')];
const panes = [...document.querySelectorAll(".wiring-pane")];

const summaryPanes = ["rete", "potenza"];

function activate(paneId) {
  const activeSection = summaryPanes.includes(paneId) ? "riepilogo" : paneId;
  for (const link of links) {
    if (link.hash === "#" + activeSection) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
  for (const pane of panes) {
    pane.hidden = pane.id !== paneId && !(paneId === "riepilogo" && summaryPanes.includes(pane.id));
  }
}

for (const link of links) {
  link.addEventListener("click", (event) => {
    if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (location.hash !== link.hash) history.pushState(null, "", link.hash);
    activate(link.hash.slice(1));
  });
}
function activateFromUrl() {
  const view = location.hash.slice(1) || new URLSearchParams(location.search).get("view");
  activate(view === "riepilogo" || panes.some((pane) => pane.id === view) ? view : "panoramica");
}
activateFromUrl();
window.addEventListener("hashchange", activateFromUrl);
window.addEventListener("popstate", activateFromUrl);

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
  const powerEndpoint = powerForm.getAttribute("action");
  const cabinet = powerForm.elements.power;
  const wall = powerForm.elements.wall_power;
  const source = powerForm.elements.power_source;
  const status = document.querySelector("#power-update-status");
  const wattsFormat = new Intl.NumberFormat("it-IT", {maximumFractionDigits: 2});
  const readableWatts = (watts) => watts == null ? "—" : wattsFormat.format(watts) + " W";
  let timer;
  let saving;
  let dirty = false;

  function savePower() {
    clearTimeout(timer);
    timer = undefined;
    if (!saving && dirty) saving = sendPower().finally(() => { saving = undefined; });
    return saving || Promise.resolve(true);
  }

  async function sendPower() {
    try {
      while (dirty) {
        const basis = source.value === "wall" ? wall : cabinet;
        if (basis.value === "" || !basis.validity.valid) {
          status.textContent = "Inserisci una potenza tra zero e il massimo consentito.";
          return false;
        }
        dirty = false;
        status.textContent = "Aggiornamento…";
        const response = await fetch(powerEndpoint, {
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
        status.textContent = "Potenza salvata.";
      }
      return true;
    } catch {
      dirty = true;
      status.textContent = "Potenza non salvata. Controlla il valore e riprova.";
      return false;
    }
  }

  function sync(from, to, factor, key) {
    source.value = key;
    dirty = true;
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
  powerForm.addEventListener("submit", (event) => {
    event.preventDefault();
    dirty = true;
    savePower();
  });

  function showPowerError() {
    history.replaceState(null, "", "#panoramica");
    activate("panoramica");
    status.scrollIntoView({block: "nearest"});
  }

  for (const form of [matrixForm, document.querySelector(".wiring-draft-save")].filter(Boolean)) {
    form.addEventListener("submit", async (event) => {
      if (!saving && !dirty) return;
      event.preventDefault();
      const submitter = event.submitter;
      if (await savePower()) form.requestSubmit(submitter);
      else showPowerError();
    });
  }
  for (const link of document.querySelectorAll("[data-wiring-editor-link], #print-wiring-pdf")) {
    link.addEventListener("click", async (event) => {
      if (!saving && !dirty) return;
      if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      if (await savePower()) location.assign(link.href);
      else showPowerError();
    });
  }
  cabinet.addEventListener("input", () => sync(cabinet, wall, count, "cabinet"));
  wall.addEventListener("input", () => sync(wall, cabinet, 1 / count, "wall"));
}
