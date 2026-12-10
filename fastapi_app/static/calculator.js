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

if (form.getAttribute("action") === "/") {
  let timer;
  let request;
  let sequence = 0;
  function scheduleCalculation() {
    clearTimeout(timer);
    request?.abort();
    const current = ++sequence;
    const status = document.querySelector("#recalculation-status");
    if (!form.checkValidity()) {
      status.textContent = "Controlla i valori inseriti. Il riepilogo mostra l’ultimo calcolo valido.";
      return;
    }
    status.textContent = "Aggiornamento…";
    timer = setTimeout(async () => {
      request = new AbortController();
      try {
        const response = await fetch("/", {
          method: "POST", body: new URLSearchParams(new FormData(form)), signal: request.signal,
        });
        const page = new DOMParser().parseFromString(await response.text(), "text/html");
        if (current !== sequence) return;
        const summary = page.querySelector("#wall-summary");
        if (!summary) throw new Error("Riepilogo assente");
        document.querySelector("#wall-summary").replaceWith(summary);
        summary.querySelector("#recalculation-status").textContent =
          page.querySelector(".notice[role=alert]")?.textContent || "";
        paintSummary();
      } catch (error) {
        if (current === sequence && error.name !== "AbortError") {
          status.textContent = "Aggiornamento non riuscito. Riprova con Calcola.";
        }
      }
    }, 350);
  }
  form.addEventListener("input", scheduleCalculation);
  form.addEventListener("change", scheduleCalculation);
}
