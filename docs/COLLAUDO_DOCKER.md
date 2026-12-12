# LED Wall Calculator: collaudo Docker

**Ambito** — ramo `v2`, applicazione Docker/FastAPI. Per configurazione,
archivio e credenziali locali, vedi il [README FastAPI](../fastapi_app/README.md).

## Scheda della sessione

- **Data:** 12 dicembre 2026.
- **Commit applicativo collaudato e rilasciato:** `522cd54495694eb9180fd9d4a92812136660cc7e`.
- **Ambiente:** Docker Desktop su macOS, engine Docker 29.10.1 arm64, Docker Compose 5.8.1.
- **8012 — accettazione:** progetto Compose `ledwall-v2-acceptance`, con immagine, volume SQLite e dati di prova separati.
- **8000 — post-rilascio:** progetto Compose `led-wall-fastapi-preview`, con il volume SQLite preesistente. Prima dell'aggiornamento sono stati conservati un backup SQLite verificato e l'immagine precedente per il rollback.
- **Esito finale:** **GO. Rilascio verificato e chiuso.**

Usare un checkout pulito di `v2`, un progetto Compose e un volume separati e dati fittizi. Verificare che la porta di prova sia libera. Non usare dati di produzione, non mettere password nel repository e non usare `down -v` durante il collaudo.

## 1. Build, test e avvio

Dalla radice del repository:

```sh
git status --short --branch
git rev-parse HEAD
docker version
docker compose version
docker build --target test -f Dockerfile.fastapi -t led-wall-calculator:collaudo-test .
docker run --rm led-wall-calculator:collaudo-test
```

Per collaudare anche l'area riservata, impostare `LED_WALL_ARCHIVE_PASSWORD_FILE` al percorso assoluto di un file di prova, come indicato nel README. Sostituire il suffisso del progetto Compose con uno univoco se il nome è già in uso. Usa un override Compose per assegnare
un tag immagine distinto da quello del servizio attivo.

```sh
export LED_WALL_PORT=8012
export COMPOSE_PROJECT_NAME=ledwall-collaudo
docker compose -f compose.fastapi.yaml -f compose.fastapi.archive.yaml up -d --build --wait
docker compose -f compose.fastapi.yaml -f compose.fastapi.archive.yaml ps
curl -fsS "http://127.0.0.1:${LED_WALL_PORT}/healthz"
```

Il container deve risultare sano, la pagina iniziale deve aprirsi e `/healthz` deve rispondere con successo. In caso di errore raccogliere i log senza credenziali o dati personali.

## 2. Esiti delle prove

| ID | Prova | 8012 — accettazione | 8000 — post-rilascio |
| --- | --- | --- | --- |
| D01 | Build, test e avvio | **PASS.** 21 test FastAPI nella build Docker e 62 test unitari. Container sano, `/healthz` OK. | **PASS.** Container aggiornato e sano, `/healthz` OK. |
| D02 | Commerciale pubblica e stima | **PASS.** Da Chrome in incognito, il calcolatore si apre direttamente. Per 6 × 2,5 m ha mostrato 12 × 5 cabinet e 2400 × 1000 px. | **PASS.** Home Commerciale e API verificate senza sessione. Stessa stima per il campione. |
| D03 | Accesso alle aree riservate | **PASS.** In incognito Progetti e Archivio reindirizzano al login. Con l'account di prova l'accesso funziona. | **PASS.** Reindirizzamento al login senza sessione. Dopo il login erano visibili 4 progetti e 3 profili pannello preesistenti. |
| D04 | Bozza, cablaggio e salvataggio | **PASS.** Progetto di prova salvato e riaperto con potenza di 240 W per cabinet e tracciato S1 su due cabinet. | Prova di scrittura eseguita sulla 8012. |
| D05 | Persistenza dopo ricreazione | **PASS.** Dopo la ricreazione del container sullo stesso volume, il progetto e il tracciato S1 erano ancora disponibili. | **PASS.** Dopo l'aggiornamento, il servizio usa il volume preesistente e i dati salvati sono visibili. |
| D06 | PDF tecnico | **PASS.** Export verificato come PDF di tre pagine dal progetto salvato con S1. Verifica funzionale, senza revisione visiva dell'impaginazione. | Prova eseguita sulla 8012. |
| D07 | Export JSON dell'archivio | **PASS.** Export autenticato scaricabile e JSON leggibile con i profili. | Archivio caricato dopo il login. Verifica dell'export eseguita sulla 8012. |
| D08 | Preventivo PDF | **PASS.** Generazione dal progetto di prova e download PDF verificati via HTTP. | **PASS.** Download dal browser aperto e verificato: due pagine e prezzo unitario di prova di 125,50 €. |
| D09 | Indicatore Docker/GitHub | **PASS.** In incognito, indicatore visibile con stato del servizio e data del commit di `v2`. | **PASS.** Indicatore e risposta di `/deployment-status` verificati dopo l'aggiornamento. |

Per D05 usare `docker compose -f compose.fastapi.yaml -f compose.fastapi.archive.yaml down`, **senza** `-v`, poi ripetere l'avvio con lo stesso nome progetto e volume. Se una funzione non rientra nella versione da certificare, segnare **N/A** e motivarlo; non trattarla come superata.

## 3. Decisione e ripresa

Per ogni prova registrare **PASS**, **FAIL** o **N/A** con evidenza essenziale. **GO** solo se tutte le prove applicabili risultano PASS e non ci sono anomalie bloccanti. In caso di FAIL riportare cosa non ha funzionato, il commit e l'evidenza, poi ripetere la prova dopo la correzione.

Alla ripresa: leggere questa scheda e il README FastAPI, ripartire dalla prima prova aperta e registrare il commit effettivamente testato. Nuove funzioni e correzioni proseguono solo su `v2`.
