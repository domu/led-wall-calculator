"""Server-side access gate and public calculator."""
import math
from led_products import PRODUCTS, MAINTENANCE, matching_product
import hashlib
import hmac
import logging
import time
import streamlit as st
from ui_text import tr, render_footer, sizing_selector, language_selector
from advanced_sizing import cabinet_count, viewing_distances, annual_energy

log = logging.getLogger("ledwall.access")


def authenticate(username, password, accounts):
    account = accounts.get(username)
    if not account:
        return None
    try:
        salt = bytes.fromhex(account["salt"])
        expected = bytes.fromhex(account["password_hash"])
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000)
        if hmac.compare_digest(actual, expected) and account.get("role") in ("technician", "admin", "commercial"):
            return {"username": username, "role": account["role"], "pdf": account.get("pdf", False) is True}
    except (ValueError, KeyError, TypeError):
        pass
    return None


def monitor_comparison(width, height):
    st.subheader(tr("comparison"))
    sizes = [55, 65, 75, 85, 100]
    monitors = [(d, d*.0254*16/math.hypot(16,9), d*.0254*9/math.hypot(16,9)) for d in sizes]
    wall_extent = max(width, max(w for _,w,h in monitors))
    scale = min(590/(wall_extent + .42), 320/max(height, 1.8, max(h for _,w,h in monitors)))
    base = 350
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 405" width="100%">',
             '<rect width="720" height="405" fill="#101c2c" rx="12"/>']
    shapes = [(width,height,"LED wall","#2563eb")] + [(w,h,str(d)+'&quot;',"#e2e8f0") for d,w,h in monitors]
    for w,h,label,color in sorted(shapes,key=lambda v:v[0]*v[1],reverse=True):
        parts.append(f'<rect x="30" y="{base-h*scale:.2f}" width="{w*scale:.2f}" height="{h*scale:.2f}" fill="{color}" fill-opacity=".08" stroke="{color}" stroke-width="2"/>')
        font_size = min(12, w*scale/(max(len(label.replace("&quot;", '"')), 1)*.65+1), h*scale*.65)
        inset = min(5, w*scale*.08, h*scale*.08)
        parts.append(f'<text x="{30+w*scale-inset:.2f}" y="{base-h*scale+inset+font_size:.2f}" fill="{color}" font-size="{font_size:.2f}" text-anchor="end">{label}</text>')
    person_x = 30 + wall_extent * scale + 18
    person_y = base - 1.8 * scale
    parts.append(f'<g transform="translate({person_x:.2f} {person_y:.2f}) scale({scale/100:.6f})" fill="#b8c5d5"><path d="M22 0 C8 0 5 10 7 22 L12 30 L12 36 Q2 43 2 65 L6 105 L11 116 L10 146 L10 173 L9 180 L34 180 L34 176 L24 172 L24 140 L28 111 L31 78 L29 45 L23 35 L24 27 L31 24 L28 19 L32 17 L27 11 Q27 2 22 0Z"/><path d="M12 48 Q5 62 12 86 L20 112 Q25 117 28 111 L20 82 L20 51Z" fill="#94a3b8"/></g>')
    dim_x = person_x + .42 * scale + 8
    parts.append(f'<path d="M{dim_x-4:.2f} {person_y:.2f} h8 M{dim_x:.2f} {person_y:.2f} V{base} M{dim_x-4:.2f} {base} h8" stroke="#e2e8f0" fill="none"/><text x="{dim_x+12:.2f}" y="{(person_y+base)/2:.2f}" fill="#e2e8f0" font-size="12" text-anchor="middle" transform="rotate(-90 {dim_x+12:.2f} {(person_y+base)/2:.2f})">180 cm</text>')
    parts.append('<text x="30" y="382" fill="#e2e8f0" font-size="13">Stessa scala · allineamento alla base · area visibile</text></svg>')
    st.image("".join(parts), width="stretch")
    st.caption(tr("Clicca sull’icona di espansione dell’immagine per ingrandire il confronto."))
    st.metric(tr("Diagonale equivalente LED wall"), f"{math.hypot(width,height)/.0254:.1f} pollici")
    with st.expander(tr("Dettaglio monitor")):
        st.dataframe([{"Monitor":f'{d}"', tr("length_m"):round(w,3), "Altezza (m)":round(h,3), "Superficie (m²)":round(w*h,2), "LED / monitor (area)":round(width*height/(w*h),2)} for d,w,h in monitors], hide_index=True)


