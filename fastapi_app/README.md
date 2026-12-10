# Anteprima FastAPI

Dal checkout del branch, avvia l'area commerciale su http://localhost:8000.

```sh
docker compose -f compose.fastapi.yaml up -d --build --wait
```

Per l'archivio riservato, prepara un file locale contenente una password robusta
su una sola riga. Imposta `LED_WALL_ARCHIVE_PASSWORD_FILE` al percorso assoluto
del file. Il file deve essere leggibile dal processo del container (UID 10001).
Il nome utente predefinito è `admin`; puoi cambiarlo con `LED_WALL_ARCHIVE_USER`.

```sh
docker compose -f compose.fastapi.yaml -f compose.fastapi.archive.yaml up -d --build --wait
```

L'archivio si apre su `/panels`. Compose espone l'app solo su loopback.
Per usare l'anteprima via rete configura HTTPS davanti al servizio.
La password rimane fuori dal repository, dall'immagine e dal volume dei dati.

Al primo avvio Alembic crea lo schema SQLite e importa `panel_archive.json`. Per partire da un export
Streamlit, sostituisci quel file nel checkout prima della build e usa un volume
nuovo. Un database già inizializzato conserva i dati esistenti dopo le ricostruzioni.
I profili, incluso il cablaggio eventualmente presente, si possono esportare
in JSON dalla pagina archivio. Per un backup completo ferma il servizio e copia
il file SQLite dal volume `led-wall-fastapi-data` di Compose.

Il calcolatore pubblico espone anche `POST /api/calculate` e la specifica su
`/docs`. La configurazione FastAPI è indipendente dai file di avvio Streamlit.

## Area progetto riservata

Apri `/projects` con lo stesso account locale dell'archivio. Puoi creare
un progetto da zero oppure trasferire i dati dal calcolatore pubblico con
**Area progetto**. Puoi usare le schede Rete e Potenza e i loro editor in bozza prima di salvare.
Le bozze sono temporanee e il progetto viene registrato quando premi **Salva progetto**.
Salva il nome, il cliente, le note e i parametri
del LED wall. Il riepilogo viene ricalcolato quando riapri il progetto.

Alembic aggiunge la tabella dei progetti al database esistente. Conserva lo
stesso volume Compose e l'override della password già configurato.
L'editor dei cablaggi, i PDF tecnici e gli account multiutente sono fasi successive.

## Collaudo

```sh
docker build --target test -f Dockerfile.fastapi -t led-wall-calculator:fastapi-test .
docker run --rm led-wall-calculator:fastapi-test
```
