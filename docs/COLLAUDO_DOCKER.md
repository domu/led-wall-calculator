# LED Wall Calculator: collaudo Docker

**Ambito:** ramo `v2`, applicazione Docker/FastAPI. Il ramo `main` resta su Streamlit ed è fuori collaudo.  
**Stato iniziale:** da eseguire. Il superamento della CI Python non equivale al collaudo Docker.  
Per configurazione, archivio e credenziali locali: [README FastAPI](../fastapi_app/README.md).

## Scheda della sessione

- Data e operatore:
- Commit effettivamente collaudato (`git rev-parse HEAD`):
- Sistema, architettura, versioni Docker e Compose:
- Porte, nome progetto Compose e dati di prova usati:
- Esito finale: **NON ESEGUITO / GO / NO GO**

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

Per collaudare anche l'area riservata, impostare `LED_WALL_ARCHIVE_PASSWORD_FILE` al percorso assoluto di un file di prova, come indicato nel README. Sostituire il suffisso del progetto Compose con uno univoco se il nome è già in uso.

```sh
export LED_WALL_PORT=8011
export LED_WALL_GIT_VERSION="$(git rev-parse --short HEAD)"
export COMPOSE_PROJECT_NAME=ledwall-collaudo
docker compose -f compose.fastapi.yaml -f compose.fastapi.archive.yaml up -d --build --wait
docker compose -f compose.fastapi.yaml -f compose.fastapi.archive.yaml ps
curl -fsS "http://127.0.0.1:${LED_WALL_PORT}/healthz"
```

Il container deve risultare sano, la pagina iniziale deve aprirsi e `/healthz` deve rispondere con successo. In caso di errore raccogliere i log senza credenziali o dati personali.

## 2. Prove da interfaccia

| ID | Prova | Risultato atteso | Esito / evidenza |
| --- | --- | --- | --- |
| D01 | Build dell'immagine, test automatici e avvio pulito | Test verdi e container sano | Da fare |
| D02 | Calcolatore: usare una configurazione campione con risultati noti | Dimensioni, risoluzione e assorbimento coincidono con l'atteso per i pannelli scelti | Da fare |
| D03 | Area riservata: provare senza sessione, poi con account di test | Accesso negato senza sessione e consentito con credenziali valide | Da fare |
| D04 | Creare un progetto, impostare rete e potenza, salvare e riaprire | Campi e cablaggi salvati restano identici alla riapertura | Da fare |
| D05 | Fermare e ricreare il servizio conservando il volume di prova | Il progetto salvato e il suo cablaggio rimangono disponibili | Da fare |
| D06 | Esportare i PDF tecnici previsti per questa build | File apribili, layout e tracciati leggibili e coerenti con il progetto | Da fare |
| D07 | Esportare un profilo di prova dall'archivio pannelli | JSON apribile con i dati attesi | Da fare |

Per D05 usare `docker compose -f compose.fastapi.yaml -f compose.fastapi.archive.yaml down`, **senza** `-v`, poi ripetere l'avvio con lo stesso nome progetto e volume. Se una funzione non rientra nella versione da certificare, segnare **N/A** e motivarlo; non trattarla come superata.

## 3. Decisione e ripresa

Per ogni prova registrare **PASS**, **FAIL** o **N/A** con evidenza essenziale. **GO** solo se tutte le prove applicabili risultano PASS e non ci sono anomalie bloccanti. In caso di FAIL riportare cosa non ha funzionato, il commit e l'evidenza, poi ripetere la prova dopo la correzione.

Alla ripresa: leggere questa scheda e il README FastAPI, ripartire dalla prima prova aperta e registrare il commit effettivamente testato. Nuove funzioni e correzioni proseguono solo su `v2`.
