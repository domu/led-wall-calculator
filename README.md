# LED Wall Calculator

Applicazione Streamlit per dimensionare un LED wall e consultare la configurazione delle matrici NovaStar della serie MCTRL.

## Manuale utente

La guida A4 è disponibile in [PDF](docs/manuale_utente.pdf). Per rigenerarla dopo
aver aggiornato i contenuti, esegui:

```powershell
python docs/genera_manuale_utente.py
```

## Avvio in locale

```powershell
python -m pip install -r requirements.txt
python -m streamlit run led_calculator.py
```

## Test

```powershell
python -m unittest -v
```

## Versione applicazione

La versione corrente è definita in `app_version.py` e mostrata nella barra laterale.
Aggiorna `APP_VERSION` seguendo Semantic Versioning quando pubblichi una nuova release.

## Aspetto

L'interfaccia supporta i temi chiaro e scuro. Scegli la modalità dal menu in alto a destra,
in `Settings` → `Appearance`.

## Deploy su Streamlit Community Cloud

Collega questo repository GitHub a Streamlit Community Cloud e seleziona `led_calculator.py` come file principale.
Il file `app.py` rimane come entrypoint compatibile per deployment Cloud già configurati su quel nome.
Il catalogo mostrato è limitato ai prodotti MCTRL presenti nella categoria ufficiale NovaStar:
https://www.novastar.tech/product/product.html?catid=2

## Archivio pannelli

I profili dei pannelli sono conservati in `panel_archive.json` e includono nome, produttore,
progetto, numero di pannelli orizzontali e verticali, dimensioni, pixel pitch e assorbimento
massimo per pannello in Watt. L'app permette di aggiungere, modificare e duplicare i profili,
oltre a scaricare l'archivio aggiornato. Il consumo totale del progetto è calcolato dai conteggi
salvati e dall'assorbimento per pannello. Su Streamlit Community Cloud, sostituire il file nel
repository e pubblicare la modifica per conservarla tra i deploy.

La scheda Layout mantiene visibili la mappa LED e la configurazione della matrice MCTRL, mentre la
colonna dei controlli di rete e alimentazione scorre indipendentemente. La matrice resta esterna
allo schema LED. I segmenti di rete ricevono automaticamente gli ID S1, S2,
S3…; ogni porta Ethernet o ottica viene collegata a un segmento esistente tramite selezione, con
servizio M (Main/primaria) o B (backup). Ogni pannello può appartenere a un solo segmento e non è
disponibile per quelli successivi. Le due reti seguono la stessa sequenza di pannelli.
L'ingresso dei segmenti di rete e alimentazione si sceglie dall'elenco dei pannelli; per la rete
resta disponibile anche la selezione diretta sul layout. I punti sorgente di corrente si aggiungono
scegliendo un pannello: il punto viene disegnato al centro e il pannello non è più disponibile per un
altro punto sorgente. Rete e alimentazione hanno controlli indipendenti. Per entrambi i tipi di
segmento, l'ordine in cui vengono selezionati i pannelli determina il percorso del cavo; il pannello
di ingresso viene portato all'inizio mantenendo l'ordine relativo degli altri pannelli. I segmenti
elettrici (AC1, AC2…) partono da un punto sorgente e percorrono i pannelli selezionati; un pannello
può appartenere a un solo segmento elettrico, indipendentemente da quello di rete. Il layout mostra
in anteprima il tracciato nell'ordine dei pannelli selezionati,
anche prima di salvare il segmento e senza porte assegnate alla rete. Il cablaggio viene salvato nel
profilo progetto insieme al layout. La tabella Ethernet mostra pixel assegnati, residui e percentuale
di utilizzo per porta; oltre 650.000 pixel viene mostrato un avviso senza bloccare la configurazione.

Lo schema supporta zoom da 000 a 100 con selettore numerico compatto e allineato a destra, sotto il
disegno. Su schermi desktop resta centrato verticalmente mentre si scorrono i controlli. Offre un
unico PDF vettoriale A4 orizzontale con una pagina di layout e, quando configurati, pagine separate
per lo schema di rete e quello di corrente, in quest'ordine. Ogni pagina di cablaggio mostra solo
le informazioni e i tracciati del relativo impianto. Il nome del PDF usa il progetto selezionato e
un suffisso numerico univoco. Le pagine includono il copyright Davide Pedretti Biagioni.
Il riepilogo iniziale mostra anche il layout del wall; la prima pagina del PDF riporta configurazione,
specifiche del pannello e assorbimento. I segmenti di corrente e rete condividono la selezione dei
pannelli, dell'ingresso e le operazioni di modifica/eliminazione. La corrente è
visualizzata in rosso, la rete in azzurro (Main continua, Backup tratteggiata).
Le posizioni dei pannelli sono generate come dati strutturati in `wall_layout.py`; le proporzioni
dei riquadri rispecchiano le dimensioni fisiche del pannello selezionato.
