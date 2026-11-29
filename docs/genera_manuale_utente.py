from pathlib import Path

import reportlab
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.graphics.barcode.qr import QrCode
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


OUTPUT_PATH = Path(__file__).with_name("manuale_utente.pdf")
FONT_DIRECTORY = Path(reportlab.__file__).parent / "fonts"
CONTACT_VCARD = "\r\n".join(
    [
        "BEGIN:VCARD",
        "VERSION:3.0",
        "N:Biagioni;Davide Pedretti;;;",
        "FN:Davide Pedretti Biagioni",
        "TEL;TYPE=CELL:+393409191257",
        "EMAIL;TYPE=INTERNET:davide.pedrettibiagioni@gmail.com",
        "END:VCARD",
    ]
)

pdfmetrics.registerFont(TTFont("ManualSans", str(FONT_DIRECTORY / "Vera.ttf")))
pdfmetrics.registerFont(
    TTFont("ManualSans-Bold", str(FONT_DIRECTORY / "VeraBd.ttf"))
)
pdfmetrics.registerFont(
    TTFont("ManualSans-Italic", str(FONT_DIRECTORY / "VeraIt.ttf"))
)
pdfmetrics.registerFont(
    TTFont("ManualSans-BoldItalic", str(FONT_DIRECTORY / "VeraBI.ttf"))
)
pdfmetrics.registerFontFamily(
    "ManualSans",
    normal="ManualSans",
    bold="ManualSans-Bold",
    italic="ManualSans-Italic",
    boldItalic="ManualSans-BoldItalic",
)

NAVY = colors.HexColor("#15324B")
BLUE = colors.HexColor("#176B87")
PALE_BLUE = colors.HexColor("#EAF3F7")
PALE_GRAY = colors.HexColor("#F3F5F6")
TEXT = colors.HexColor("#24313A")
MUTED = colors.HexColor("#5B6870")
GRID = colors.HexColor("#D4DEE3")


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            "ManualTitle",
            parent=styles["Title"],
            fontName="ManualSans-Bold",
            fontSize=28,
            leading=33,
            textColor=NAVY,
            alignment=TA_LEFT,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            "ManualSubtitle",
            parent=styles["Normal"],
            fontName="ManualSans",
            fontSize=12,
            leading=17,
            textColor=MUTED,
            spaceAfter=14,
        )
    )
    styles.add(
        ParagraphStyle(
            "ManualHeading",
            parent=styles["Heading1"],
            fontName="ManualSans-Bold",
            fontSize=18,
            leading=22,
            textColor=NAVY,
            spaceBefore=0,
            spaceAfter=9,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "ManualSubheading",
            parent=styles["Heading2"],
            fontName="ManualSans-Bold",
            fontSize=11.5,
            leading=15,
            textColor=BLUE,
            spaceBefore=7,
            spaceAfter=4,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "ManualBody",
            parent=styles["BodyText"],
            fontName="ManualSans",
            fontSize=9.2,
            leading=13,
            textColor=TEXT,
            spaceAfter=5,
            alignment=TA_LEFT,
        )
    )
    styles.add(
        ParagraphStyle(
            "ManualSmall",
            parent=styles["BodyText"],
            fontName="ManualSans",
            fontSize=8,
            leading=10.5,
            textColor=MUTED,
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            "ManualTableHead",
            parent=styles["BodyText"],
            fontName="ManualSans-Bold",
            fontSize=8.2,
            leading=10,
            textColor=colors.white,
        )
    )
    styles.add(
        ParagraphStyle(
            "ManualTable",
            parent=styles["BodyText"],
            fontName="ManualSans",
            fontSize=8.2,
            leading=10.5,
            textColor=TEXT,
        )
    )
    styles.add(
        ParagraphStyle(
            "ManualCalloutTitle",
            parent=styles["BodyText"],
            fontName="ManualSans-Bold",
            fontSize=9.2,
            leading=12,
            textColor=NAVY,
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            "ManualCallout",
            parent=styles["BodyText"],
            fontName="ManualSans",
            fontSize=8.7,
            leading=12,
            textColor=TEXT,
        )
    )
    styles.add(
        ParagraphStyle(
            "ManualCoverLabel",
            parent=styles["Normal"],
            fontName="ManualSans-Bold",
            fontSize=9,
            leading=12,
            textColor=BLUE,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            "ContactName",
            parent=styles["Normal"],
            fontName="ManualSans-Bold",
            fontSize=17,
            leading=22,
            textColor=NAVY,
            alignment=TA_LEFT,
            spaceAfter=9,
        )
    )
    styles.add(
        ParagraphStyle(
            "ContactDetails",
            parent=styles["Normal"],
            fontName="ManualSans",
            fontSize=11,
            leading=17,
            textColor=TEXT,
            alignment=TA_LEFT,
        )
    )
    styles.add(
        ParagraphStyle(
            "ContactNote",
            parent=styles["Normal"],
            fontName="ManualSans",
            fontSize=9,
            leading=13,
            textColor=MUTED,
            alignment=TA_LEFT,
        )
    )
    return styles


