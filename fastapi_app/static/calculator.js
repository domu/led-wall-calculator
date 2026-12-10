const form = document.querySelector("#wall-form");
const products = JSON.parse(document.querySelector("#product-data").textContent);
const native = form.elements.native;
const nativeFields = document.querySelector("#native-fields");

function showNativeFields() {
  nativeFields.hidden = !native.checked;
  for (const input of nativeFields.querySelectorAll("input")) {
    input.required = native.checked;
  }
}

native.addEventListener("change", () => {
  if (native.checked && !form.elements.px.value && !form.elements.py.value) {
    const pitch = Number(form.elements.pitch.value);
    form.elements.px.value = Math.max(1, Math.round(Number(form.elements.cw.value) / pitch));
    form.elements.py.value = Math.max(1, Math.round(Number(form.elements.ch.value) / pitch));
  }
  showNativeFields();
});
showNativeFields();

form.elements.preset.addEventListener("change", () => {
  const product = products[form.elements.preset.value];
  if (!product) return;
  for (const [field, value] of Object.entries({
    cw: product.width, ch: product.height, pitch: product.pitch,
    environment: product.environment, maintenance: product.maintenance,
  })) {
    form.elements[field].value = value;
  }
  native.checked = false;
  form.elements.px.value = "";
  form.elements.py.value = "";
  showNativeFields();
});

function paintSummary() {
  const stamp = document.querySelector(".calculated-at");
  if (stamp) {
    stamp.textContent = new Intl.DateTimeFormat("it-IT", {
      dateStyle: "short", timeStyle: "medium",
    }).format(new Date(stamp.dateTime));
  }
  const canvas = document.querySelector("#comparison");
  if (!canvas) return;
  const wall = JSON.parse(document.querySelector("#wall-data").textContent);
  const shapes = [
    { width: wall.width, height: wall.height, label: "LED wall", color: "#68e5bb" },
    ...wall.monitors.map((monitor) => ({
      width: monitor.width, height: monitor.height, label: `${monitor.inches}″`, color: "#b9c9d6",
    })),
  ].sort((a, b) => b.width * b.height - a.width * a.height);
  const scale = Math.min(
    580 / Math.max(...shapes.map((shape) => shape.width)),
    270 / Math.max(...shapes.map((shape) => shape.height)),
  );
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#152532";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.font = "14px system-ui";
  ctx.textAlign = "right";
  for (const { width, height, label, color } of shapes) {
    const w = width * scale;
    const h = height * scale;
    ctx.strokeStyle = ctx.fillStyle = color;
    ctx.strokeRect(24, 288 - h, w, h);
    if (w >= 45 && h >= 20) ctx.fillText(label, 19 + w, 305 - h, w - 8);
  }
}


paintSummary();

let timer;
let request;
let sequence = 0;
const calculationFields = new Set([
  "preset", "environment", "maintenance", "width", "height", "cw", "ch", "pitch",
  "mode", "native", "px", "py", "power", "fraction", "hours", "tariff",
]);

function scheduleCalculation(event) {
  if (!calculationFields.has(event.target.name)) return;
  clearTimeout(timer);
  request?.abort();
  const current = ++sequence;
  const status = document.querySelector("#recalculation-status");
  const invalid = [...form.elements].some((field) =>
    calculationFields.has(field.name) && field.willValidate && !field.validity.valid);
  if (invalid) {
    status.textContent = "Controlla i valori inseriti. Il riepilogo mostra l’ultimo calcolo valido.";
    return;
  }
  status.textContent = "Aggiornamento…";
  timer = setTimeout(async () => {
    request = new AbortController();
    try {
      const inputs = new URLSearchParams();
      for (const [name, value] of new FormData(form)) {
        if (calculationFields.has(name)) inputs.append(name, value);
      }
      const response = await fetch("/", {
        method: "POST", headers: {"X-LED-Partial": "summary", "Cache-Control": "no-cache"},
        body: inputs, signal: request.signal,
      });
      const page = new DOMParser().parseFromString(await response.text(), "text/html");
      if (current !== sequence) return;
      const summary = page.querySelector("#wall-summary");
      if (!summary) throw new Error("Riepilogo assente");
      document.querySelector("#wall-summary").replaceWith(summary);
      paintSummary();
    } catch (error) {
      if (current === sequence && error.name !== "AbortError") {
        status.textContent = "Aggiornamento non riuscito. Riprova con Calcola.";
      }
    }
  }, 300);
}

form.addEventListener("input", scheduleCalculation);
form.addEventListener("change", scheduleCalculation);
