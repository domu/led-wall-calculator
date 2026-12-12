# LED Wall Calculator V2

Applicazione FastAPI per dimensionare un LED wall, gestire i profili dei pannelli,
preparare progetti e disegnare i cablaggi di rete e alimentazione.

## Avvio locale

    python -m venv .venv
    source .venv/bin/activate
    python -m pip install -r fastapi_app/requirements.txt
    python -m uvicorn fastapi_app.main:create_app --factory --host 127.0.0.1 --port 8000

Il calcolatore è disponibile su http://127.0.0.1:8000/. Al primo avvio
l'app inizializza il database SQLite da panel_archive.json. Per usare un
database di prova imposta LED_WALL_DB a un percorso separato. Per configurare
l'accesso all'archivio e ai progetti, consulta la [guida FastAPI](fastapi_app/README.md).

## Test

    python -m pip install 'httpx>=0.28,<1'
    python -m unittest discover -v
    python -m unittest discover -s tests_fastapi -v
