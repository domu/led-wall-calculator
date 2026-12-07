"""Server-side access gate and public calculator."""
import hashlib
import hmac
import logging
import time
import streamlit as st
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
        if hmac.compare_digest(actual, expected) and account.get("role") in ("technician", "admin"):
            return {"username": username, "role": account["role"], "pdf": account.get("pdf", False) is True}
    except (ValueError, KeyError, TypeError):
        pass
    return None


def commercial():
    st.title("Area commerciale")
    st.caption("Calcolatore pubblico · nessun accesso richiesto")
    a, b = st.columns(2)
    width = a.number_input("Larghezza desiderata (m)", min_value=0.1, value=4.0, key="pub_w")
    height = b.number_input("Altezza desiderata (m)", min_value=0.1, value=2.5, key="pub_h")
    cw = a.number_input("Larghezza cabinet (mm)", min_value=1.0, value=500.0, key="pub_cw")
    ch = b.number_input("Altezza cabinet (mm)", min_value=1.0, value=500.0, key="pub_ch")
    pitch = st.number_input("Pitch nominale (mm)", min_value=0.1, value=2.5, key="pub_pitch")
    mode = st.selectbox("Adattamento", ["nearest", "within", "cover"], format_func=lambda m: {"nearest":"Più vicino","within":"Entro misura","cover":"Copertura"}[m], key="pub_mode")
    nx, ny = cabinet_count(width*1000,cw,mode), cabinet_count(height*1000,ch,mode)
    if not nx or not ny:
        st.warning("Nessun cabinet intero rientra nelle dimensioni.")
        return
    native = st.checkbox("Conosco la risoluzione nativa del cabinet", key="pub_native")
    if native:
        px = a.number_input("Pixel orizzontali cabinet", min_value=1, value=max(1,round(cw/pitch)), key="pub_px")
        py = b.number_input("Pixel verticali cabinet", min_value=1, value=max(1,round(ch/pitch)), key="pub_py")
    else:
        px, py = round(cw/pitch), round(ch/pitch)
        st.caption("Risoluzione matematica stimata: verificare i pixel nativi del produttore.")
    c = st.columns(3)
    c[0].metric("Cabinet", f"{nx} × {ny}")
    c[1].metric("Dimensioni", f"{nx*cw/1000:.3f} × {ny*ch/1000:.3f} m")
    c[2].metric("Risoluzione", f"{nx*px} × {ny*py} px")
    minimum, acuity = viewing_distances(pitch)
    st.write(f"Distanza minima indicativa: {minimum:.2f} m · soglia acuità: {acuity:.2f} m")
    power = st.number_input("Potenza massima cabinet (W)", min_value=0.0, value=0.0, key="pub_power")
    if power:
        fraction = st.slider("Assorbimento medio (%)", 0, 100, 35, key="pub_fraction")
        hours = st.number_input("Ore giornaliere", 0.0, 24.0, 12.0, key="pub_hours")
        tariff = st.number_input("Tariffa €/kWh", min_value=0.0, value=0.28, key="pub_tariff")
        kwh, cost = annual_energy(power*nx*ny, fraction/100, hours, 365, tariff)
        st.write(f"Stima annua (365 giorni): {kwh:,.0f} kWh · € {cost:,.2f}")
    st.info("Schemi tecnici e download PDF di progetto sono riservati agli utenti autorizzati.")


GOOGLE_ROLES = {
    "davide.pedrettibiagioni@gmail.com": "admin",
    "liliana.desensi@gmail.com": "technician",
}


def portal():
    st.sidebar.title("LED Wall Designer")
    area = st.sidebar.radio("Area di lavoro", ["Commerciale · pubblica", "Progetto · riservata"], key="portal_area")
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
        if st.sidebar.button("Esci da Google"):
            log.info("google logout user=%s", email)
            st.session_state.clear()
            st.logout()
    if st.session_state.get("portal_user"):
        if st.sidebar.button("Esci dall'account"):
            log.info("logout user=%s", st.session_state["portal_user"]["username"])
            st.session_state.clear()
            st.rerun()
    if area.startswith("Commerciale"):
        commercial()
        st.stop()
    if google_user:
        if st.session_state.get("google_audit_user") != google_user["username"]:
            log.info("google login user=%s", google_user["username"])
            st.session_state["google_audit_user"] = google_user["username"]
        st.sidebar.caption("Accesso Google: " + google_user["username"])
        return google_user
    if google_logged_in:
        st.error("Account Google non autorizzato o email non verificata.")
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
            st.sidebar.caption("Accesso: " + user["username"])
            return user
        st.session_state.pop("portal_user", None)
    st.title("Area progetto riservata")
    if google_configured:
        if st.button("Accedi con Google", type="primary"):
            st.login()
    else:
        st.caption("Accesso Google in attesa di configurazione.")
    if not accounts:
        st.warning("Accesso non configurato. Contattare l'amministratore.")
        st.stop()
    with st.form("engineering_login"):
        username = st.text_input("Utente")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Accedi")
    if submit:
        now = time.monotonic()
        if now < st.session_state.get("portal_retry", 0):
            st.error("Attendi prima di riprovare.")
        else:
            user = authenticate(username.strip(), password, accounts)
            if user:
                st.session_state["portal_user"] = user
                log.info("login success user=%s", user["username"])
                st.rerun()
            st.session_state["portal_retry"] = now + 5
            log.warning("engineering login failed")
            st.error("Credenziali non valide.")
    st.stop()