def pricing_admin(user):
    return bool(user and user.get("role") == "admin" and user.get("username") in ("admin", "davide.pedrettibiagioni@gmail.com"))


def pricing_view(user):
    return pricing_admin(user) or bool(user and user.get("role") == "commercial")


def pricing_value(key, default=None):
    if default is None:
        default = 30.0 if key in ("pricing_markup", "pricing_matrix_markup") else 0.0
    try:
        config = st.secrets.get("pricing", {})
    except (KeyError, AttributeError, FileNotFoundError):
        config = {}
    return st.session_state.get(key, config.get(key, default))


def pricing_settings(user, product_code=None, container=None, *, show_config=True, show_list=True):
    if not pricing_view(user):
        return
    from novastar_catalog import novastar_products

    def price_input(container, label, key, default=0.0):
        widget_key = "_price_widget_" + key
        if widget_key not in st.session_state:
            st.session_state[widget_key] = float(pricing_value(key, default))
        def update():
            st.session_state[key] = st.session_state[widget_key]
        container.number_input(label, min_value=0.0, step=1.0, key=widget_key, on_change=update)

    container = container if container is not None else st.container()
    if show_config:
        with container.expander(tr("Configurazione commerciale")):
            st.caption(tr("Configurazione temporanea, valida solo per questa sessione."))
            if pricing_admin(user):
                if product_code in PRODUCTS:
                    st.caption(f"{product_code}: € {cabinet_cost(product_code):,.2f} / cabinet (acquisto)")
                else:
                    price_input(st, tr("Costo acquisto cabinet (€)"), "pricing_cost")
            else:
                st.metric(tr(tr("Costo acquisto cabinet (€)")), f"€ {cabinet_cost(product_code):,.2f}")
                if product_code in PRODUCTS:
                    st.caption(product_code)
                    st.metric("Costo acquisto al m²", f"€ {pricing_value('cost_m2_' + product_code, PRODUCTS[product_code]['cost_m2']):,.2f}")
            price_input(st, tr("Ricarico (%)"), "pricing_markup", 30.0)
            price_input(st, tr("Ricarico matrici (%)"), "pricing_matrix_markup", 30.0)
    if not show_list or not pricing_admin(user):
        return
    with container.expander(tr("Gestione listino")):
        st.caption("Prezzi di acquisto, IVA esclusa. Modifiche valide per questa sessione.")
        st.markdown("**Prodotti LED (€/m²)**")
        for code, product in PRODUCTS.items():
            price_input(st, code, "cost_m2_" + code, product["cost_m2"])
        st.markdown("**Matrici NovaStar (€)**")
        for model in dict.fromkeys([p["model"] for p in novastar_products] + ["MCTRL1000"]):
            price_input(st, model, "matrix_cost_" + model, matrix_base_cost(model))


def matrix_base_cost(model):
    # Commercial rule for numeric MCTRL models; nonnumeric models need a list price.
    import re
    match = re.fullmatch(r"MCTRL\s*(\d+)(?:\s+PRO)?", model or "")
    return float(match.group(1)) if match else 0.0


def cabinet_cost(product):
    if not product:
        return pricing_value("pricing_cost")
    p = PRODUCTS[product]
    return pricing_value("cost_m2_" + product, p["cost_m2"]) * p["width"] * p["height"] / 1_000_000


