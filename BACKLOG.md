# LED Wall Calculator — coda sviluppo

## Baseline del branch di prova

Verifica del 12 dicembre 2026 su Python 3.12 e commit `5ea7d2e`.

- Suite principale, `python -m unittest discover -v`: 65 test superati alla ripetizione. Il primo avvio a freddo di Streamlit ha esaurito il timeout di 3 secondi.
- Suite FastAPI, `python -m unittest discover -s tests_fastapi -v`: 20 test superati con accesso a localhost per il test HTTP con riavvio del server.
- Bozza su SQLite temporaneo: scrittura e incremento della revisione riusciti. Revisione superata e bozza scaduta hanno restituito rispettivamente 409 e 404, preservando il cablaggio salvato.
- PDF del preventivo: generazione diretta riuscita. La suite FastAPI ha verificato anche l'export del PDF di cablaggio.
- Misura locale su 200 campioni dopo il riscaldamento. `calculate()` su un wall da 4 m: mediana e p95 circa 0,005 ms. `save_wiring()` con schema minimo e SQLite temporaneo: mediana 0,497 ms, p95 0,969 ms. Le misure riguardano le singole funzioni.

## Verifica su FastAPI V2

- Rimosse le dipendenze e le risorse della precedente interfaccia. Il collaudo usa un ambiente con le sole dipendenze FastAPI e il client di test.
- Accorpata la verifica della revisione dei tre editor. Il controllo nella transazione di scrittura resta attivo. Verificati sia il conflitto di revisione sia la scadenza.
- Aggiunto il preventivo PDF come download da un progetto salvato per gli account con accesso PDF. La prima versione usa prezzo unitario dei cabinet e importi facoltativi per controller e installazione.
- Passati 62 test unitari e 21 test FastAPI, incluso il riavvio del server. Il client di test ha emesso un avviso di deprecazione per httpx.
- Misure locali in-process con TestClient, sessione autenticata, SQLite temporaneo e wall da 6 × 3 m. Su 50 richieste per flusso dopo il riscaldamento, il calcolo ha avuto mediana 0,79 ms e p95 1,08 ms. L’aggiornamento della potenza di una bozza ha avuto mediana 2,38 ms e p95 3,80 ms.

## In coda

1. **Preventivi.** Valutare se aggiungere al modulo servizi, accessori e condizioni commerciali già rappresentabili dal generatore.
2. **Prestazioni in ambiente di prova.** Ripetere le misure via rete con schemi più grandi e utenti concorrenti prima di decidere modifiche prestazionali.
3. **Client di test.** Verificare la compatibilità con il client consigliato da Starlette, separatamente dalle modifiche a V2.

Prima del merge, rivedere il diff e provare il download del preventivo da un progetto di test in browser.
