# LED Wall Calculator

Applicazione Streamlit per dimensionare un LED wall e consultare la configurazione delle matrici NovaStar della serie MCTRL.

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
L'ingresso può essere scelto dall'elenco o cliccando il pannello sul layout. Rete e alimentazione
hanno controlli indipendenti. I segmenti supportano i preset lineare orizzontale, lineare verticale
e serpentina dal basso verso l'alto, definiti in `wiring_plan.py`. I segmenti elettrici (AC1, AC2…)
partono da un punto sorgente e percorrono i pannelli selezionati; un pannello può appartenere a un
solo segmento elettrico, indipendentemente da quello di rete. Il cablaggio viene salvato nel profilo
progetto insieme al layout. La tabella Ethernet mostra pixel assegnati, residui e percentuale di
utilizzo per porta; oltre 650.000 pixel viene mostrato un avviso senza bloccare la configurazione.

Lo schema supporta zoom da 000 a 100 con selettore numerico compatto e allineato a destra, sotto il
disegno. Su schermi desktop resta centrato verticalmente mentre si scorrono i controlli. Offre due PDF
vettoriali A4 orizzontali distinti: uno del solo layout e uno dello schema cablaggi. Entrambi
includono il copyright Davide Pedretti Biagioni. Il PDF cablaggi riporta i percorsi elettrici e di
rete, il modello MCTRL e le porte assegnate come Main e Backup.
Le posizioni dei pannelli sono generate come dati strutturati in `wall_layout.py`; le proporzioni
dei riquadri rispecchiano le dimensioni fisiche del pannello selezionato.