STYLES = build_styles()


def paragraph(text, style="ManualBody"):
    return Paragraph(text, STYLES[style])


def bullet(text):
    return Paragraph(f"- {text}", STYLES["ManualBody"])


def heading(text):
    return Paragraph(text, STYLES["ManualHeading"])


def subheading(text):
    return Paragraph(text, STYLES["ManualSubheading"])


def info_box(title, text, width):
    content = [
        Paragraph(title, STYLES["ManualCalloutTitle"]),
        Paragraph(text, STYLES["ManualCallout"]),
    ]
    box = Table([[content]], colWidths=[width])
    box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE_BLUE),
                ("BOX", (0, 0), (-1, -1), 0.6, GRID),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return box


def data_table(rows, widths, header=True):
    formatted = []
    for row_index, row in enumerate(rows):
        style = "ManualTableHead" if header and row_index == 0 else "ManualTable"
        formatted.append([Paragraph(str(cell), STYLES[style]) for cell in row])

    table = Table(formatted, colWidths=widths, repeatRows=1 if header else 0)
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.4, GRID),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        commands.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE_GRAY]),
            ]
        )
    else:
        commands.append(("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, PALE_GRAY]))
    table.setStyle(TableStyle(commands))
    return table


def draw_page(canvas, document):
    canvas.saveState()
    page_width, page_height = A4
    canvas.setStrokeColor(GRID)
    canvas.setLineWidth(0.5)
    canvas.line(18 * mm, 15 * mm, page_width - 18 * mm, 15 * mm)
    canvas.setFont("ManualSans", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        18 * mm,
        10.5 * mm,
        "Copyright © Davide Pedretti Biagioni",
    )
    canvas.drawRightString(
        page_width - 18 * mm,
        10.5 * mm,
        f"Manuale utente | Pagina {document.page}",
    )
    if document.page > 1:
        canvas.setFont("ManualSans-Bold", 7.5)
        canvas.setFillColor(BLUE)
        canvas.drawString(18 * mm, page_height - 12 * mm, "LED WALL CALCULATOR")
        canvas.setStrokeColor(GRID)
        canvas.line(18 * mm, page_height - 14 * mm, page_width - 18 * mm, page_height - 14 * mm)
    canvas.restoreState()


def build_story(doc_width):
    story = [
        Spacer(1, 18 * mm),
        paragraph("GUIDA RAPIDA • VERSIONE APPLICAZIONE 1.7.0", "ManualCoverLabel"),
        paragraph("Manuale utente", "ManualTitle"),
        paragraph(
            "LED Wall Calculator<br/>Configurazione del wall, cablaggio e documentazione PDF",
            "ManualSubtitle",
        ),
        Spacer(1, 5 * mm),
        info_box(
            "A cosa serve",
            "L'applicazione calcola le dimensioni e la risoluzione di un LED wall, "
            "stima l'assorbimento massimo dei pannelli, aiuta a comporre i percorsi "
            "di rete e alimentazione e genera un PDF di progetto.",
            doc_width,
        ),
        Spacer(1, 8 * mm),
        subheading("Flusso di lavoro consigliato"),
        data_table(
            [
                ["Passo", "Operazione"],
                ["1", "Seleziona un profilo pannello oppure inserisci le specifiche nella barra laterale."],
                ["2", "Imposta il numero di pannelli in larghezza e in altezza; controlla il Riepilogo."],
                ["3", "Apri Layout, configura matrice e porte, quindi crea i segmenti di rete."],
                ["4", "Aggiungi i punti sorgente e crea i segmenti di alimentazione, se necessari."],
                ["5", "Salva lo schema in un progetto e scarica il PDF completo."],
            ],
            [15 * mm, doc_width - 15 * mm],
        ),
        Spacer(1, 7 * mm),
        info_box(
            "Nota tecnica",
            "I risultati sono supporto alla configurazione. La stima di potenza usa "
            "l'assorbimento massimo dichiarato per pannello e non include controller, "
            "alimentatori o altre apparecchiature. Verifica sempre i dati del produttore "
            "e fai validare l'impianto da personale qualificato.",
            doc_width,
        ),
        PageBreak(),
        heading("1. Specifiche e profili pannello"),
        paragraph(
            "La barra laterale <b>Specifiche pannello</b> definisce il pannello e la "
            "quantità usata nel calcolo. Quando scegli un profilo salvato, i relativi "
            "valori vengono caricati; con <b>Inserimento manuale</b> puoi impostarli "
            "per la sessione corrente."
        ),
        data_table(
            [
                ["Campo", "Significato"],
                ["Larghezza / altezza (mm)", "Dimensioni fisiche del singolo pannello."],
                ["Pixel Pitch (mm)", "Distanza tra pixel adiacenti, secondo la specifica del pannello."],
                ["Assorbimento massimo per pannello (W)", "Valore massimo dichiarato dal produttore; 0 indica dato non disponibile."],
                ["N. pannelli di base / in altezza", "Numero di pannelli rispettivamente in orizzontale e in verticale."],
            ],
            [55 * mm, doc_width - 55 * mm],
        ),
        subheading("Archivio profili"),
        bullet(
            "<b>Aggiungi un profilo</b>: assegna nome, produttore e progetto associato; "
            "le specifiche correnti vengono salvate nell'archivio."
        ),
        bullet(
            "<b>Modifica o duplica</b>: aggiorna i dati del profilo selezionato oppure "
            "creane una copia con un nuovo nome."
        ),
        bullet(
            "<b>Scarica archivio JSON</b>: esporta i profili. In un'installazione Cloud, "
            "conserva e versiona il JSON aggiornato nel repository per mantenerlo tra i deploy."
        ),
        paragraph(
            "Quando selezioni un profilo, il progetto associato aiuta a distinguere le "
            "configurazioni. Il layout e il cablaggio salvati restano collegati al profilo.",
            "ManualSmall",
        ),
        PageBreak(),
        heading("2. Riepilogo, Hardware e Dettaglio"),
        subheading("Riepilogo"),
        paragraph(
            "Mostra il numero di pannelli, le dimensioni complessive del wall, la "
            "risoluzione totale e il numero totale di pixel. Seguono le specifiche del "
            "singolo pannello, la stima di assorbimento massimo e un'anteprima del layout."
        ),
        subheading("Hardware"),
        paragraph(
            "Elenca le matrici NovaStar MCTRL consigliate per la risoluzione corrente "
            "e i relativi dati indicativi, come risoluzione massima e numero di uscite. "
            "La raccomandazione non sostituisce il controllo delle specifiche ufficiali."
        ),
        subheading("Dettaglio"),
        paragraph(
            "Presenta i dati dei singoli pannelli del layout, tra cui posizione, "
            "dimensioni in pixel e area pixel. È utile per controllare la composizione "
            "prima di salvare o esportare."
        ),
        info_box(
            "Come leggere la stima energetica",
            "Il totale è il numero di pannelli moltiplicato per l'assorbimento massimo "
            "impostato per pannello. Se il dato non è disponibile, l'app mostra "
            "\"n.d.\" invece di inventare una stima.",
            doc_width,
        ),
        PageBreak(),
        heading("3. Layout e cablaggio di rete"),
        paragraph(
            "La scheda <b>Layout</b> è divisa in tre aree: anteprima del wall, "
            "configurazione della matrice MCTRL e controlli di rete/alimentazione. "
            "L'anteprima resta visibile mentre scorri i controlli; lo zoom si regola "
            "con <b>Zoom schema (%)</b>."
        ),
        subheading("Configurare la rete"),
        data_table(
            [
                ["Passo", "Azione"],
                ["1", "Scegli una matrice MCTRL: le uscite Ethernet e ottiche disponibili dipendono dal modello."],
                ["2", "In Punto d'ingresso e percorso rete, scegli Nuovo segmento o un segmento da modificare."],
                ["3", "Seleziona i pannelli nell'ordine in cui deve passare il cavo. L'anteprima mostra il percorso."],
                ["4", "Imposta il Pannello di ingresso dall'elenco oppure usa Scegli ingresso cliccando sul layout."],
                ["5", "Premi Salva percorso rete. I segmenti ricevono ID S1, S2, S3 e così via."],
                ["6", "Assegna le uscite al segmento, scegliendo ruolo M (Main) o B (Backup), poi applica i collegamenti."],
            ],
            [15 * mm, doc_width - 15 * mm],
        ),
        Spacer(1, 4 * mm),
        paragraph(
            "L'ingresso viene portato all'inizio della sequenza; l'ordine relativo degli "
            "altri pannelli resta quello selezionato. Un pannello assegnato a un segmento "
            "di rete non è disponibile per gli altri segmenti di rete."
        ),
        info_box(
            "Porte e capacità",
            "La tabella Utilizzo porte Ethernet mostra i pixel assegnati, i pixel residui "
            "e la percentuale di utilizzo. Oltre 650.000 pixel per porta compare un "
            "avviso: la configurazione non viene bloccata.",
            doc_width,
        ),
        PageBreak(),
        heading("4. Alimentazione e punti"),
        subheading("Creare un punto sorgente di corrente"),
        bullet(
            "Nel controllo <b>Pannello per il punto sorgente</b>, seleziona il pannello "
            "dove si trova la sorgente."
        ),
        bullet(
            "Premi <b>Aggiungi punto corrente sul pannello</b>: il punto viene collocato "
            "al centro del pannello."
        ),
        bullet(
            "Un pannello usato come punto sorgente non compare tra quelli disponibili "
            "per un altro punto sorgente."
        ),
        subheading("Creare un segmento elettrico"),
        data_table(
            [
                ["Passo", "Azione"],
                ["1", "Apri Segmenti di alimentazione e seleziona Nuovo segmento o un segmento esistente."],
                ["2", "Scegli il Punto sorgente di corrente."],
                ["3", "Seleziona i pannelli nell'ordine del percorso e imposta il Pannello di ingresso elettrico."],
                ["4", "Premi Salva segmento di alimentazione. I segmenti hanno ID AC1, AC2, AC3 e così via."],
            ],
            [15 * mm, doc_width - 15 * mm],
        ),
        Spacer(1, 4 * mm),
        paragraph(
            "Come per la rete, il pannello d'ingresso diventa il primo della sequenza "
            "senza riordinare gli altri. Ogni pannello può appartenere a un solo "
            "segmento elettrico; l'assegnazione elettrica è indipendente da quella di rete."
        ),
        subheading("Colori e gestione"),
        bullet("<b>Rete</b>: azzurro; Main (M) continua e Backup (B) tratteggiata."),
        bullet("<b>Corrente</b>: rosso."),
        bullet(
            "Le sezioni Gestisci punti e percorsi permettono di rimuovere elementi. "
            "Prima di eliminare un punto, rimuovi i collegamenti che lo utilizzano."
        ),
        PageBreak(),
        heading("5. Salvataggio ed esportazione PDF"),
        subheading("Salvare lo schema nel progetto"),
        paragraph(
            "Nel Layout, apri <b>Salvataggio schema</b>, scegli il progetto nel menu "
            "<b>Progetto in cui salvare lo schema</b> e premi "
            "<b>Salva schema di cablaggio nel progetto</b>. L'app aggiorna nel profilo "
            "selezionato le specifiche correnti, il layout e lo schema di cablaggio."
        ),
        info_box(
            "Non compare un progetto?",
            "Crea prima un profilo dalla barra laterale con Aggiungi un profilo. "
            "L'inserimento manuale non salva da solo il lavoro nell'archivio.",
            doc_width,
        ),
        subheading("Scaricare il PDF di progetto"),
        paragraph(
            "Premi <b>Scarica PDF (layout e schemi)</b> nella sezione di esportazione. "
            "Il file scaricato è un unico PDF vettoriale A4 orizzontale con le pagine "
            "seguenti, quando i relativi schemi sono presenti:"
        ),
        bullet(
            "<b>Pagina 1 - Configurazione</b>: riepilogo del wall, specifiche del "
            "pannello, assorbimento e layout."
        ),
        bullet(
            "<b>Pagina 2 - Rete</b>: informazioni e percorso del cablaggio di rete."
        ),
        bullet(
            "<b>Pagina 3 - Corrente</b>: informazioni e percorso del cablaggio elettrico."
        ),
        paragraph(
            "Le pagine rete e corrente vengono incluse solo se i rispettivi schemi "
            "sono configurati. Il nome del file usa il progetto selezionato e un "
            "suffisso numerico univoco."
        ),
        subheading("Avvio in locale"),
        paragraph(
            "Se l'applicazione non è già pubblicata, da PowerShell nella cartella del "
            "progetto esegui i comandi seguenti e apri l'indirizzo locale mostrato:"
        ),
        data_table(
            [
                ["Comando", "Azione"],
                ["python -m pip install -r requirements.txt", "Installa le dipendenze."],
                ["python -m streamlit run led_calculator.py", "Avvia l'app nel browser."],
            ],
            [105 * mm, doc_width - 105 * mm],
        ),
        Spacer(1, 7 * mm),
        paragraph(
            "Fine del manuale. I nomi dei menu corrispondono all'interfaccia "
            "dell'applicazione; alcune opzioni dipendono dal profilo e dagli schemi "
            "già salvati.",
            "ManualSmall",
        ),
        PageBreak(),
        Spacer(1, 20 * mm),
        heading("Contatti"),
        paragraph("Riferimenti dell'autore del manuale:", "ContactNote"),
        Spacer(1, 5 * mm),
        paragraph("Davide Pedretti Biagioni", "ContactName"),
        paragraph(
            "+393409191257<br/>davide.pedrettibiagioni@gmail.com",
            "ContactDetails",
        ),
        Spacer(1, 10 * mm),
        Table(
            [[QrCode(value=CONTACT_VCARD, width=52 * mm, height=52 * mm, qrLevel="M")]],
            colWidths=[doc_width],
            style=[
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ],
        ),
        Spacer(1, 5 * mm),
        paragraph(
            "Scansiona il codice QR con la fotocamera del telefono per leggere i "
            "riferimenti e aggiungere il contatto.",
            "ContactNote",
        ),
    ]
    return story


def main():
    document = SimpleDocTemplate(
        str(OUTPUT_PATH),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=21 * mm,
        bottomMargin=20 * mm,
        title="Manuale utente - LED Wall Calculator",
        author="LED Wall Calculator",
        subject="Guida all'uso dell'applicazione",
    )
    document.build(
        build_story(document.width),
        onFirstPage=draw_page,
        onLaterPages=draw_page,
    )
    print(f"Manuale creato: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
