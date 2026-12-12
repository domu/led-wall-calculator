const containerStatus = document.querySelector("#deployment-containers");
const commitStatus = document.querySelector("#deployment-commit");
const developmentDot = document.querySelector("#development-dot");
const releaseVersion = document.querySelector("#deployment-version");
const dockerStates = {
  running: "In esecuzione", exited: "Arrestato", created: "Creato",
  paused: "In pausa", restarting: "In riavvio", dead: "Terminato",
};
const dockerHealth = { healthy: "operativo", unhealthy: "non operativo", starting: "in avvio" };
const commitDateFormat = new Intl.DateTimeFormat("it-IT", { dateStyle: "short", timeStyle: "short" });

async function refreshDeployment() {
  try {
    const response = await fetch("/deployment-status", { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const status = await response.json();
    containerStatus.textContent = status.containers
      ? status.containers.map(item => {
          const health = dockerHealth[item.health];
          return `${item.service}: ${dockerStates[item.state] ?? item.state}${health ? ` (${health})` : ""}`;
        }).join(" · ")
      : "Stato container non disponibile";
    const timestamp = Date.parse(status.committed_at);
    if (Number.isFinite(timestamp)) {
      const hours = Math.max(0, Date.now() - timestamp) / 3600000;
      const age = hours < 1 ? "recent" : hours < 24 ? "today" : "older";
      const label = { recent: "meno di un’ora fa", today: "meno di un giorno fa", older: "almeno un giorno fa" };
      developmentDot.dataset.age = age;
      commitStatus.textContent = `Ultimo commit GitHub (${status.branch}) · ${commitDateFormat.format(timestamp)} · ${label[age]}`;
    } else {
      delete developmentDot.dataset.age;
      commitStatus.textContent = "Data dell’ultimo commit GitHub non disponibile";
    }
    releaseVersion.textContent = status.version ? ` · Versione ${status.version}` : "";
  } catch {
    if (containerStatus.textContent === "Stato container in verifica") {
      containerStatus.textContent = "Stato container non disponibile";
      commitStatus.textContent = "Data dell’ultimo commit GitHub non disponibile";
    }
  } finally {
    setTimeout(refreshDeployment, 60000);
  }
}

refreshDeployment();
