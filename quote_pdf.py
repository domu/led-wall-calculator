from io import BytesIO
from decimal import Decimal
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4

def build_quote_pdf(customer, width, height, count, cabinet_sale, model, matrix_sale, installation, installation_price, notes, spare_percent=0, spare_price=0, environment="Da definire", maintenance="Da definire"):
    buffer = BytesIO()
    styles = getSampleStyleSheet()
    def paragraph(value, style="BodyText"):
        return Paragraph(escape(str(value)).replace("\n", "<br/>"), styles[style])
    def money(value):
        return f"EUR {value:,.2f}"
    install = Decimal(str(installation_price))
    spare = Decimal(str(spare_price))
    total = cabinet_sale * count + matrix_sale + install + spare
    story = [paragraph("Preventivo LED wall", "Title"), paragraph("Spett.le " + customer, "Heading2"), paragraph(f"Dimensioni: {width:.2f} x {height:.2f} m"), paragraph(f"Ambiente: {environment} - Manutenzione: {maintenance}"), Spacer(1, 16)]
    rows = [["Descrizione", "Qtà", "Prezzo unitario", "Totale"], ["Cabinet", str(count), money(cabinet_sale), money(cabinet_sale*count)]]
    if model:
        rows.append([paragraph(model), "1", money(matrix_sale), money(matrix_sale)])
    rows.append([f"Spare part ({spare_percent:g}%)", "1", money(spare), money(spare)])
    rows.append(["Installazione", "1", money(install), money(install)])
    rows.append(["Totale IVA esclusa", "", "", money(total)])
    table = Table(rows, colWidths=[190, 40, 100, 100], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e2e8f0")),("ALIGN",(1,0),(-1,-1),"RIGHT"),("LINEABOVE",(0,-1),(-1,-1),1,colors.grey),("VALIGN",(0,0),(-1,-1),"TOP"),("BOTTOMPADDING",(0,0),(-1,-1),8)]))
    story.extend([table, Spacer(1, 16), paragraph("Installazione", "Heading2"), paragraph(installation), paragraph("Note", "Heading2"), paragraph(notes)])
    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#9ca3af"))
        canvas.line(36, 48, A4[0]-36, 48)
        canvas.setFont("Helvetica", 9)
        canvas.drawCentredString(A4[0]/2, 34, "UD5 - P. IVA 13463350960")
        canvas.drawCentredString(A4[0]/2, 22, "Viale Andrea Doria, 20 - 20124 Milano")
        canvas.restoreState()
    SimpleDocTemplate(buffer, pagesize=A4, bottomMargin=65).build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
