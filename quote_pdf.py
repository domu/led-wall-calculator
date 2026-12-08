from datetime import date, timedelta
from io import BytesIO
from decimal import Decimal
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4

def build_quote_pdf(customer, width, height, count, cabinet_sale, model, matrix_sale, installation, installation_price, notes, spare_percent=0, spare_price=0, environment="Da definire", maintenance="Da definire", *, services=(), offer_date=None, validity=15, salesperson="", payment="Da definire", extras=None):
    buffer = BytesIO()
    styles = getSampleStyleSheet()
    def paragraph(value, style="BodyText"):
        return Paragraph(escape(str(value)).replace("\n", "<br/>"), styles[style])
    def money(value):
        return f"EUR {value:,.2f}"
    install = Decimal(str(installation_price))
    spare = Decimal(str(spare_price))
    total = cabinet_sale * count + matrix_sale + install + spare + sum((Decimal(str(amount)) for _, status, amount in services if status == 'Incluso'), Decimal('0'))
    extras = extras or {"player": "none", "one_off": Decimal("0"), "annual": Decimal("0"), "remote_annual": Decimal("0")}
    total += extras["one_off"]
    offer_date = offer_date or date.today()
    expiry = offer_date + timedelta(days=validity)
    styles['Title'].textColor = colors.HexColor('#173653')
    styles['Heading2'].textColor = colors.HexColor('#173653')
    story = [paragraph("Preventivo LED wall", "Title"), paragraph("Spett.le " + customer if customer.strip() else "Offerta non intestata", "Heading2"), paragraph(f"Data offerta: {offer_date:%d/%m/%Y} | Validità: {validity} giorni solari | Scadenza: {expiry:%d/%m/%Y}"), paragraph(f"Commerciale: {salesperson or 'Da definire'}"), paragraph(f"Dimensioni: {width:.2f} x {height:.2f} m"), paragraph(f"Ambiente: {environment} - Manutenzione: {maintenance}"), paragraph(f"Controller video: {model or 'Non previsto'}"), Spacer(1, 16)]
    rows = [["Descrizione", "Qtà", "Prezzo unitario", "Totale"], ["Cabinet", str(count), money(cabinet_sale), money(cabinet_sale*count)]]
    if model:
        rows.append([paragraph("Controller video - " + model), "1", money(matrix_sale), money(matrix_sale)])
    rows.append([f"Spare part ({spare_percent:g}%)", "1", money(spare), money(spare)])
    rows.append(["Installazione", "1", money(install), money(install)])
    for label, status, amount in services:
        if status == "Incluso":
            rows.append([paragraph(label), "1", money(Decimal(str(amount))), money(Decimal(str(amount)))])
    if extras["player"] != "none":
        rows.append([paragraph("Extra - Player " + extras["player"]), "1", money(extras["one_off"]), money(extras["one_off"])])
    rows.append(["Totale una tantum IVA esclusa", "", "", money(total)])
    table = Table(rows, colWidths=[190, 40, 100, 100], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#173653")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("BACKGROUND",(0,-1),(-1,-1),colors.HexColor("#e2e8f0")),("ALIGN",(1,0),(-1,-1),"RIGHT"),("LINEABOVE",(0,-1),(-1,-1),1,colors.grey),("VALIGN",(0,0),(-1,-1),"TOP"),("BOTTOMPADDING",(0,0),(-1,-1),8)]))
    story.extend([table, Spacer(1, 16), paragraph("Installazione", "Heading2"), paragraph(installation), paragraph("Note", "Heading2"), paragraph(notes)])
    if extras["annual"] or extras["remote_annual"]:
        story.append(paragraph("Extra - Canoni ricorrenti (IVA esclusa)", "Heading2"))
        if extras["annual"]:
            story.append(paragraph(f"Licenza NoviSign: {money(extras['annual'])} / anno"))
        if extras["remote_annual"]:
            story.append(paragraph(f"Assistenza remota PC Windows: {money(extras['remote_annual'])} / anno"))
        story.append(paragraph("Canoni non compresi nel totale una tantum."))
    story.append(paragraph("Prestazioni escluse, opzionali e a carico del cliente", "Heading2"))
    for label, status, amount in services:
        if status != "Incluso":
            story.append(paragraph(f"{label}: {status}" + (f" - {money(Decimal(str(amount)))}" if status == "Opzionale" else "")))
    story.extend([Spacer(1, 10), paragraph("Condizioni commerciali", "Heading2"), paragraph("Pagamento: " + payment), paragraph(f"Validità: {validity} giorni solari. Importi IVA esclusa.")])
    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#9ca3af"))
        canvas.line(36, 48, A4[0]-36, 48)
        canvas.setFont("Helvetica", 9)
        canvas.drawCentredString(A4[0]/2, 34, "UD5 - P. IVA 13463350960")
        canvas.drawCentredString(A4[0]/2, 22, "Viale Andrea Doria, 20 - 20124 Milano")
        canvas.drawRightString(A4[0]-36, 22, f"Pag. {doc.page}")
        canvas.restoreState()
    SimpleDocTemplate(buffer, pagesize=A4, bottomMargin=65).build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
