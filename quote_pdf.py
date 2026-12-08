from datetime import date, timedelta
from io import BytesIO
from decimal import Decimal
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Flowable, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4

def build_quote_pdf(customer, width, height, count, cabinet_sale, model, matrix_sale, installation, installation_price, notes, spare_percent=0, spare_price=0, environment="Da definire", maintenance="Da definire", *, services=(), offer_date=None, validity=15, salesperson="", payment="Da definire", extras=None, customer_details=None, pitch=None, product_code=None, include_signatures=True):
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
    total += extras["one_off"] + extras["annual"] + extras["remote_annual"]
    offer_date = offer_date or date.today()
    expiry = offer_date + timedelta(days=validity)
    styles['Title'].textColor = colors.HexColor('#173653')
    styles['Heading2'].textColor = colors.HexColor('#173653')
    customer_details = customer_details or {}
    class SpecBox(Flowable):
        def __init__(self, items):
            super().__init__()
            self.items = items
        def wrap(self, availWidth, availHeight):
            self.width = availWidth
            self.blocks = [paragraph(item) for item in self.items]
            self.height = 24 + sum(p.wrap(availWidth - 28, availHeight)[1] + 4 for p in self.blocks)
            return self.width, self.height
        def draw(self):
            self.canv.setFillColor(colors.HexColor("#f1f5f9"))
            self.canv.setStrokeColor(colors.HexColor("#cbd5e1"))
            self.canv.roundRect(0, 0, self.width, self.height, 9, fill=1, stroke=1)
            y = self.height - 12
            for p in self.blocks:
                _, h = p.wrap(self.width - 28, self.height)
                y -= h
                p.drawOn(self.canv, 14, y)
                y -= 4
    story = [paragraph("UD5 | Offerta LED wall", "Title"), paragraph("Spett.le " + customer if customer.strip() else "Offerta non intestata", "Heading2")]
    for label, key in (("Indirizzo", "address"), ("Località", "city"), ("Paese", "country"), ("P. IVA", "vat"), ("Codice fiscale", "tax_code"), ("Referente", "contact"), ("Email", "email"), ("Telefono", "phone"), ("PEC", "pec"), ("Codice SDI", "sdi")):
        if customer_details.get(key):
            story.append(paragraph(f"{label}: {customer_details[key]}"))
    story.extend([paragraph(f"Data offerta: {offer_date:%d/%m/%Y}"), Spacer(1, 10), paragraph("Offerta economica", "Heading2")])
    rows = [["Descrizione", "Qtà", "Prezzo unitario", "Totale"], ["Cabinet", str(count), money(cabinet_sale), money(cabinet_sale*count)]]
    if model:
        rows.append([paragraph("Controller video - " + model), "1", money(matrix_sale), money(matrix_sale)])
    if spare_percent or spare:
        rows.append([f"Spare part ({spare_percent:g}%)", "1", money(spare), money(spare)])
    if installation.strip() or install:
        rows.append(["Installazione", "1", money(install), money(install)])
    for label, status, amount in services:
        if status == "Incluso":
            rows.append([paragraph(label), "1", money(Decimal(str(amount))), money(Decimal(str(amount)))])
    if extras["player"] != "none":
        rows.append([paragraph("Extra - Player " + extras["player"]), "1", money(extras["one_off"]), money(extras["one_off"])])
    if extras["annual"]:
        rows.append([paragraph("Extra - Licenza NoviSign (primo anno)"), "1", money(extras["annual"]), money(extras["annual"])])
    if extras["remote_annual"]:
        rows.append([paragraph("Extra - Assistenza remota Windows (primo anno)"), "1", money(extras["remote_annual"]), money(extras["remote_annual"])])
    rows.append([paragraph("Totale offerta IVA esclusa"), "", "", money(total)])
    table = Table(rows, colWidths=[210, 35, 100, 100], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#173653")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("BACKGROUND",(0,-1),(-1,-1),colors.HexColor("#e2e8f0")),("ALIGN",(1,0),(-1,-1),"RIGHT"),("LINEABOVE",(0,-1),(-1,-1),1,colors.grey),("VALIGN",(0,0),(-1,-1),"TOP"),("BOTTOMPADDING",(0,0),(-1,-1),5)]))
    story.extend([table, Spacer(1, 10)])
    story.extend([PageBreak(), paragraph("Servizi e condizioni di fornitura", "Title")])
    specs = [f"Dimensioni: {width:.2f} x {height:.2f} m | Superficie: {width*height:.2f} m²",
             f"Tipo LED: {product_code or 'Configurazione personalizzata'}",
             f"Passo pixel: {pitch:g} mm" if pitch is not None else "Passo pixel: non specificato",
             f"Ambiente: {environment} | Manutenzione: {maintenance}",
             f"Controller video: {model or 'Non previsto'}"]
    story.extend([KeepTogether([paragraph("Specifiche della fornitura", "Heading2"), SpecBox(specs)])])
    if extras["annual"] or extras["remote_annual"]:
        story.append(paragraph("Canoni annuali - rinnovi (IVA esclusa)", "Heading2"))
        if extras["annual"]:
            story.append(paragraph(f"Licenza NoviSign: {money(extras['annual'])} / anno"))
        if extras["remote_annual"]:
            story.append(paragraph(f"Assistenza remota PC Windows: {money(extras['remote_annual'])} / anno"))
        story.append(paragraph("Canoni compresi per il primo anno."))
    if installation.strip() or install or customer_details.get("installation_address"):
        story.append(paragraph("Installazione", "Heading2"))
        if installation.strip():
            story.append(paragraph(installation))
    if customer_details.get("installation_address"):
        story.append(paragraph("Indirizzo di installazione: " + customer_details["installation_address"]))
    if any(status != "Incluso" for _, status, _ in services):
        story.append(paragraph("Prestazioni escluse, opzionali e a carico del cliente", "Heading2"))
    for label, status, amount in services:
        if status != "Incluso":
            story.append(paragraph(f"{label}: {status}" + (f" - {money(Decimal(str(amount)))}" if status == "Opzionale" else "")))
    story.extend([Spacer(1, 10), paragraph("Condizioni commerciali", "Heading2"), paragraph("Pagamento: " + payment), paragraph(f"Validità: {validity} giorni solari. Importi IVA esclusa.")])
    if notes.strip():
        story.extend([paragraph("Note", "Heading2"), paragraph(notes)])
    story.extend([paragraph("Riferimento commerciale", "Heading2"), paragraph(salesperson or "Da definire")])
    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#cbd5e1"))
        canvas.line(36, 76, A4[0]-36, 76)
        canvas.setFillColor(colors.HexColor("#173653"))
        canvas.setFont("Helvetica-Bold", 24)
        canvas.drawString(36, 49, "UD5")
        canvas.setFont("Helvetica", 8)
        canvas.drawString(125, 62, "P. IVA 13463350960")
        canvas.drawString(125, 50, "REA: da definire")
        canvas.drawString(125, 38, "PEC: da definire")
        canvas.setFont("Helvetica-Bold", 8)
        canvas.drawString(250, 62, "Sede")
        canvas.drawString(250, 50, "Showroom")
        canvas.setFont("Helvetica", 8)
        canvas.drawString(302, 62, "Viale Andrea Doria 20 - 20124 Milano")
        canvas.drawString(302, 50, "Via Privata Gaetano Sbodio 30/5 - 20134 Milano")
        canvas.drawRightString(A4[0]-36, 13, f"Pag. {doc.page}")
        canvas.restoreState()
    def first_page(canvas, doc):
        footer(canvas, doc)
        if not include_signatures:
            return
        canvas.saveState()
        canvas.setFillColor(colors.HexColor("#173653"))
        canvas.setFont("Helvetica-Bold", 12)
        canvas.drawString(72, 174, "Accettazione dell'offerta")
        canvas.setFont("Helvetica", 9)
        canvas.drawString(72, 151, "Luogo: _________________________")
        canvas.drawString(310, 151, "Data: _________________________")
        canvas.setStrokeColor(colors.HexColor("#64748b"))
        canvas.line(72, 106, 270, 106)
        canvas.line(310, 106, 508, 106)
        canvas.drawCentredString(171, 94, "Per UD5")
        canvas.drawCentredString(409, 94, "Per accettazione del cliente")
        canvas.restoreState()

    from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame
    doc = BaseDocTemplate(buffer, pagesize=A4, title="Offerte LED UD5", author="UD5", subject="Offerta commerciale LED wall")
    first_bottom = 190 if include_signatures else 90
    first = Frame(72, first_bottom, A4[0]-144, A4[1]-42-first_bottom, id="first")
    later = Frame(72, 90, A4[0]-144, A4[1]-42-90, id="later")
    doc.addPageTemplates([
        PageTemplate(id="first", frames=[first], onPage=first_page, autoNextPageTemplate="later"),
        PageTemplate(id="later", frames=[later], onPage=footer),
    ])
    doc.build(story)
    return buffer.getvalue()
