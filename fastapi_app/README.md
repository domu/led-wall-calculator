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

## Collaudo

```sh
docker build --target test -f Dockerfile.fastapi -t led-wall-calculator:fastapi-test .
docker run --rm led-wall-calculator:fastapi-test
```