def render_sale_price(user, count, product=None):
    if not pricing_view(user):
        return
    cost = cabinet_cost(product)
    markup = pricing_value("pricing_markup")
    if cost <= 0:
        return
    from decimal import Decimal, ROUND_HALF_UP
    unit = (Decimal(str(cost)) * (1 + Decimal(str(markup))/100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    st.metric(tr("Prezzo vendita cabinet (IVA esclusa)"), f"€ {unit:,.2f}")
    st.metric(tr("Totale vendita cabinet (IVA esclusa)"), f"€ {unit * count:,.2f}")
    if product:
        p = PRODUCTS[product]
        area = Decimal(p["width"] * p["height"]) / Decimal(1_000_000)
        st.metric("Prezzo vendita al m² (IVA esclusa)", f"€ {unit / area:,.2f}")


def commercial(user=None):
    st.title(tr("commercial_title"))
    st.caption(tr("Calcolatore pubblico · nessun accesso richiesto"))
    for key, value in st.session_state.get("commercial_inputs", {}).items():
        if key not in st.session_state:
            st.session_state[key] = value
    def apply_product():
        p = PRODUCTS.get(st.session_state.get("pub_product"))
        if p:
            for k, v in {"pub_cw":p["width"], "pub_ch":p["height"], "pub_pitch":p["pitch"], "pub_environment":p["environment"], "pub_maintenance":p["maintenance"], "pub_native":False}.items():
                st.session_state[k] = v
    st.subheader(tr("Prodotto LED"))
    product_col, environment_col, maintenance_col = st.columns([2, 1, 1])
    product_col.selectbox(tr("Prodotto LED"), ["Manuale", *PRODUCTS], key="pub_product", on_change=apply_product)
    environment = environment_col.selectbox(tr("Ambiente"), ["Indoor", "Outdoor"], key="pub_environment")
    maintenance = maintenance_col.selectbox(tr("Manutenzione"), MAINTENANCE, key="pub_maintenance")
    st.subheader(tr("Dimensioni"))
    a, b, cabinet_a, cabinet_b, pitch_col = st.columns(5)
    width = a.number_input(tr("target_length"), min_value=0.1, value=4.0, key="pub_w")
    height = b.number_input(tr(tr("Altezza desiderata (m)")), min_value=0.1, value=2.5, key="pub_h")
    cw = cabinet_a.number_input(tr("cabinet_length"), min_value=1, value=500, key="pub_cw")
    ch = cabinet_b.number_input(tr("Altezza cabinet (mm)"), min_value=1, value=500, key="pub_ch")
    pitch = pitch_col.number_input(tr(tr("Pitch nominale (mm)")), min_value=0.1, max_value=100.0, value=2.5, key="pub_pitch")
    mode_col, native_col = st.columns([2, 1])
    with mode_col:
        mode = sizing_selector("pub_mode")
    nx, ny = cabinet_count(width*1000,cw,mode), cabinet_count(height*1000,ch,mode)
    if not nx or not ny:
        st.session_state.pop("commercial_transfer", None)
        st.session_state["commercial_inputs"] = {k:v for k,v in st.session_state.items() if k.startswith("pub_")}
        st.warning(tr("Nessun cabinet intero rientra nelle dimensioni."))
        return
    native = native_col.checkbox(tr("Conosco la risoluzione nativa del cabinet"), key="pub_native")
    if native:
        pixel_a, pixel_b = st.columns(2)
        px = pixel_a.number_input(tr("Pixel orizzontali cabinet"), min_value=1, value=max(1,round(cw/pitch)), key="pub_px")
        py = pixel_b.number_input(tr("Pixel verticali cabinet"), min_value=1, value=max(1,round(ch/pitch)), key="pub_py")
    else:
        px, py = round(cw/pitch), round(ch/pitch)
        st.caption(tr("Risoluzione matematica stimata: verificare i pixel nativi del produttore."))
    st.subheader(tr("Riepilogo"))
    c = st.columns(4)
    c[0].metric("Cabinet", f"{nx} × {ny}")
    c[1].metric("Dimensioni", f"{nx*cw/1000:.3f} × {ny*ch/1000:.3f} m")
    c[2].metric("Risoluzione", f"{nx*px} × {ny*py} px")
    minimum, _ = viewing_distances(pitch)
    c[3].metric(tr("Distanza minima"), f"{minimum:.2f} m")
    with st.expander(tr("Potenza")):
        power = st.number_input(tr(tr("Potenza massima cabinet (W)")), min_value=0, value=0, key="pub_power")
        if power:
            fraction = st.slider(tr("Assorbimento medio (%)"), 0, 100, 35, key="pub_fraction")
            hours = st.number_input(tr(tr("Ore giornaliere")), 0.0, 24.0, 12.0, key="pub_hours")
            tariff = st.number_input(tr(tr("Tariffa €/kWh")), min_value=0.0, value=0.28, key="pub_tariff")
            kwh, cost = annual_energy(power*nx*ny, fraction/100, hours, 365, tariff)
            st.write(f"Stima annua (365 giorni): {kwh:,.0f} kWh · € {cost:,.2f}")
    product = matching_product(cw, ch, pitch, environment)
    pricing_settings(user, product)
    render_sale_price(user, nx*ny, product)
    monitor_comparison(nx*cw/1000, ny*ch/1000)
    st.session_state["commercial_inputs"] = {k:v for k,v in st.session_state.items() if k.startswith("pub_")}
    st.session_state["commercial_transfer"] = dict(environment=environment,maintenance=maintenance,width=width,height=height,cw=cw,ch=ch,pitch=pitch,nx=nx,ny=ny,px=px,py=py,native=native,power=power,mode=mode,fraction=st.session_state.get("pub_fraction",35),hours=st.session_state.get("pub_hours",12.0),tariff=st.session_state.get("pub_tariff",.28))
    def go_project():
        st.session_state["portal_area"] = "Progetto · riservata"
    st.button(tr("Continua nell’area progetto"), on_click=go_project, type="primary")
    st.info(tr("Schemi tecnici e download PDF di progetto sono riservati agli utenti autorizzati."))


GOOGLE_ROLES = {
    "davide.pedrettibiagioni@gmail.com": "admin",
    "liliana.desensi@gmail.com": "technician",
}


def portal():
    st.sidebar.title(tr("LED Wall Designer"))
    language_selector()
    area = st.sidebar.radio(tr("Area di lavoro"), ["Commerciale · pubblica", "Progetto · riservata"], key="portal_area")
    try:
        auth = st.secrets.get("auth", {})
        google_configured = all(auth.get(k) for k in ("client_id", "client_secret", "cookie_secret", "redirect_uri", "server_metadata_url"))
    except (KeyError, AttributeError, FileNotFoundError):
        google_configured = False
    google_logged_in = google_configured and bool(getattr(st.user, "is_logged_in", False))
    google_user = None
    if google_logged_in:
        email = str(st.user.get("email", "")).lower()
        if st.user.get("email_verified") is True and email in GOOGLE_ROLES:
            google_user = {"username": email, "role": GOOGLE_ROLES[email], "pdf": True}
        if st.sidebar.button(tr("Esci da Google")):
            log.info(tr("google logout user=%s"), email)
            st.session_state.clear()
            st.logout()
    if st.session_state.get("portal_user"):
        if st.sidebar.button(tr("Esci dall'account")):
            log.info(tr("logout user=%s"), st.session_state["portal_user"]["username"])
            st.session_state.clear()
            st.rerun()
    if area.startswith("Commerciale"):
        commercial_user = google_user or (None if google_logged_in else st.session_state.get("portal_user"))
        commercial(commercial_user)
        render_footer(separator=False)
        st.stop()
    if google_user:
        if st.session_state.get("google_audit_user") != google_user["username"]:
            log.info(tr("google login user=%s"), google_user["username"])
            st.session_state["google_audit_user"] = google_user["username"]
        st.sidebar.caption(tr("Accesso Google: ") + google_user["username"])
        return google_user
    if google_logged_in:
        st.error(tr("Account Google non autorizzato o email non verificata."))
        render_footer()
        st.stop()
    try:
        accounts = st.secrets.get("engineering_accounts", {})
    except (KeyError, AttributeError, FileNotFoundError):
        accounts = {}
    user = st.session_state.get("portal_user")
    if user:
        account = accounts.get(user["username"], {})
        if account.get("role") == user["role"]:
            user["pdf"] = account.get("pdf", False) is True
            st.sidebar.caption(tr("Accesso: ") + user["username"])
            return user
        st.session_state.pop("portal_user", None)
    st.title(tr("Area progetto riservata"))
    if google_configured:
        if st.button(tr("Accedi con Google"), type="primary"):
            st.login()
    else:
        st.caption(tr("Accesso Google in attesa di configurazione."))
    if not accounts:
        st.warning(tr("Accesso non configurato. Contattare l'amministratore."))
        render_footer()
        st.stop()
    with st.form("engineering_login"):
        username = st.text_input(tr("Utente"))
        password = st.text_input(tr("Password"), type="password")
        submit = st.form_submit_button("Accedi")
    if submit:
        now = time.monotonic()
        if now < st.session_state.get("portal_retry", 0):
            st.error(tr("Attendi prima di riprovare."))
        else:
            user = authenticate(username.strip(), password, accounts)
            if user:
                st.session_state["portal_user"] = user
                log.info(tr("login success user=%s"), user["username"])
                st.rerun()
            st.session_state["portal_retry"] = now + 5
            log.warning(tr("engineering login failed"))
            st.error(tr("Credenziali non valide."))
    render_footer()
    st.stop()
