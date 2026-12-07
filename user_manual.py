"""Generate the current Italian user guide using ReportLab."""
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from app_version import APP_VERSION

SECTIONS = [
("1. Accesso e navigazione", "L'area commerciale è pubblica. L'area progetto richiede un account autorizzato. Il menu lingua offre italiano, inglese, francese, tedesco, spagnolo e albanese; la traduzione è ancora parziale. Admin e commerciale possono consultare i prezzi di vendita; solo admin può modificare i costi."),
("2. Dimensionamento commerciale", "Selezionare un prodotto a catalogo oppure inserire manualmente dimensioni cabinet, pitch, ambiente e manutenzione. Inserire le dimensioni desiderate e scegliere il criterio: dimensioni più vicine, entro le misure richieste o copertura completa. Verificare la risoluzione nativa del produttore. Il confronto con monitor da 55, 65, 75, 85 e 100 pollici include una figura di 180 cm. Continuare nell'area progetto per trasferire la configurazione nella sessione corrente."),
("3. Catalogo LED", "LED-IN-P15-10050: 1000 x 500 mm, pitch nominale 1,5 mm, indoor, manutenzione frontale. LED-OUT-P35-50100: 500 x 1000 mm, pitch nominale 3,5 mm, outdoor, manutenzione posteriore. Entrambi hanno superficie di 0,50 m²."),
("4. Progetto e riepilogo", "Il layout è sopra le schede Riepilogo, Matrice, Rete e Potenza. Lo zoom va dal 50% al 200% e mantiene le proporzioni dei cabinet. Il riepilogo contiene dimensioni, risoluzione, distanza minima, peso e consumi secondo i dati disponibili. Le informazioni hardware e il dettaglio pannelli sono in sezioni separate."),
("5. Matrice e rete", "Selezionare una matrice NovaStar compatibile con risoluzione e carico pixel. Configurare i segmenti di rete, scegliere cabinet e ingresso, assegnare le porte Ethernet e verificare la capacità. I template disponibili sono manuale, orizzontale, verticale, S orizzontale e S verticale. Controllare la continuità del percorso, soprattutto con selezioni irregolari. Configurare Main e Backup secondo le esigenze del progetto."),
("6. Potenza", "Creare uno o più punti di ingresso. Selezionare il cabinet di ingresso e gli altri cabinet del circuito, scegliere il template, verificare la potenza e salvare. Ripetere per gli altri circuiti. Le stime non sostituiscono il dimensionamento elettrico e le verifiche di un professionista."),
("7. Configurazione commerciale e listino", "I menu commerciali sono in alto nella barra laterale. Configurazione commerciale è disponibile ad admin e commerciale: entrambi possono modificare i ricarichi della sessione, mentre entrambi possono consultare i costi di acquisto, ma solo admin può modificarli. Gestione listino è riservata all'admin. Gestione listino permette di modificare i prezzi LED in euro/m² e delle matrici in euro per unità. Il costo cabinet a catalogo deriva dal prezzo al m² moltiplicato per la superficie. Per i cabinet manuali il costo è per unità. Il ricarico base è 30%: prezzo vendita = costo x 1,30. Non è un margine del 30% sul prezzo di vendita. Le modifiche valgono per la sessione; i valori condivisi iniziali sono nei Secrets. I prezzi di acquisto sono visibili ad admin e commerciale; solo admin può modificarli."),
("8. Salvataggio e preventivo", "Aprire Salva nella schermata progetto. Il PDF tecnico anonimo è disponibile secondo i permessi di esportazione. Admin e commerciale possono compilare ragione sociale, installazione, spare part e note per il preventivo con prezzi di vendita IVA esclusa. Verificare i prezzi prima dell'esportazione. Il preventivo non costituisce un archivio permanente."),
("9. Profili e limiti", "I profili e gli schemi possono essere salvati nell'archivio previsto dall'app. Solo gli amministratori possono scaricare l'archivio JSON. Su Streamlit Cloud conservare una copia del JSON per evitare perdite al deploy. La traduzione completa, il listino persistente condiviso e il collaudo dei percorsi sono ancora in sviluppo.")
]

def build_user_manual():
    out = BytesIO()
    styles = getSampleStyleSheet()
    styles["Normal"].fontSize = 10
    styles["Normal"].leading = 15
    story = [Paragraph("LED Wall Calculator", styles["Title"]), Paragraph("Manuale utente | Serie 2.0.4 | " + APP_VERSION, styles["Heading2"]), Spacer(1, 12)]
    for title, body in SECTIONS:
        story.extend([Paragraph(title, styles["Heading2"]), Paragraph(body, styles["Normal"]), Spacer(1, 10)])
    def footer(canvas, doc):
        canvas.setFont("Helvetica", 9)
        canvas.setFillColor(colors.grey)
        canvas.drawString(42, 30, "Davide Pedretti Biagioni | LED Wall Calculator")
        canvas.drawRightString(A4[0]-42, 30, str(doc.page))
    SimpleDocTemplate(out, pagesize=A4, rightMargin=42, leftMargin=42, topMargin=42, bottomMargin=48).build(story, onFirstPage=footer, onLaterPages=footer)
    return out.getvalue()
