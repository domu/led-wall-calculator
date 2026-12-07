"""Shared UI strings; Italian default, English foundation for future localization."""
from datetime import date
import streamlit as st
from app_version import APP_VERSION

STRINGS = {
    "it": {
        "target_length": "Lunghezza desiderata (m)",
        "cabinet_length": "Lunghezza cabinet (mm)",
        "length_m": "Lunghezza (m)",
        "version": "Versione",
        "sizing_label": "Criterio di dimensionamento",
        "sizing_nearest": "Dimensioni più vicine",
        "sizing_within": "Entro le misure richieste",
        "sizing_cover": "Copertura completa",
        "sizing_nearest_help": "Arrotonda ciascun lato al numero di cabinet più vicino: può superare o restare sotto la misura richiesta.",
        "sizing_within_help": "Non supera nessuna delle due misure richieste. Se un cabinet non entra, non propone una configurazione.",
        "sizing_cover_help": "Raggiunge o supera entrambe le misure richieste, utilizzando cabinet interi.",
    },
    "en": {
        "target_length": "Desired width (m)",
        "cabinet_length": "Cabinet width (mm)",
        "length_m": "Width (m)",
        "version": "Version",
        "sizing_label": "Sizing criterion",
        "sizing_nearest": "Closest dimensions",
        "sizing_within": "Within requested dimensions",
        "sizing_cover": "Full coverage",
        "sizing_nearest_help": "Rounds each side to the nearest cabinet count; dimensions may be larger or smaller than requested.",
        "sizing_within_help": "Never exceeds either requested dimension. No configuration is offered if a cabinet cannot fit.",
        "sizing_cover_help": "Meets or exceeds both requested dimensions using whole cabinets.",
    },
}


for _lang, _strings in {"it":{"overview":"Riepilogo","matrix":"Matrice","network":"Rete","power":"Potenza","hardware_info":"Informazioni hardware","panel_details":"Dettaglio pannelli","project_title":"Progetto LED wall","layout":"Layout LED wall","save_project":"Salva progetto","zoom":"Zoom layout (%)","commercial_title":"Area commerciale","comparison":"Confronto dimensionale con monitor standard"},"en":{"overview":"Overview","matrix":"Controller","network":"Network","power":"Power","hardware_info":"Hardware information","panel_details":"Panel details","project_title":"LED wall project","layout":"LED wall layout","save_project":"Save project","zoom":"Layout zoom (%)","commercial_title":"Commercial area","comparison":"Standard monitor size comparison"},"fr":{"overview":"Résumé","matrix":"Contrôleur","network":"Réseau","power":"Alimentation","hardware_info":"Informations matériel","panel_details":"Détail des panneaux","project_title":"Projet LED wall","layout":"Disposition LED wall","save_project":"Enregistrer le projet","zoom":"Zoom (%)","commercial_title":"Espace commercial","comparison":"Comparaison avec les moniteurs standard"},"de":{"overview":"Übersicht","matrix":"Controller","network":"Netzwerk","power":"Stromversorgung","hardware_info":"Hardwareinformationen","panel_details":"Paneldetails","project_title":"LED-Wand-Projekt","layout":"LED-Wand-Layout","save_project":"Projekt speichern","zoom":"Zoom (%)","commercial_title":"Vertriebsbereich","comparison":"Größenvergleich mit Standardmonitoren"},"es":{"overview":"Resumen","matrix":"Controlador","network":"Red","power":"Alimentación","hardware_info":"Información de hardware","panel_details":"Detalle de paneles","project_title":"Proyecto LED wall","layout":"Diseño LED wall","save_project":"Guardar proyecto","zoom":"Zoom (%)","commercial_title":"Área comercial","comparison":"Comparación con monitores estándar"}}.items():
    STRINGS.setdefault(_lang, {}).update(_strings)


STRINGS["sq"] = {"overview":"Përmbledhje","matrix":"Kontrolluesi","network":"Rrjeti","power":"Furnizimi me energji","hardware_info":"Informacion mbi pajisjet","panel_details":"Detajet e paneleve","project_title":"Projekti LED wall","layout":"Paraqitja e LED wall","save_project":"Ruaj projektin","zoom":"Zmadhimi (%)","commercial_title":"Zona tregtare","comparison":"Krahasimi i përmasave me monitorët standardë","target_length":"Gjatësia e dëshiruar (m)","cabinet_length":"Gjatësia e kabinetit (mm)","length_m":"Gjatësia (m)","version":"Versioni","sizing_label":"Kriteri i dimensionimit","sizing_nearest":"Përmasat më të afërta","sizing_within":"Brenda përmasave të kërkuara","sizing_cover":"Mbulim i plotë","sizing_nearest_help":"Rrumbullakos secilën anë në numrin më të afërt të kabineteve; përmasat mund të jenë më të mëdha ose më të vogla.","sizing_within_help":"Nuk tejkalon asnjërën nga përmasat e kërkuara. Nëse nuk përshtatet asnjë kabinet, nuk propozohet konfigurim.","sizing_cover_help":"Arrin ose tejkalon të dyja përmasat e kërkuara duke përdorur kabinete të plota."}


def language_selector():
    _, language_col = st.columns([5, 1])
    language_col.selectbox("Lingua / Language", ["it", "en", "fr", "de", "es", "sq"],
                         format_func=lambda v: {"it":"Italiano","en":"English","fr":"Français","de":"Deutsch","es":"Español","sq":"Shqip"}[v],
                         key="ui_language", label_visibility="collapsed")


def tr(key, language=None):
    language = language or st.session_state.get("ui_language", "it")
    return STRINGS.get(language, STRINGS["it"]).get(key, STRINGS["it"].get(key, key))


def render_footer(separator=True):
    st.sidebar.markdown(
        """
        <style>
        [data-testid="stSidebarUserContent"] {
            display: flex;
            flex-direction: column;
            flex: 1 0 auto;
        }
        [data-testid="stSidebarUserContent"] > [data-testid="stVerticalBlock"] {
            flex: 1 0 auto;
        }
        [data-testid="stSidebarContent"] {
            min-height: 100%;
        }
        [data-testid="stSidebarUserContent"] > [data-testid="stVerticalBlock"] >
        [data-testid="stElementContainer"]:has(.led-sidebar-footer) {
            margin-top: auto;
        }
        .led-sidebar-footer {
            padding-top: 1.5rem;
            padding-bottom: .75rem;
            font-size: .8rem;
            opacity: .7;
            line-height: 1.6;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.sidebar.markdown(
        f'<div class="led-sidebar-footer">© {date.today().year} Davide Pedretti Biagioni<br>'
        f"{tr('version')} {APP_VERSION}</div>",
        unsafe_allow_html=True,
    )


def sizing_selector(key, language=None):
    modes = ["nearest", "within", "cover"]
    help_text = "\n\n".join(f"**{tr('sizing_' + mode, language)}:** {tr('sizing_' + mode + '_help', language)}" for mode in modes)
    mode = st.selectbox(tr("sizing_label", language), modes, key=key,
                        format_func=lambda value: tr("sizing_" + value, language),
                        help=help_text)
    st.caption(tr("sizing_" + mode + "_help", language))
    return mode


_UI_LABELS = {
  "Altezza desiderata (m)": [
    "Desired height (m)",
    "Hauteur souhaitée (m)",
    "Gewünschte Höhe (m)",
    "Altura deseada (m)",
    "Lartësia e dëshiruar (m)"
  ],
  "Ambiente": [
    "Environment",
    "Environnement",
    "Umgebung",
    "Entorno",
    "Mjedisi"
  ],
  "Manutenzione": [
    "Maintenance",
    "Maintenance",
    "Wartung",
    "Mantenimiento",
    "Mirëmbajtja"
  ],
  "Prodotto LED": [
    "LED product",
    "Produit LED",
    "LED-Produkt",
    "Producto LED",
    "Produkti LED"
  ],
  "Prodotto a catalogo": [
    "Catalog product",
    "Produit du catalogue",
    "Katalogprodukt",
    "Producto de catálogo",
    "Produkti i katalogut"
  ],
  "Pitch nominale (mm)": [
    "Nominal pitch (mm)",
    "Pas nominal (mm)",
    "Nomineller Pixelabstand (mm)",
    "Paso nominal (mm)",
    "Hapi nominal (mm)"
  ],
  "Configurazione commerciale": [
    "Sales settings",
    "Configuration commerciale",
    "Vertriebseinstellungen",
    "Configuración comercial",
    "Konfigurimi tregtar"
  ],
  "Gestione listino": [
    "Price list management",
    "Gestion des tarifs",
    "Preislistenverwaltung",
    "Gestión de tarifas",
    "Menaxhimi i çmimeve"
  ],
  "Ricarico (%)": [
    "Markup (%)",
    "Majoration (%)",
    "Aufschlag (%)",
    "Recargo (%)",
    "Shtesa (%)"
  ],
  "Ricarico matrici (%)": [
    "Controller markup (%)",
    "Majoration contrôleurs (%)",
    "Controller-Aufschlag (%)",
    "Recargo controladores (%)",
    "Shtesa e kontrolluesve (%)"
  ],
  "Costo acquisto cabinet (€)": [
    "Cabinet purchase cost (€)",
    "Coût d'achat du cabinet (€)",
    "Cabinet-Einkaufspreis (€)",
    "Coste de compra del gabinete (€)",
    "Kostoja e blerjes së kabinetit (€)"
  ],
  "Specifiche pannello": [
    "Panel specifications",
    "Caractéristiques du panneau",
    "Panelspezifikationen",
    "Especificaciones del panel",
    "Specifikimet e panelit"
  ],
  "Potenza massima cabinet (W)": [
    "Maximum cabinet power (W)",
    "Puissance maximale du cabinet (W)",
    "Maximale Cabinet-Leistung (W)",
    "Potencia máxima del gabinete (W)",
    "Fuqia maksimale e kabinetit (W)"
  ],
  "Ore giornaliere": [
    "Daily hours",
    "Heures quotidiennes",
    "Stunden pro Tag",
    "Horas diarias",
    "Orët ditore"
  ],
  "Tariffa €/kWh": [
    "Rate €/kWh",
    "Tarif €/kWh",
    "Tarif €/kWh",
    "Tarifa €/kWh",
    "Tarifa €/kWh"
  ],
  "Salva preventivo": [
    "Save quotation",
    "Enregistrer le devis",
    "Angebot speichern",
    "Guardar presupuesto",
    "Ruaj ofertën"
  ],
  "Scarica archivio JSON": [
    "Download JSON archive",
    "Télécharger l'archive JSON",
    "JSON-Archiv herunterladen",
    "Descargar archivo JSON",
    "Shkarko arkivin JSON"
  ],
  "Scarica manuale utente (PDF)": [
    "Download user guide (PDF)",
    "Télécharger le manuel (PDF)",
    "Benutzerhandbuch herunterladen (PDF)",
    "Descargar manual (PDF)",
    "Shkarko manualin (PDF)"
  ]
}
for _label, _values in _UI_LABELS.items():
    STRINGS['it'][_label] = _label
    for _lang, _value in zip(('en','fr','de','es','sq'), _values):
        STRINGS[_lang][_label] = _value


# Snapshot of reviewed-source Google Sheets translations (provisional).
_SHEET_LABELS = {
  "Server-side access gate and public calculator.": [
    "Server-side access gate and public calculator.",
    "Portail d'accès côté serveur et calculatrice publique.",
    "Serverseitiges Zugangstor und öffentlicher Taschenrechner.",
    "Puerta de acceso del lado del servidor y calculadora pública.",
    "Portë hyrjeje nga ana e serverit dhe kalkulator publik."
  ],
  "LED wall": [
    "LED wall",
    "Mur LED",
    "LED-Wand",
    "Pared LED",
    "Mur LED"
  ],
  "Clicca sull’icona di espansione dell’immagine per ingrandire il confronto.": [
    "Click on the image expand icon to enlarge the comparison.",
    "Cliquez sur l'icône d'agrandissement de l'image pour agrandir la comparaison.",
    "Klicken Sie auf das Symbol zum Vergrößern des Bildes, um den Vergleich zu vergrößern.",
    "Haz clic en el icono de ampliar la imagen para ver la comparación en tamaño mayor.",
    "Klikoni mbi ikonën e zgjerimit të imazhit për të zmadhuar krahasimin."
  ],
  "Diagonale equivalente LED wall": [
    "Equivalent diagonal LED wall",
    "Équivalent à un mur LED diagonal",
    "Äquivalente diagonale LED-Wand",
    "Pared LED diagonal equivalente",
    "Mur LED diagonal ekuivalent"
  ],
  "Altezza (m)": [
    "Height (m)",
    "Hauteur (m)",
    "Höhe (m)",
    "Altura (m)",
    "Lartësia (m)"
  ],
  "Superficie (m²)": [
    "Surface area (m²)",
    "Surface (m²)",
    "Oberfläche (m²)",
    "Superficie (m²)",
    "Sipërfaqja (m²)"
  ],
  "LED / monitor (area)": [
    "LED / monitor (area)",
    "LED / moniteur (zone)",
    "LED-/Monitor (Bereich)",
    "LED / monitor (área)",
    "LED / monitor (zona)"
  ],
  "Configurazione commerciale": [
    "Commercial configuration",
    "Configuration commerciale",
    "Kommerzielle Konfiguration",
    "Configuración comercial",
    "Konfigurimi komercial"
  ],
  "Configurazione temporanea, valida solo per questa sessione.": [
    "Temporary configuration, valid for this session only.",
    "Configuration temporaire, valable uniquement pour cette session.",
    "Temporäre Konfiguration, nur für diese Sitzung gültig.",
    "Configuración temporal, válida únicamente para esta sesión.",
    "Konfigurim i përkohshëm, i vlefshëm vetëm për këtë seancë."
  ],
  "Costo acquisto cabinet (€)": [
    "Cabinet purchase cost (€)",
    "Coût d'achat de l'armoire (€)",
    "Kosten für den Schrankkauf (€)",
    "Coste de compra del mueble (€)",
    "Kostoja e blerjes së kabinetit (€)"
  ],
  "Costo acquisto {code} (€)": [
    "Purchase cost {code} (€)",
    "Coût d'achat {code} (€)",
    "Kaufpreis {code} (€)",
    "Coste de compra {code} (€)",
    "Kostoja e blerjes {kod} (€)"
  ],
  "Ricarico (%)": [
    "Markup (%)",
    "Marge (%)",
    "Aufschlag (%)",
    "Margen de beneficio (%)",
    "Markimi (%)"
  ],
  "Ricarico matrici (%)": [
    "Matrix markup (%)",
    "Marge de la matrice (%)",
    "Matrixaufschlag (%)",
    "Margen de la matriz (%)",
    "Shënimi i matricës (%)"
  ],
  "Prezzo vendita cabinet (IVA esclusa)": [
    "Cabinet selling price (VAT excluded)",
    "Prix ​​de vente du meuble (TVA non comprise)",
    "Verkaufspreis des Schranks (ohne MwSt.)",
    "Precio de venta del mueble (IVA excluido)",
    "Çmimi i shitjes së kabinetit (pa TVSH)"
  ],
  "€ {unit:,.2f}": [
    "€ {unit:,.2f}",
    "€ {unité:,.2f}",
    "€ {unit:,.2f}",
    "€ {unidad:,.2f}",
    "€ {njësi:,.2f}"
  ],
  "Totale vendita cabinet (IVA esclusa)": [
    "Cabinet sales total (VAT excluded)",
    "Total des ventes d'armoires (TVA exclue)",
    "Gesamtumsatz Schränke (ohne MwSt.)",
    "Total de ventas de gabinetes (IVA excluido)",
    "Totali i shitjeve të kabineteve (pa TVSH)"
  ],
  "€ {unit * count:,.2f}": [
    "€ {unit * count:,.2f}",
    "€ {unité * nombre:,.2f}",
    "€ {unit * count:,.2f}",
    "€ {unidad * recuento:,.2f}",
    "€ {njësi * numërimi:,.2f}"
  ],
  "Calcolatore pubblico · nessun accesso richiesto": [
    "Public calculator · no login required",
    "Calculatrice publique · aucune connexion requise",
    "Öffentlicher Taschenrechner · Keine Anmeldung erforderlich",
    "Calculadora pública · No se requiere iniciar sesión",
    "Kalkulator publik · nuk kërkohet hyrje"
  ],
  "Prodotto LED": [
    "LED product",
    "Produit LED",
    "LED-Produkt",
    "producto LED",
    "Produkt LED"
  ],
  "Manuale": [
    "Manual",
    "Manuel",
    "Handbuch",
    "Manual",
    "Manual"
  ],
  "Ambiente": [
    "Environment",
    "Environnement",
    "Umfeld",
    "Ambiente",
    "Mjedisi"
  ],
  "Manutenzione": [
    "Maintenance",
    "Entretien",
    "Wartung",
    "Mantenimiento",
    "Mirëmbajtje"
  ],
  "Altezza desiderata (m)": [
    "Desired height (m)",
    "Hauteur souhaitée (m)",
    "Gewünschte Höhe (m)",
    "Altura deseada (m)",
    "Lartësia e dëshiruar (m)"
  ],
  "Altezza cabinet (mm)": [
    "Cabinet height (mm)",
    "Hauteur du meuble (mm)",
    "Schrankhöhe (mm)",
    "Altura del mueble (mm)",
    "Lartësia e kabinetit (mm)"
  ],
  "Pitch nominale (mm)": [
    "Nominal pitch (mm)",
    "Pas nominal (mm)",
    "Nennsteigung (mm)",
    "Paso nominal (mm)",
    "Hapi nominal (mm)"
  ],
  "Nessun cabinet intero rientra nelle dimensioni.": [
    "No entire cabinet fits within dimensions.",
    "Aucun meuble entier ne rentre dans ces dimensions.",
    "Kein ganzer Schrank passt in die vorgegebenen Maße.",
    "Ningún mueble completo cabe dentro de las dimensiones.",
    "Asnjë kabinet i tërë nuk përshtatet brenda dimensioneve."
  ],
  "Conosco la risoluzione nativa del cabinet": [
    "I know the native resolution of the cabinet",
    "Je connais la résolution native de l'armoire",
    "Ich kenne die ursprüngliche Auflösung des Kabinetts.",
    "Conozco la resolución nativa del gabinete.",
    "Unë e di rezolutën vendase të kabinetit"
  ],
  "Pixel orizzontali cabinet": [
    "Cabinet horizontal pixels",
    "pixels horizontaux de l'armoire",
    "horizontale Pixel des Gehäuses",
    "píxeles horizontales del gabinete",
    "Pikselë horizontale të kabinetit"
  ],
  "Pixel verticali cabinet": [
    "Vertical cabinet pixels",
    "pixels verticaux de l'armoire",
    "Vertikale Gehäusepixel",
    "píxeles de gabinetes verticales",
    "Pikselë vertikalë të kabinetit"
  ],
  "Risoluzione matematica stimata: verificare i pixel nativi del produttore.": [
    "Estimated mathematical resolution: Check the manufacturer's native pixels.",
    "Résolution mathématique estimée : vérifiez les pixels natifs du fabricant.",
    "Geschätzte mathematische Auflösung: Überprüfen Sie die vom Hersteller angegebenen nativen Pixel.",
    "Resolución matemática estimada: Consulte los píxeles nativos del fabricante.",
    "Rezolucioni matematik i vlerësuar: Kontrolloni pikselët nativë të prodhuesit."
  ],
  "Cabinet": [
    "Cabinet",
    "Armoire",
    "Kabinett",
    "Gabinete",
    "Kabineti"
  ],
  "Dimensioni": [
    "Dimensions",
    "Dimensions",
    "Abmessungen",
    "Dimensiones",
    "Përmasat"
  ],
  "Risoluzione": [
    "Resolution",
    "Résolution",
    "Auflösung",
    "Resolución",
    "Rezolucioni"
  ],
  "Distanza minima: {minimum:.2f} m": [
    "Minimum distance: {minimum:.2f} m",
    "Distance minimale : {minimum:.2f} m",
    "Mindestabstand: {minimum:.2f} m",
    "Distancia mínima: {mínimo:.2f} m",
    "Distanca minimale: {minimum: 0.2f} m"
  ],
  "Potenza massima cabinet (W)": [
    "Maximum cabinet power (W)",
    "Puissance maximale du boîtier (W)",
    "Maximale Gehäuseleistung (W)",
    "Potencia máxima del gabinete (W)",
    "Fuqia maksimale e kabinetit (W)"
  ],
  "Assorbimento medio (%)": [
    "Average absorption (%)",
    "Absorption moyenne (%)",
    "Durchschnittliche Absorption (%)",
    "Absorción media (%)",
    "Thithja mesatare (%)"
  ],
  "Ore giornaliere": [
    "Hours per day",
    "Heures par jour",
    "Stunden pro Tag",
    "Horas por día",
    "Orë në ditë"
  ],
  "Tariffa €/kWh": [
    "Rate €/kWh",
    "Tarif €/kWh",
    "Preis €/kWh",
    "Tarifa €/kWh",
    "Çmimi €/kWh"
  ],
  "Stima annua (365 giorni): {kwh:,.0f} kWh · € {cost:,.2f}": [
    "Annual estimate (365 days): {kwh:,.0f} kWh € {cost:,.2f}",
    "Estimation annuelle (365 jours) : {kWh:,.0f} kWh € {coût:,.2f}",
    "Jährliche Schätzung (365 Tage): {kWh:,.0f} kWh € {Kosten:,.2f}",
    "Estimación anual (365 días): {kwh:,.0f} kWh € {cost:,.2f}",
    "Vlerësim vjetor (365 ditë): {kwh:,.0f} kWh € {kosto:,.2f}"
  ],
  "Progetto · riservata": [
    "Project · reserved",
    "Projet · réservé",
    "Projekt · reserviert",
    "Proyecto · reservado",
    "Projekti · i rezervuar"
  ],
  "Continua nell’area progetto": [
    "Continue in the project area",
    "Continuez dans la zone du projet",
    "Im Projektgebiet fortfahren",
    "Continuar en el área del proyecto",
    "Vazhdo në zonën e projektit"
  ],
  "Schemi tecnici e download PDF di progetto sono riservati agli utenti autorizzati.": [
    "Technical diagrams and project PDF downloads are reserved for authorized users.",
    "Les schémas techniques et les fichiers PDF des projets sont réservés aux utilisateurs autorisés.",
    "Technische Diagramme und Projekt-PDF-Downloads sind autorisierten Benutzern vorbehalten.",
    "Los diagramas técnicos y las descargas de archivos PDF de los proyectos están reservados para usuarios autorizados.",
    "Diagramet teknike dhe shkarkimet e PDF-ve të projektit janë të rezervuara për përdoruesit e autorizuar."
  ],
  "LED Wall Designer": [
    "LED Wall Designer",
    "Concepteur de murs LED",
    "LED-Wanddesigner",
    "Diseñador de pantallas LED",
    "Dizajner Muri LED"
  ],
  "Area di lavoro": [
    "Work area",
    "Zone de travail",
    "Arbeitsbereich",
    "Área de trabajo",
    "Zona e punës"
  ],
  "Commerciale · pubblica": [
    "Commercial · public",
    "Commercial · public",
    "Gewerblich · öffentlich",
    "Comercial · público",
    "Komercial · publik"
  ],
  "Esci da Google": [
    "Sign out of Google",
    "Se déconnecter de Google",
    "Google abmelden",
    "Cerrar sesión en Google",
    "Dil nga Google"
  ],
  "google logout user=%s": [
    "google logout user=%s",
    "Déconnexion Google utilisateur=%s",
    "Google-Abmeldung Benutzer=%s",
    "Cerrar sesión en Google usuario=%s",
    "përdoruesi i daljes nga google = %s"
  ],
  "Esci dall'account": [
    "Log out of your account",
    "Déconnectez-vous de votre compte",
    "Melde dich von deinem Konto ab",
    "Cierra sesión en tu cuenta.",
    "Dil nga llogaria jote"
  ],
  "logout user=%s": [
    "logout user=%s",
    "déconnexion utilisateur=%s",
    "Benutzer abmelden=%s",
    "Cerrar sesión del usuario=%s",
    "përdoruesi i daljes = %s"
  ],
  "google login user=%s": [
    "google login user=%s",
    "Utilisateur de connexion Google = %s",
    "Google-Benutzername=%s",
    "Usuario de inicio de sesión de Google=%s",
    "përdoruesi i hyrjes në Google = %s"
  ],
  "Accesso Google: ": [
    "Google Login:",
    "Connexion Google :",
    "Google-Anmeldung:",
    "Inicio de sesión de Google:",
    "Hyrja në Google:"
  ],
  "Account Google non autorizzato o email non verificata.": [
    "Unauthorized Google account or unverified email.",
    "Compte Google non autorisé ou adresse e-mail non vérifiée.",
    "Nicht autorisiertes Google-Konto oder nicht verifizierte E-Mail-Adresse.",
    "Cuenta de Google no autorizada o correo electrónico no verificado.",
    "Llogari Google e paautorizuar ose email i paverifikuar."
  ],
  "Accesso: ": [
    "Access: ",
    "Accéder: ",
    "Zugang: ",
    "Acceso: ",
    "Qasja:"
  ],
  "Area progetto riservata": [
    "Reserved project area",
    "Zone de projet réservée",
    "Reserviertes Projektgebiet",
    "Área de proyecto reservada",
    "Zona e rezervuar e projektit"
  ],
  "Accedi con Google": [
    "Sign in with Google",
    "Se connecter avec Google",
    "Mit Google anmelden",
    "Iniciar sesión con Google",
    "Hyr me Google"
  ],
  "Accesso Google in attesa di configurazione.": [
    "Google sign in waiting to be set up.",
    "Connexion Google en attente de configuration.",
    "Google-Anmeldung muss noch eingerichtet werden.",
    "Inicio de sesión de Google pendiente de configuración.",
    "Identifikimi në Google është në pritje të konfigurimit."
  ],
  "Accesso non configurato. Contattare l'amministratore.": [
    "Access not configured. Contact your administrator.",
    "Accès non configuré. Veuillez contacter votre administrateur.",
    "Zugriff nicht konfiguriert. Wenden Sie sich an Ihren Administrator.",
    "Acceso no configurado. Póngase en contacto con su administrador.",
    "Qasja nuk është konfiguruar. Kontaktoni administratorin tuaj."
  ],
  "Utente": [
    "User",
    "Utilisateur",
    "Benutzer",
    "Usuario",
    "Përdoruesi"
  ],
  "Password": [
    "Password",
    "Mot de passe",
    "Passwort",
    "Contraseña",
    "Fjalëkalimi"
  ],
  "Accedi": [
    "Sign in",
    "Se connecter",
    "anmelden",
    "Iniciar sesión",
    "Hyr"
  ],
  "Attendi prima di riprovare.": [
    "Please wait before trying again.",
    "Veuillez patienter avant de réessayer.",
    "Bitte warten Sie, bevor Sie es erneut versuchen.",
    "Por favor, espere antes de intentarlo de nuevo.",
    "Ju lutem prisni përpara se të provoni përsëri."
  ],
  "login success user=%s": [
    "login success user=%s",
    "Connexion réussie, utilisateur = %s",
    "Anmeldung erfolgreich, Benutzer=%s",
    "Inicio de sesión exitoso usuario=%s",
    "hyrja me sukses përdoruesi=%s"
  ],
  "engineering login failed": [
    "engineering login failed",
    "Échec de la connexion au service d'ingénierie",
    "Anmeldung des Engineering-Teams fehlgeschlagen",
    "Falló el inicio de sesión de ingeniería.",
    "Hyrja në inxhinieri dështoi"
  ],
  "Credenziali non valide.": [
    "Invalid credentials.",
    "Identifiants invalides.",
    "Ungültige Anmeldeinformationen.",
    "Credenciales no válidas.",
    "Kredencialet janë të pavlefshme."
  ],
  "LED wall calculator": [
    "LED wall calculator",
    "Calculatrice murale LED",
    "LED-Wandrechner",
    "Calculadora de pared LED",
    "Llogaritësi i murit LED"
  ],
  "Da definire": [
    "To be defined",
    "À définir",
    "Wird noch definiert",
    "Por definir",
    "Për t'u përcaktuar"
  ],
  "Configurazione commerciale importata nell'area progetto.": [
    "Business configuration imported into the project area.",
    "Configuration métier importée dans la zone de projet.",
    "Die Geschäftskonfiguration wurde in den Projektbereich importiert.",
    "Configuración empresarial importada al área del proyecto.",
    "Konfigurimi i biznesit u importua në zonën e projektit."
  ],
  "Specifiche pannello": [
    "Panel Specifications",
    "Spécifications du panneau",
    "Panel-Spezifikationen",
    "Especificaciones del panel",
    "Specifikimet e Panelit"
  ],
  "Cambia tema dal menu in alto a destra → Settings → Appearance.": [
    "Change theme from the top right menu → Settings → Appearance.",
    "Changez le thème depuis le menu en haut à droite → Paramètres → Apparence.",
    "Das Design kann über das Menü oben rechts → Einstellungen → Darstellung geändert werden.",
    "Cambia el tema desde el menú superior derecho → Ajustes → Apariencia.",
    "Ndrysho temën nga menyja lart djathtas → Cilësimet → Pamja."
  ],
  "Prodotto a catalogo": [
    "Product in the catalog",
    "Produit du catalogue",
    "Produkt im Katalog",
    "Producto en el catálogo",
    "Produkti në katalog"
  ],
  "Inserimento manuale": [
    "Manual entry",
    "Saisie manuelle",
    "Manuelle Eingabe",
    "Entrada manual",
    "Hyrje manuale"
  ],
  "Tipo di pannello": [
    "Panel type",
    "Type de panneau",
    "Paneltyp",
    "Tipo de panel",
    "Lloji i panelit"
  ],
  "Seleziona un profilo salvato oppure inserisci le specifiche manualmente.": [
    "Select a saved profile or enter the specifications manually.",
    "Sélectionnez un profil enregistré ou saisissez les spécifications manuellement.",
    "Wählen Sie ein gespeichertes Profil aus oder geben Sie die Spezifikationen manuell ein.",
    "Seleccione un perfil guardado o introduzca las especificaciones manualmente.",
    "Zgjidhni një profil të ruajtur ose futni specifikimet manualisht."
  ],
  "Larghezza pannello (mm)": [
    "Panel width (mm)",
    "Largeur du panneau (mm)",
    "Paneelbreite (mm)",
    "Ancho del panel (mm)",
    "Gjerësia e panelit (mm)"
  ],
  "Dimensione base del singolo pannello in millimetri": [
    "Basic size of the single panel in millimeters",
    "Dimensions de base du panneau unique en millimètres",
    "Grundgröße des einzelnen Paneels in Millimetern",
    "Tamaño básico del panel individual en milímetros",
    "Madhësia bazë e panelit të vetëm në milimetra"
  ],
  "Altezza pannello (mm)": [
    "Panel height (mm)",
    "Hauteur du panneau (mm)",
    "Paneelhöhe (mm)",
    "Altura del panel (mm)",
    "Lartësia e panelit (mm)"
  ],
  "Dimensione altezza del singolo pannello in millimetri": [
    "Single panel height dimension in millimeters",
    "Hauteur d'un panneau unique en millimètres",
    "Höhenabmessung eines einzelnen Paneels in Millimetern",
    "Dimensiones de la altura de un solo panel en milímetros",
    "Dimensioni i lartësisë së një paneli të vetëm në milimetra"
  ],
  "Pixel Pitch (mm)": [
    "Pixel Pitch (mm)",
    "Pas de pixel (mm)",
    "Pixelabstand (mm)",
    "Paso de píxeles (mm)",
    "Hapësira e pikselit (mm)"
  ],
  "Distanza tra due pixel adiacenti (pixel pitch) in millimetri": [
    "Distance between two adjacent pixels (pixel pitch) in millimeters",
    "Distance entre deux pixels adjacents (pas de pixel) en millimètres",
    "Abstand zwischen zwei benachbarten Pixeln (Pixelabstand) in Millimetern",
    "Distancia entre dos píxeles adyacentes (paso de píxel) en milímetros",
    "Distanca midis dy pikselëve ngjitur (pikeli i pjerrët) në milimetra"
  ],
  "Assorbimento massimo per pannello (W)": [
    "Maximum power consumption per panel (W)",
    "Consommation électrique maximale par panneau (W)",
    "Maximale Leistungsaufnahme pro Panel (W)",
    "Consumo máximo de energía por panel (W)",
    "Konsumi maksimal i energjisë për panel (W)"
  ],
  "Valore massimo dichiarato dal produttore; lascia 0 se non disponibile.": [
    "Maximum value declared by the manufacturer; leave 0 if not available.",
    "Valeur maximale déclarée par le fabricant ; indiquer 0 si non disponible.",
    "Vom Hersteller angegebener Maximalwert; falls nicht verfügbar, 0 eintragen.",
    "Valor máximo declarado por el fabricante; deje 0 si no está disponible.",
    "Vlera maksimale e deklaruar nga prodhuesi; lini 0 nëse nuk është e disponueshme."
  ],
  "N° pannelli di base (orizzontale)": [
    "No. of base panels (horizontal)",
    "Nombre de panneaux de base (horizontaux)",
    "Anzahl der Basisplatten (horizontal)",
    "Número de paneles base (horizontales)",
    "Numri i paneleve bazë (horizontale)"
  ],
  "Quanti pannelli affiancati sull'asse orizzontale": [
    "How many panels side by side on the horizontal axis",
    "Combien de panneaux côte à côte sur l'axe horizontal",
    "Wie viele Paneele liegen nebeneinander auf der horizontalen Achse?",
    "¿Cuántos paneles hay uno al lado del otro en el eje horizontal?",
    "Sa panele krah për krah në boshtin horizontal"
  ],
  "N° pannelli in altezza (verticale)": [
    "Number of panels in height (vertical)",
    "Nombre de panneaux en hauteur (verticale)",
    "Anzahl der Paneele in der Höhe (vertikal)",
    "Número de paneles en altura (vertical)",
    "Numri i paneleve në lartësi (vertikale)"
  ],
  "Quanti pannelli impilati sull'asse verticale": [
    "How many panels stacked on the vertical axis",
    "Combien de panneaux sont empilés sur l'axe vertical",
    "Wie viele Paneele sind auf der vertikalen Achse gestapelt?",
    "¿Cuántos paneles se pueden apilar en el eje vertical?",
    "Sa panele të grumbulluara në boshtin vertikal"
  ],
  "Usa risoluzione nativa cabinet": [
    "Use native cabinet resolution",
    "Utiliser la résolution native du cabinet",
    "Verwenden Sie die native Schrankauflösung",
    "Utilice la resolución nativa del gabinete.",
    "Përdorni rezolucionin nativ të kabinetit"
  ],
  "Dimensionamento da misure desiderate": [
    "Sizing from desired measurements",
    "Taille à partir des mesures souhaitées",
    "Größenbestimmung anhand der gewünschten Maße",
    "Tallas a partir de las medidas deseadas",
    "Madhësia nga matjet e dëshiruara"
  ],
  "Larghezza desiderata (m)": [
    "Desired width (m)",
    "Largeur souhaitée (m)",
    "Gewünschte Breite (m)",
    "Ancho deseado (m)",
    "Gjerësia e dëshiruar (m)"
  ],
  "Proposta: {nx} × {ny} cabinet": [
    "Proposal: {nx} × {ny} cabinet",
    "Proposition : {nx} × {ny} cabinet",
    "Vorschlag: {nx} × {ny} Kabinett",
    "Propuesta: {nx} × {ny} gabinete",
    "Propozimi: {nx} × {ny} kabinet"
  ],
  "Dimensioni: {nx * panel_width_mm / 1000:.3f} × {ny * panel_height_mm / 1000:.3f} m": [
    "Dimensions: {nx * panel_width_mm / 1000:.3f} × {ny * panel_height_mm / 1000:.3f} m",
    "Dimensions : {nx * largeur_panneau_mm / 1000:.3f} × {ny * hauteur_panneau_mm / 1000:.3f} m",
    "Abmessungen: {nx * panel_width_mm / 1000:.3f} × {ny * panel_height_mm / 1000:.3f} m",
    "Dimensiones: {nx * ancho_del_panel_mm / 1000:.3f} × {ny * alto_del_panel_mm / 1000:.3f} m",
    "Përmasat: {nx * gjerësia_e_panelit_mm / 1000:.3f} × {ny * lartësia_e_panelit_mm / 1000:.3f} m"
  ],
  "Applica dimensionamento": [
    "Apply sizing",
    "Appliquer le dimensionnement",
    "Größenangaben anwenden",
    "Aplicar tallaje",
    "Zbato madhësinë"
  ],
  "Nessun cabinet intero rientra nelle misure.": [
    "No entire cabinet fits within the measurements.",
    "Aucun meuble entier ne rentre dans ces dimensions.",
    "Kein ganzer Schrank passt innerhalb der vorgegebenen Maße.",
    "Ningún mueble completo cabe dentro de las medidas.",
    "Asnjë kabinet i tërë nuk përshtatet brenda matjeve."
  ],
  "Produttore: {selected_profile['manufacturer']} · ": [
    "Manufacturer: {selected_profile['manufacturer']} · ",
    "Fabricant : {selected_profile['manufacturer']} ·",
    "Hersteller: {selected_profile['manufacturer']} ·",
    "Fabricante: {selected_profile['manufacturer']} ·",
    "Prodhuesi: {selected_profile['manufacturer']} ·"
  ],
  "Progetto: {selected_profile['project']}": [
    "Project: {selected_profile['project']}",
    "Projet : {selected_profile['project']}",
    "Projekt: {selected_profile['project']}",
    "Proyecto: {selected_profile['project']}",
    "Projekti: {selected_profile['project']}"
  ],
  "Aggiungi un profilo": [
    "Add a profile",
    "Ajouter un profil",
    "Profil hinzufügen",
    "Agregar un perfil",
    "Shto një profil"
  ],
  "Vengono salvati layout, assorbimento massimo per pannello e schema di cablaggio.": [
    "The layout, maximum power consumption per panel and wiring diagram are saved.",
    "Le schéma d'implantation, la consommation électrique maximale par panneau et le schéma de câblage sont enregistrés.",
    "Das Layout, der maximale Stromverbrauch pro Panel und der Schaltplan werden gespeichert.",
    "Se guardan la distribución, el consumo máximo de energía por panel y el diagrama de cableado.",
    "Paraqitja, konsumi maksimal i energjisë për panel dhe diagrama e instalimeve elektrike ruhen."
  ],
  "Nome del pannello": [
    "Panel name",
    "Nom du panneau",
    "Panelname",
    "Nombre del panel",
    "Emri i panelit"
  ],
  "Progetto associato": [
    "Associated project",
    "Projet associé",
    "Zugehöriges Projekt",
    "Proyecto asociado",
    "Projekt i lidhur"
  ],
  "Aggiungi all'archivio": [
    "Add to archive",
    "Ajouter aux archives",
    "Zum Archiv hinzufügen",
    "Agregar al archivo",
    "Shto në arkiv"
  ],
  "Profilo '{profile_name.strip()}' aggiunto.": [
    "Profile '{profile_name.strip()}' added.",
    "Profil '{profile_name.strip()}' ajouté.",
    "Profil '{profile_name.strip()}' hinzugefügt.",
    "Perfil '{profile_name.strip()}' añadido.",
    "Profili '{profile_name.strip()}' u shtua."
  ],
  "Modifica o duplica il profilo selezionato": [
    "Edit or duplicate the selected profile",
    "Modifier ou dupliquer le profil sélectionné",
    "Bearbeiten oder duplizieren Sie das ausgewählte Profil",
    "Edita o duplica el perfil seleccionado.",
    "Modifiko ose kopjo profilin e zgjedhur"
  ],
  "Larghezza (mm)": [
    "Width (mm)",
    "Largeur (mm)",
    "Breite (mm)",
    "Ancho (mm)",
    "Gjerësia (mm)"
  ],
  "Altezza (mm)": [
    "Height (mm)",
    "Hauteur (mm)",
    "Höhe (mm)",
    "Altura (mm)",
    "Lartësia (mm)"
  ],
  "Pixel pitch (mm)": [
    "Pixel pitch (mm)",
    "Pas de pixel (mm)",
    "Pixelabstand (mm)",
    "Paso de píxeles (mm)",
    "Hapësira e pikselit (mm)"
  ],
  "Assorbimento massimo (W)": [
    "Maximum power consumption (W)",
    "Consommation électrique maximale (W)",
    "Maximale Leistungsaufnahme (W)",
    "Consumo máximo de energía (W)",
    "Konsumi maksimal i energjisë (W)"
  ],
  "Pannelli orizzontali": [
    "Horizontal panels",
    "Panneaux horizontaux",
    "Horizontale Paneele",
    "Paneles horizontales",
    "Panele horizontale"
  ],
  "Pannelli verticali": [
    "Vertical panels",
    "panneaux verticaux",
    "Vertikale Paneele",
    "Paneles verticales",
    "Panele vertikale"
  ],
  "Salva modifiche": [
    "Save changes",
    "Enregistrer les modifications",
    "Änderungen speichern",
    "Guardar cambios",
    "Ruaj ndryshimet"
  ],
  "Profilo '{edit_name.strip()}' aggiornato.": [
    "Profile '{edit_name.strip()}' updated.",
    "Profil '{edit_name.strip()}' mis à jour.",
    "Profil '{edit_name.strip()}' aktualisiert.",
    "Perfil '{edit_name.strip()}' actualizado.",
    "Profili '{edit_name.strip()}' u përditësua."
  ],
  "La copia mantiene le specifiche del profilo selezionato.": [
    "The copy retains the specifications of the selected profile.",
    "La copie conserve les spécifications du profil sélectionné.",
    "Die Kopie behält die Spezifikationen des ausgewählten Profils bei.",
    "La copia conserva las especificaciones del perfil seleccionado.",
    "Kopja ruan specifikimet e profilit të zgjedhur."
  ],
  "Nome della copia": [
    "Copy name",
    "Copier le nom",
    "Name kopieren",
    "Copiar nombre",
    "Kopjo emrin"
  ],
  "Duplica profilo": [
    "Duplicate profile",
    "Profil en double",
    "Doppeltes Profil",
    "Perfil duplicado",
    "Profil i dyfishtë"
  ],
  "Copia '{duplicate_name.strip()}' aggiunta all'archivio.": [
    "Copy '{duplicate_name.strip()}' added to archive.",
    "Copie '{duplicate_name.strip()}' ajoutée à l'archive.",
    "Kopie '{duplicate_name.strip()}' zum Archiv hinzugefügt.",
    "Se agregó al archivo la copia '{duplicate_name.strip()}'.",
    "Kopja e '{duplicate_name.strip()}' u shtua në arkiv."
  ],
  "Scarica archivio JSON": [
    "Download JSON archive",
    "Télécharger l'archive JSON",
    "JSON-Archiv herunterladen",
    "Descargar archivo JSON",
    "Shkarkoni arkivin JSON"
  ],
  "Su Streamlit Cloud, scarica e versiona il JSON aggiornato nel repository ": [
    "On Streamlit Cloud, download and version the updated JSON in the repository",
    "Sur Streamlit Cloud, téléchargez et versionnez le fichier JSON mis à jour dans le dépôt.",
    "Laden Sie auf Streamlit Cloud die aktualisierte JSON-Datei aus dem Repository herunter und versionieren Sie sie.",
    "En Streamlit Cloud, descargue y versione el JSON actualizado en el repositorio.",
    "Në Streamlit Cloud, shkarkoni dhe versiononi JSON-in e përditësuar në depo."
  ],
  "per conservare i profili anche dopo un nuovo deploy.": [
    "to preserve profiles even after a new deployment.",
    "pour préserver les profils même après un nouveau déploiement.",
    "Profile auch nach einer Neuinstallation beibehalten.",
    "para conservar los perfiles incluso después de una nueva implementación.",
    "për të ruajtur profilet edhe pas një vendosjeje të re."
  ],
  "Versione applicazione: v{APP_VERSION}": [
    "Application version: v{APP_VERSION}",
    "Version de l'application : v{APP_VERSION}",
    "Anwendungsversion: v{APP_VERSION}",
    "Versión de la aplicación: v{APP_VERSION}",
    "Versioni i aplikacionit: v{APP_VERSION}"
  ],
  "Scarica manuale utente (PDF)": [
    "Download user manual (PDF)",
    "Télécharger le manuel d'utilisation (PDF)",
    "Benutzerhandbuch herunterladen (PDF)",
    "Descargar manual de usuario (PDF)",
    "Shkarko manualin e përdoruesit (PDF)"
  ],
  "Risoluzione totale (L × A)": [
    "Total resolution (W × H)",
    "Résolution totale (L × H)",
    "Gesamtauflösung (B × H)",
    "Resolución total (Ancho × Alto)",
    "Rezolucioni total (Gj × L)"
  ],
  "Pixel totali LED": [
    "Total LED pixels",
    "Pixels LED totaux",
    "Gesamtzahl der LED-Pixel",
    "Total de píxeles LED",
    "Totali i pikselëve LED"
  ],
  "Pannello pixel (L × A)": [
    "Pixel panel (W × H)",
    "Panneau de pixels (L × H)",
    "Pixelpanel (B × H)",
    "Panel de píxeles (Ancho × Alto)",
    "Paneli i pikselëve (Gj × L)"
  ],
  "Dimensione wall (m)": [
    "Wall size (m)",
    "Dimensions du mur (m)",
    "Wandgröße (m)",
    "Tamaño de la pared (m)",
    "Madhësia e murit (m)"
  ],
  "Densità pixel/m²": [
    "Pixel density/m²",
    "Densité de pixels/m²",
    "Pixeldichte/m²",
    "Densidad de píxeles/m²",
    "Dendësia e pikselëve/m²"
  ],
  "assorb. n.d.": [
    "absorb. n.d.",
    "absorber. s.d.",
    "absorb. n.d.",
    "absorber. s.f.",
    "thith. n.d."
  ],
  "Colonna (x)": [
    "Column (x)",
    "Colonne (x)",
    "Spalte (x)",
    "Columna (x)",
    "Kolona (x)"
  ],
  "Riga (y)": [
    "Row (y)",
    "Ligne (y)",
    "Zeile (y)",
    "Fila (y)",
    "Rreshti (y)"
  ],
  "Pixel X": [
    "Pixel X",
    "Pixel X",
    "Pixel X",
    "Pixel X",
    "Pixel X"
  ],
  "Pixel Y": [
    "Pixel Y",
    "Pixel Y",
    "Pixel Y",
    "Pixel Y",
    "Pixel Y"
  ],
  "Area pixel": [
    "Pixel area",
    "Zone de pixels",
    "Pixelbereich",
    "Área de píxeles",
    "Zona e pikselëve"
  ],
  "Dimensionamento pannelli, hardware NovaStar e assorbimento elettrico.": [
    "Panel sizing, NovaStar hardware, and power consumption.",
    "Dimensionnement des panneaux, matériel NovaStar et consommation d'énergie.",
    "Panelgröße, NovaStar-Hardware und Stromverbrauch.",
    "Dimensionamiento del panel, hardware NovaStar y consumo de energía.",
    "Madhësia e panelit, pajisjet NovaStar dhe konsumi i energjisë."
  ],
  "Profilo: {selected_profile['name']} · {selected_profile['manufacturer']} · ": [
    "Profile: {selected_profile['name']} · {selected_profile['manufacturer']} · ",
    "Profil : {selected_profile['name']} · {selected_profile['manufacturer']} ·",
    "Profil: {selected_profile['name']} · {selected_profile['manufacturer']} ·",
    "Perfil: {selected_profile['name']} · {selected_profile['manufacturer']} ·",
    "Profili: {selected_profile['name']} · {selected_profile['manufacturer']} ·"
  ],
  "Progetto {selected_profile['project']}": [
    "Project {selected_profile['project']}",
    "Projet {selected_profile['project']}",
    "Projekt {selected_profile['project']}",
    "Proyecto {selected_profile['project']}",
    "Projekti {selected_profile['project']}"
  ],
  "Configura la matrice, poi rete e alimentazione. Il disegno è sopra le tre schede operative.": [
    "Set up the matrix, then network and power. The drawing is above the three operating boards.",
    "Configurez la matrice, puis le réseau et l'alimentation. Le schéma se trouve au-dessus des trois cartes de commande.",
    "Richten Sie zuerst die Matrix ein, dann das Netzwerk und die Stromversorgung. Die Zeichnung befindet sich über den drei Bedienplatinen.",
    "Configure la matriz, luego la red y la alimentación. El diagrama se encuentra encima de las tres placas de control.",
    "Vendosni matricën, pastaj rrjetin dhe energjinë. Vizatimi është sipër tre tabelave të funksionimit."
  ],
  "Salva": [
    "Save",
    "Sauvegarder",
    "Speichern",
    "Ahorrar",
    "Ruaj"
  ],
  "Ambiente: {environment} · Manutenzione: {maintenance}": [
    "Environment: {environment} · Maintenance: {maintenance}",
    "Environnement : {environment} · Maintenance : {maintenance}",
    "Umgebung: {environment} · Wartung: {maintenance}",
    "Medio ambiente: {environment} · Mantenimiento: {maintenance}",
    "Mjedisi: {mjedisi} · Mirëmbajtja: {mirëmbajtje}"
  ],
  "Pixel totali": [
    "Total pixels",
    "Nombre total de pixels",
    "Gesamtpixel",
    "Píxeles totales",
    "Totali i pikselëve"
  ],
  "Pixel pitch": [
    "Pixel pitch",
    "espacement des pixels",
    "Pixelabstand",
    "Paso de píxeles",
    "Pika e pikselit"
  ],
  "Risoluzione pannello": [
    "Panel resolution",
    "Résolution du panneau",
    "Panelauflösung",
    "Resolución del panel",
    "Rezolucioni i panelit"
  ],
  "Pixel per pannello": [
    "Pixels per panel",
    "Pixels par panneau",
    "Pixel pro Panel",
    "Píxeles por panel",
    "Piksel për panel"
  ],
  "Assorbimento elettrico massimo": [
    "Maximum power consumption",
    "Consommation électrique maximale",
    "Maximale Leistungsaufnahme",
    "Consumo máximo de energía",
    "Konsumi maksimal i energjisë"
  ],
  "Per pannello": [
    "For panel",
    "Pour le panneau",
    "Für die Tafel",
    "Para panel",
    "Për panelin"
  ],
  "Numero pannelli": [
    "Number of panels",
    "Nombre de panneaux",
    "Anzahl der Paneele",
    "Número de paneles",
    "Numri i paneleve"
  ],
  "Totale stimato": [
    "Estimated total",
    "Total estimé",
    "Geschätzter Gesamtbetrag",
    "Total estimado",
    "Totali i vlerësuar"
  ],
  "Equivalente a {total_max_absorption_w / 1000:,.2f} kW. ": [
    "Equivalent to {total_max_absorption_w / 1000:,.2f} kW. ",
    "Équivalent à {total_max_absorption_w / 1000:,.2f} kW.",
    "Entspricht {total_max_absorption_w / 1000:,.2f} kW.",
    "Equivalente a {absorción_máx_total_w / 1000:,.2f} kW.",
    "Ekuivalente me {total_max_absorption_w / 1000:, 0.2f} kW."
  ],
  "La stima non include controller, alimentatori o altri apparati.": [
    "The estimate does not include controllers, power supplies or other equipment.",
    "Ce devis ne comprend pas les contrôleurs, les alimentations électriques ni les autres équipements.",
    "Die Kostenschätzung beinhaltet keine Steuerungen, Netzteile oder sonstige Ausrüstung.",
    "El presupuesto no incluye controladores, fuentes de alimentación ni otros equipos.",
    "Vlerësimi nuk përfshin kontrolluesit, furnizimin me energji ose pajisje të tjera."
  ],
  "Inserisci l'assorbimento massimo per pannello nella barra laterale.": [
    "Enter the maximum power draw per panel in the sidebar.",
    "Saisissez la consommation électrique maximale par panneau dans la barre latérale.",
    "Geben Sie in der Seitenleiste die maximale Leistungsaufnahme pro Panel ein.",
    "Introduzca el consumo máximo de energía por panel en la barra lateral.",
    "Futni konsumin maksimal të energjisë për panel në shiritin anësor."
  ],
  "Distanza di visione e geometria": [
    "Viewing distance and geometry",
    "Distance de vision et géométrie",
    "Sichtweite und Geometrie",
    "Distancia de visualización y geometría",
    "Distanca e shikimit dhe gjeometria"
  ],
  "Aspect ratio": [
    "Aspect ratio",
    "Rapport d'aspect",
    "Seitenverhältnis",
    "Relación de aspecto",
    "Raporti i aspektit"
  ],
  "Distanza minima": [
    "Minimum distance",
    "Distance minimale",
    "Mindestabstand",
    "Distancia mínima",
    "Distanca minimale"
  ],
  "Stime indicative, dipendenti da contenuto e osservatore.": [
    "Indicative estimates, dependent on content and observer.",
    "Estimations indicatives, dépendant du contenu et de l'observateur.",
    "Richtwerte, abhängig vom Inhalt und vom Beobachter.",
    "Estimaciones indicativas, que dependen del contenido y del observador.",
    "Vlerësime treguese, në varësi të përmbajtjes dhe vëzhguesit."
  ],
  "Peso per cabinet (kg; 0 = non noto)": [
    "Weight per cabinet (kg; 0 = unknown)",
    "Poids par armoire (kg ; 0 = inconnu)",
    "Gewicht pro Schrank (kg; 0 = unbekannt)",
    "Peso por armario (kg; 0 = desconocido)",
    "Pesha për kabinet (kg; 0 = e panjohur)"
  ],
  "Peso totale cabinet, esclusa struttura": [
    "Total cabinet weight, excluding frame",
    "Poids total du meuble, sans le cadre",
    "Gesamtgewicht des Gehäuses, ohne Rahmen",
    "Peso total del mueble, sin incluir el marco.",
    "Pesha totale e kabinetit, duke përjashtuar kornizën"
  ],
  "Consumi e costi energetici": [
    "Energy consumption and costs",
    "Consommation et coûts énergétiques",
    "Energieverbrauch und Kosten",
    "Consumo y costes de energía",
    "Konsumi dhe kostot e energjisë"
  ],
  "Assorbimento medio stimato (% del massimo)": [
    "Estimated mean absorption (% of maximum)",
    "Absorption moyenne estimée (% du maximum)",
    "Geschätzte mittlere Absorption (% des Maximums)",
    "Absorción media estimada (% del máximo)",
    "Thithja mesatare e vlerësuar (% e maksimumit)"
  ],
  "Ore al giorno": [
    "Hours per day",
    "Heures par jour",
    "Stunden pro Tag",
    "Horas por día",
    "Orë në ditë"
  ],
  "Giorni all'anno": [
    "Days in a year",
    "Jours dans une année",
    "Tage im Jahr",
    "Días en un año",
    "Ditët në një vit"
  ],
  "Tariffa energia (€/kWh)": [
    "Energy tariff (€/kWh)",
    "Tarif énergétique (€/kWh)",
    "Energietarif (€/kWh)",
    "Tarifa energética (€/kWh)",
    "Tarifa e energjisë (€/kWh)"
  ],
  "Consumo annuale stimato": [
    "Estimated annual consumption",
    "Consommation annuelle estimée",
    "Geschätzter jährlicher Verbrauch",
    "Consumo anual estimado",
    "Konsumi vjetor i vlerësuar"
  ],
  "Costo annuale stimato": [
    "Estimated annual cost",
    "Coût annuel estimé",
    "Geschätzte jährliche Kosten",
    "Costo anual estimado",
    "Kostoja vjetore e parashikuar"
  ],
  "€ {cost:,.2f}": [
    "€ {cost:,.2f}",
    "€ {coût:,.2f}",
    "€ {cost:,.2f}",
    "€ {coste:,.2f}",
    "€ {kosto:,.2f}"
  ],
  "Inserisci la potenza massima del cabinet.": [
    "Enter the maximum power of the cabinet.",
    "Saisissez la puissance maximale de l'armoire.",
    "Geben Sie die maximale Leistung des Gehäuses ein.",
    "Introduzca la potencia máxima del gabinete.",
    "Futni fuqinë maksimale të kabinetit."
  ],
  "Stima semplificata; esclusi standby, climatizzazione e apparati ausiliari.": [
    "Simplified estimate; excluding standby, air conditioning, and ancillary equipment.",
    "Estimation simplifiée ; hors équipements de secours, de climatisation et équipements auxiliaires.",
    "Vereinfachte Schätzung; ohne Standby-Betrieb, Klimaanlage und Zusatzausrüstung.",
    "Estimación simplificada; excluyendo equipos de reserva, aire acondicionado y equipos auxiliares.",
    "Vlerësim i thjeshtuar; duke përjashtuar pajisjet rezervë, të ajrit të kondicionuar dhe pajisjet ndihmëse."
  ],
  " IN": [
    "IN",
    "DANS",
    "IN",
    "EN",
    "NË"
  ],
  "Matrice MCTRL e porte Main/Backup": [
    "MCTRL Matrix and Main/Backup Ports",
    "Matrice MCTRL et ports principaux/de secours",
    "MCTRL-Matrix und Haupt-/Backup-Anschlüsse",
    "Matriz MCTRL y puertos principales/de respaldo",
    "Matrica MCTRL dhe Portat Kryesore/Rezervë"
  ],
  "Seleziona prima il modello: puoi assegnare solo le uscite presenti nella ": [
    "Select the template first: you can only assign the outputs present in the",
    "Sélectionnez d'abord le modèle : vous ne pouvez affecter que les sorties présentes dans le",
    "Wählen Sie zuerst die Vorlage aus: Sie können nur die in der Vorlage vorhandenen Ausgänge zuweisen.",
    "Seleccione primero la plantilla: solo puede asignar las salidas presentes en la",
    "Zgjidhni shabllonin së pari: mund të caktoni vetëm rezultatet e pranishme në"
  ],
  "configurazione della matrice come M (Main/primaria) o B (backup).": [
    "matrix configuration as M (Main/primary) or B (backup).",
    "configuration de la matrice en M (principale/primaire) ou B (sauvegarde).",
    "Matrixkonfiguration als M (Haupt-/Primärsystem) oder B (Backup).",
    "Configuración de la matriz como M (Principal/primaria) o B (de respaldo).",
    "konfigurimi i matricës si M (Kryesor/primar) ose B (rezervë)."
  ],
  "Matrice MCTRL": [
    "MCTRL Matrix",
    "Matrice MCTRL",
    "MCTRL-Matrix",
    "Matriz MCTRL",
    "Matrica MCTRL"
  ],
  "Uscite disponibili: {matrix_info['ethernet_ports']} Ethernet, ": [
    "Available outputs: {matrix_info['ethernet_ports']} Ethernet, ",
    "Sorties disponibles : {matrix_info['ethernet_ports']} Ethernet,",
    "Verfügbare Ausgänge: {matrix_info['ethernet_ports']} Ethernet,",
    "Salidas disponibles: {matrix_info['ethernet_ports']} Ethernet,",
    "Daljet e disponueshme: {matrix_info['ethernet_ports']} Ethernet,"
  ],
  "ETH {port}": [
    "ETH {port}",
    "ETH {port}",
    "ETH {Port}",
    "ETH {puerto}",
    "ETH {port}"
  ],
  "OPT {port}": [
    "OPT {port}",
    "OPT {port}",
    "OPT {Port}",
    "OPT {puerto}",
    "OPT {port}"
  ],
  "Collega ogni uscita della matrice a un segmento: scegli prima ": [
    "Connect each matrix output to a segment: choose first",
    "Connectez chaque sortie de la matrice à un segment : choisissez d’abord",
    "Verbinde jeden Matrixausgang mit einem Segment: Wähle zuerst",
    "Conecte cada salida de la matriz a un segmento: elija primero",
    "Lidh çdo dalje të matricës me një segment: zgjidh së pari"
  ],
  "il ruolo M/B e poi il segmento S1, S2, S3…": [
    "the M/B role and then the S1, S2, S3 segment…",
    "le rôle M/B puis le segment S1, S2, S3…",
    "die M/B-Rolle und dann das S1-, S2-, S3-Segment…",
    "el rol M/B y luego el segmento S1, S2, S3…",
    "roli M/B dhe pastaj segmenti S1, S2, S3…"
  ],
  "Porta matrice": [
    "Matrix holder",
    "Porte-matrice",
    "Matrixhalter",
    "Soporte de matriz",
    "Mbajtësja e matricës"
  ],
  "M = Main/primaria; B = backup.": [
    "M = Main/primary; B = backup.",
    "M = Principal ; B = Sauvegarde.",
    "M = Haupt-/Primärsystem; B = Backup-System.",
    "M = Principal; B = de respaldo.",
    "M = Kryesor/primar; B = rezervë."
  ],
  "Seleziona il segmento servito da questa porta.": [
    "Select the segment served by this port.",
    "Sélectionnez le segment desservi par ce port.",
    "Wählen Sie das von diesem Port bediente Segment aus.",
    "Seleccione el segmento al que da servicio este puerto.",
    "Zgjidhni segmentin e shërbyer nga kjo portë."
  ],
  "Applica collegamenti porte": [
    "Apply port links",
    "Appliquer les liens du port",
    "Portverbindungen anwenden",
    "Aplicar enlaces de puerto",
    "Zbato lidhjet e portit"
  ],
  "Seleziona un segmento per le porte: ": [
    "Select a segment for the doors:",
    "Sélectionnez un segment pour les portes :",
    "Wählen Sie ein Segment für die Türen aus:",
    "Seleccione un segmento para las puertas:",
    "Zgjidhni një segment për dyert:"
  ],
  "Collegate {len(port_assignments_for_usage)} porte al controller ": [
    "Connect {len(port_assignments_for_usage)} ports to the controller ",
    "Connectez les ports {len(port_assignments_for_usage)} au contrôleur",
    "Verbinden Sie {len(port_assignments_for_usage)} Ports mit dem Controller",
    "Conecte {len(port_assignments_for_usage)} puertos al controlador",
    "Lidh portat {len(port_assignments_for_usage)} me kontrolluesin"
  ],
  "Crea prima un segmento di rete: potrai poi collegarlo ": [
    "Create a network segment first: you can then connect it",
    "Commencez par créer un segment de réseau : vous pourrez ensuite le connecter.",
    "Erstellen Sie zuerst ein Netzwerksegment; anschließend können Sie es verbinden.",
    "Primero crea un segmento de red: luego podrás conectarlo.",
    "Krijo së pari një segment rrjeti: pastaj mund ta lidhësh atë"
  ],
  "direttamente alle porte Ethernet della matrice.": [
    "directly to the matrix's Ethernet ports.",
    "directement aux ports Ethernet de la matrice.",
    "direkt an die Ethernet-Anschlüsse der Matrix.",
    "directamente a los puertos Ethernet de la matriz.",
    "direkt në portat Ethernet të matricës."
  ],
  "Non ci sono matrici MCTRL consigliate per la risoluzione corrente.": [
    "There are no recommended MCTRL matrices for the current solution.",
    "Il n'existe pas de matrices MCTRL recommandées pour la solution actuelle.",
    "Für die aktuelle Lösung gibt es keine empfohlenen MCTRL-Matrizen.",
    "No existen matrices MCTRL recomendadas para la solución actual.",
    "Nuk ka matrica MCTRL të rekomanduara për zgjidhjen aktuale."
  ],
  "Punto d'ingresso e percorso rete": [
    "Network entry point and path",
    "Point d'entrée et chemin du réseau",
    "Netzwerk-Einstiegspunkt und Pfad",
    "Punto de entrada y ruta de la red",
    "Pika dhe rruga e hyrjes në rrjet"
  ],
  "Ogni segmento raggruppa i pannelli attraversati da una porta. ": [
    "Each segment groups together the panels crossed by a door.",
    "Chaque segment regroupe les panneaux traversés par une porte.",
    "Jedes Segment fasst die Paneele zusammen, die von einer Tür gekreuzt werden.",
    "Cada segmento agrupa los paneles que atraviesa una puerta.",
    "Çdo segment grupon së bashku panelet e kryqëzuara nga një derë."
  ],
  "Le porte M e B dello stesso segmento seguono la stessa sequenza.": [
    "Ports M and B of the same segment follow the same sequence.",
    "Les ports M et B du même segment suivent la même séquence.",
    "Die Ports M und B desselben Segments folgen der gleichen Sequenz.",
    "Los puertos M y B del mismo segmento siguen la misma secuencia.",
    "Portat M dhe B të të njëjtit segment ndjekin të njëjtën sekuencë."
  ],
  "Nuovo segmento": [
    "New segment",
    "Nouveau segment",
    "Neues Segment",
    "Nuevo segmento",
    "Segment i ri"
  ],
  "Segmento da configurare": [
    "Segment to configure",
    "Segment à configurer",
    "Zu konfigurierender Abschnitt",
    "Segmento a configurar",
    "Segmenti për t'u konfiguruar"
  ],
  "ID segmento: {segment_id}": [
    "Segment ID: {segment_id}",
    "ID du segment : {segment_id}",
    "Segment-ID: {segment_id}",
    "ID de segmento: {segment_id}",
    "ID-ja e segmentit: {segment_id}"
  ],
  "Nuovo segmento: {segment_id} (assegnato automaticamente)": [
    "New segment: {segment_id} (automatically assigned)",
    "Nouveau segment : {segment_id} (attribué automatiquement)",
    "Neues Segment: {segment_id} (automatisch zugewiesen)",
    "Nuevo segmento: {segment_id} (asignado automáticamente)",
    "Segment i ri: {segment_id} (i caktuar automatikisht)"
  ],
  "Tutti i pannelli del layout sono già assegnati ad altri segmenti.": [
    "All panels in the layout are already assigned to other segments.",
    "Tous les panneaux de la mise en page sont déjà affectés à d'autres segments.",
    "Alle Panels im Layout sind bereits anderen Segmenten zugeordnet.",
    "Todos los paneles del diseño ya están asignados a otros segmentos.",
    "Të gjitha panelet në paraqitje janë caktuar tashmë në segmente të tjera."
  ],
  "Pannelli e ordine del percorso": [
    "Panels and path order",
    "Ordre des panneaux et des chemins",
    "Reihenfolge der Panels und Pfade",
    "Paneles y orden de la ruta",
    "Panelet dhe rendi i shtegut"
  ],
  "L'ordine di selezione definisce il percorso. Il pannello di ingresso viene portato all'inizio mantenendo la sequenza.": [
    "The selection order defines the path. The entry panel is brought to the beginning, maintaining the sequence.",
    "L'ordre de sélection définit le parcours. Le panneau de saisie est ramené au début, préservant ainsi la séquence.",
    "Die Auswahlreihenfolge bestimmt den Pfad. Das Eingabefeld wird an den Anfang verschoben, wobei die Reihenfolge beibehalten wird.",
    "El orden de selección define la ruta. El panel de entrada se coloca al principio, manteniendo la secuencia.",
    "Rendi i përzgjedhjes përcakton rrugën. Paneli i hyrjes sillet në fillim, duke ruajtur sekuencën."
  ],
  "Utilizzo porte Ethernet": [
    "Using Ethernet ports",
    "Utilisation des ports Ethernet",
    "Verwendung von Ethernet-Anschlüssen",
    "Utilizando puertos Ethernet",
    "Duke përdorur portet Ethernet"
  ],
  "Capacità di riferimento: {ETHERNET_PORT_PIXEL_CAPACITY:,} pixel per porta. ": [
    "Reference capacity: {ETHERNET_PORT_PIXEL_CAPACITY:,} pixels per port.",
    "Capacité de référence : {ETHERNET_PORT_PIXEL_CAPACITY:,} pixels par port.",
    "Referenzkapazität: {ETHERNET_PORT_PIXEL_CAPACITY:,} Pixel pro Port.",
    "Capacidad de referencia: {ETHERNET_PORT_PIXEL_CAPACITY:,} píxeles por puerto.",
    "Kapaciteti referues: {ETHERNET_PORT_PIXEL_CAPACITY:,} piksel për port."
  ],
  "Il carico si aggiorna mentre selezioni i pannelli.": [
    "The load updates as you select panels.",
    "Le chargement se met à jour au fur et à mesure que vous sélectionnez des panneaux.",
    "Die Ladeanzeige aktualisiert sich, sobald Sie Felder auswählen.",
    "La carga se actualiza a medida que seleccionas los paneles.",
    "Ngarkesa përditësohet ndërsa zgjidhni panelet."
  ],
  "ETH {usage['port']}": [
    "ETH {usage['port']}",
    "ETH {usage['port']}",
    "ETH {usage['port']}",
    "ETH {uso['puerto']}",
    "ETH {përdorimi['port']}"
  ],
  "ETH {usage['port']}: {usage['pixel_count']:,} px ": [
    "ETH {usage['port']}: {usage['pixel_count']:,} px ",
    "ETH {usage['port']}: {usage['pixel_count']:,} px",
    "ETH {usage['port']}: {usage['pixel_count']:,} px",
    "ETH {uso['puerto']}: {uso['conteo_de_píxeles']:,} px",
    "ETH {përdorimi['port']}: {përdorimi['numërimi_i_pikselëve']:,} px"
  ],
  "Capacità di 650.000 pixel superata: ": [
    "650,000 pixel capacity exceeded:",
    "Capacité de 650 000 pixels dépassée :",
    "Die Kapazität von 650.000 Pixeln wurde überschritten:",
    "Se ha superado la capacidad de 650.000 píxeles:",
    "Kapaciteti i tejkaluar prej 650,000 pikselësh:"
  ],
  "Template cablaggio rete": [
    "Network wiring template",
    "Modèle de câblage réseau",
    "Netzwerkverkabelungsvorlage",
    "Plantilla de cableado de red",
    "Shablloni i instalimeve elektrike të rrjetit"
  ],
  "Pannello di ingresso": [
    "Entrance panel",
    "Panneau d'entrée",
    "Eingangspanel",
    "Panel de entrada",
    "Paneli i hyrjes"
  ],
  "Selezionalo qui o usa il pulsante per indicarlo direttamente sul layout.": [
    "Select it here or use the button to indicate it directly on the layout.",
    "Sélectionnez-le ici ou utilisez le bouton pour l'indiquer directement sur la mise en page.",
    "Wählen Sie es hier aus oder verwenden Sie die Schaltfläche, um es direkt im Layout zu kennzeichnen.",
    "Selecciónelo aquí o utilice el botón para indicarlo directamente en el diseño.",
    "Zgjidhe këtu ose përdor butonin për ta treguar direkt në paraqitje."
  ],
  "Scegli ingresso cliccando sul layout": [
    "Choose input by clicking on the layout",
    "Choisissez l'entrée en cliquant sur la mise en page",
    "Wählen Sie die Eingabe durch Klicken auf das Layout aus.",
    "Seleccione la entrada haciendo clic en el diseño.",
    "Zgjidhni të dhënat hyrëse duke klikuar mbi paraqitjen"
  ],
  "Clicca un pannello appartenente a questo segmento nel layout a sinistra.": [
    "Click a panel belonging to this segment in the left layout.",
    "Cliquez sur un panneau appartenant à ce segment dans la disposition de gauche.",
    "Klicken Sie im linken Layout auf ein Feld, das zu diesem Segment gehört.",
    "Haga clic en un panel perteneciente a este segmento en el diseño de la izquierda.",
    "Klikoni një panel që i përket këtij segmenti në paraqitjen e majtë."
  ],
  "Seleziona prima i pannelli del segmento.": [
    "Select the segment panels first.",
    "Sélectionnez d'abord les panneaux de segment.",
    "Wählen Sie zuerst die Segmentfelder aus.",
    "Seleccione primero los paneles de segmentos.",
    "Zgjidhni së pari panelet e segmenteve."
  ],
  "Salva percorso rete": [
    "Save network path",
    "Enregistrer le chemin réseau",
    "Netzwerkpfad speichern",
    "Guardar ruta de red",
    "Ruaj rrugën e rrjetit"
  ],
  "Il segmento '{segment_id}' esiste già.": [
    "The segment '{segment_id}' already exists.",
    "Le segment '{segment_id}' existe déjà.",
    "Das Segment '{segment_id}' existiert bereits.",
    "El segmento '{segment_id}' ya existe.",
    "Segmenti '{segment_id}' ekziston tashmë."
  ],
  "Ordine pannelli": [
    "Order panels",
    "Panneaux de commande",
    "Bestellpaneele",
    "Paneles de pedidos",
    "Panelet e porosisë"
  ],
  "Da configurare": [
    "To configure",
    "Pour configurer",
    "Zum Konfigurieren",
    "Para configurar",
    "Për të konfiguruar"
  ],
  "Segmento da eliminare": [
    "Segment to delete",
    "Segment à supprimer",
    "Zu löschendes Segment",
    "Segmento a eliminar",
    "Segmenti për t'u fshirë"
  ],
  "Elimina segmento": [
    "Delete segment",
    "Supprimer le segment",
    "Segment löschen",
    "Eliminar segmento",
    "Fshi segmentin"
  ],
  "Nessun segmento di rete configurato.": [
    "No network segments configured.",
    "Aucun segment de réseau configuré.",
    "Es sind keine Netzwerksegmente konfiguriert.",
    "No hay segmentos de red configurados.",
    "Nuk janë konfiguruar segmente rrjeti."
  ],
  "Punti di rete": [
    "Network points",
    "Points de réseau",
    "Netzwerkpunkte",
    "Puntos de red",
    "Pikat e rrjetit"
  ],
  "Esplora rete": [
    "Explore network",
    "Explorer le réseau",
    "Netzwerk erkunden",
    "Explorar la red",
    "Eksploro rrjetin"
  ],
  "Aggiungi punto rete sul layout": [
    "Add network point to layout",
    "Ajouter un point de réseau à la mise en page",
    "Netzwerkpunkt zum Layout hinzufügen",
    "Agregar punto de red al diseño",
    "Shto pikë rrjeti në paraqitje"
  ],
  "Clicca sul layout a sinistra per posizionare un punto rete.": [
    "Click on the layout on the left to place a network point.",
    "Cliquez sur le schéma de gauche pour placer un point de réseau.",
    "Klicken Sie auf das Layout auf der linken Seite, um einen Netzwerkpunkt zu platzieren.",
    "Haz clic en el diseño de la izquierda para colocar un punto de red.",
    "Klikoni në paraqitjen në të majtë për të vendosur një pikë rrjeti."
  ],
  "**1. Selezione ingresso**": [
    "**1. Input Selection**",
    "**1. Sélection de l'entrée**",
    "**1. Eingabeauswahl**",
    "**1. Selección de entrada**",
    "**1. Përzgjedhja e të Dhënave**"
  ],
  "Scegli il cabinet su cui arriva l’alimentazione e crea il punto di ingresso, oppure usa un ingresso già presente.": [
    "Choose the cabinet where the power arrives and create the entry point, or use an existing input.",
    "Choisissez l'armoire où arrive l'alimentation et créez le point d'entrée, ou utilisez une entrée existante.",
    "Wählen Sie den Verteilerkasten, in dem die Stromversorgung ankommt, und erstellen Sie dort den Eingangspunkt, oder nutzen Sie einen vorhandenen Eingang.",
    "Seleccione el armario donde llega la alimentación eléctrica y cree el punto de entrada, o utilice una entrada existente.",
    "Zgjidhni kabinetin ku mbërrin energjia dhe krijoni pikën e hyrjes, ose përdorni një hyrje ekzistuese."
  ],
  "Cabinet di ingresso": [
    "Input cabinet",
    "Armoire d'entrée",
    "Eingangsschrank",
    "Armario de entrada",
    "Kabineti i hyrjes"
  ],
  "Crea ingresso di alimentazione": [
    "Create power input",
    "Créer une entrée de puissance",
    "Stromzufuhr erzeugen",
    "Generar entrada de energía",
    "Krijo hyrje energjie"
  ],
  "Tutti i pannelli hanno già un punto sorgente di corrente.": [
    "All panels already have a current source point.",
    "Tous les panneaux possèdent déjà un point de source de courant.",
    "Alle Panels verfügen bereits über einen Stromanschluss.",
    "Todos los paneles ya tienen un punto de origen de corriente.",
    "Të gjitha panelet tashmë kanë një pikë burimi aktual."
  ],
  "Configurazione circuito": [
    "Circuit configuration",
    "Configuration du circuit",
    "Schaltungskonfiguration",
    "Configuración del circuito",
    "Konfigurimi i qarkut"
  ],
  "Segmento elettrico da configurare": [
    "Electrical segment to configure",
    "Segment électrique à configurer",
    "Elektrisches Segment zu konfigurieren",
    "Segmento eléctrico para configurar",
    "Segmenti elektrik për t'u konfiguruar"
  ],
  "ID segmento: {power_segment_id}": [
    "Segment ID: {power_segment_id}",
    "ID du segment : {power_segment_id}",
    "Segment-ID: {power_segment_id}",
    "ID de segmento: {power_segment_id}",
    "ID e segmentit: {power_segment_id}"
  ],
  "Nuovo segmento: {power_segment_id} (assegnato automaticamente)": [
    "New segment: {power_segment_id} (automatically assigned)",
    "Nouveau segment : {power_segment_id} (attribué automatiquement)",
    "Neues Segment: {power_segment_id} (automatisch zugewiesen)",
    "Nuevo segmento: {power_segment_id} (asignado automáticamente)",
    "Segment i ri: {power_segment_id} (i caktuar automatikisht)"
  ],
  "Ingresso di alimentazione": [
    "Power input",
    "Alimentation électrique",
    "Leistungsaufnahme",
    "Entrada de potencia",
    "Hyrja e energjisë"
  ],
  "Aggiungi un punto di corrente sul layout da usare come sorgente.": [
    "Add a current point on the layout to use as a source.",
    "Ajoutez un point actuel sur la mise en page à utiliser comme source.",
    "Fügen Sie einen aktuellen Punkt im Layout hinzu, der als Quelle verwendet werden soll.",
    "Agregue un punto actual en el diseño para usarlo como origen.",
    "Shtoni një pikë aktuale në paraqitje për ta përdorur si burim."
  ],
  "Tutti i pannelli del layout sono già assegnati ad altri segmenti elettrici.": [
    "All panels in the layout are already assigned to other electrical segments.",
    "Tous les panneaux du schéma sont déjà affectés à d'autres segments électriques.",
    "Alle Schalttafeln im Layout sind bereits anderen elektrischen Segmenten zugeordnet.",
    "Todos los paneles del plano ya están asignados a otros segmentos eléctricos.",
    "Të gjitha panelet në paraqitje janë caktuar tashmë në segmente të tjera elektrike."
  ],
  "Primo cabinet del circuito": [
    "First cabinet of the circuit",
    "Premier coffret du circuit",
    "Erster Schaltschrank der Schaltung",
    "Primer gabinete del circuito",
    "Kabineti i parë i qarkut"
  ],
  "**2. Selezione cabinet**": [
    "**2. Cabinet selection**",
    "**2. Choix des armoires**",
    "**2. Auswahl der Schränke**",
    "**2. Selección de gabinetes**",
    "**2. Përzgjedhja e kabinetit**"
  ],
  "Seleziona gli altri cabinet nell’ordine in cui devono essere alimentati. Il primo cabinet viene incluso automaticamente.": [
    "Select the other cabinets in the order in which they should be powered. The first cabinet is automatically included.",
    "Sélectionnez les autres armoires dans l'ordre où elles doivent être alimentées. La première armoire est automatiquement incluse.",
    "Wählen Sie die übrigen Schränke in der Reihenfolge aus, in der sie mit Strom versorgt werden sollen. Der erste Schrank ist automatisch ausgewählt.",
    "Seleccione los demás gabinetes en el orden en que deben recibir energía. El primer gabinete se incluye automáticamente.",
    "Zgjidh kabinetet e tjera sipas renditjes në të cilën duhet të ndizen me energji. Kabineti i parë përfshihet automatikisht."
  ],
  "Cabinet successivi": [
    "Subsequent Cabinets",
    "Cabinets suivants",
    "nachfolgende Kabinette",
    "Gabinetes posteriores",
    "Kabinetet pasuese"
  ],
  "Template cablaggio potenza": [
    "Power wiring template",
    "Modèle de câblage électrique",
    "Vorlage für die Stromverdrahtung",
    "Plantilla de cableado eléctrico",
    "Shablloni i instalimeve elektrike"
  ],
  "**3. Verifica e salva**": [
    "**3. Verify and save**",
    "**3. Vérifier et enregistrer**",
    "**3. Überprüfen und speichern**",
    "**3. Verificar y guardar**",
    "**3. Verifiko dhe ruaj**"
  ],
  "Cabinet nel circuito": [
    "Cabinet in the circuit",
    "Armoire dans le circuit",
    "Schaltschrank im Stromkreis",
    "Gabinete en el circuito",
    "Kabineti në qark"
  ],
  "Potenza massima circuito": [
    "Maximum circuit power",
    "Puissance maximale du circuit",
    "Maximale Schaltungsleistung",
    "Potencia máxima del circuito",
    "Fuqia maksimale e qarkut"
  ],
  "Salva segmento di alimentazione": [
    "Save power segment",
    "segment de puissance de sauvegarde",
    "Energiesparsegment",
    "segmento de ahorro de energía",
    "Segmenti i kursimit të energjisë"
  ],
  "Il segmento elettrico '{power_segment_id}' esiste già.": [
    "The power segment '{power_segment_id}' already exists.",
    "Le segment d'alimentation '{power_segment_id}' existe déjà.",
    "Das Leistungssegment '{power_segment_id}' existiert bereits.",
    "El segmento de potencia '{power_segment_id}' ya existe.",
    "Segmenti i fuqisë '{power_segment_id}' ekziston tashmë."
  ],
  "Segmento elettrico da eliminare": [
    "Electrical segment to be deleted",
    "Section électrique à supprimer",
    "Elektrischer Bereich zu löschen",
    "Se eliminará el segmento eléctrico.",
    "Segmenti elektrik që do të fshihet"
  ],
  "Elimina segmento elettrico": [
    "Delete electrical segment",
    "Supprimer le segment électrique",
    "Elektrisches Segment löschen",
    "Eliminar segmento eléctrico",
    "Fshi segmentin elektrik"
  ],
  "Nessun segmento di alimentazione configurato.": [
    "No power segments configured.",
    "Aucun segment d'alimentation configuré.",
    "Es sind keine Leistungssegmente konfiguriert.",
    "No hay segmentos de energía configurados.",
    "Nuk janë konfiguruar segmente energjie."
  ],
  "Gestisci punti e percorsi {label}": [
    "Manage points and routes {label}",
    "Gérer les points et les itinéraires {label}",
    "Punkte und Routen verwalten {label}",
    "Gestionar puntos y rutas {etiqueta}",
    "Menaxho pikat dhe rrugët {label}"
  ],
  "Punto da rimuovere": [
    "Point to remove",
    "Point à supprimer",
    "Punkt zum Entfernen",
    "Punto a eliminar",
    "Pika për t'u hequr"
  ],
  "Rimuovi punto": [
    "Remove point",
    "Supprimer le point",
    "Punkt entfernen",
    "Quitar punto",
    "Hiq pikën"
  ],
  "Rimuovi prima i collegamenti che usano il punto: ": [
    "Remove links that use the dot first:",
    "Supprimez les liens qui commencent par un point :",
    "Entfernen Sie Links, die mit einem Punkt beginnen:",
    "Eliminar los enlaces que comienzan con un punto:",
    "Hiqni lidhjet që përdorin pikën të parat:"
  ],
  "Nessun punto di {label} inserito.": [
    "No {label} period entered.",
    "Aucune période {label} saisie.",
    "Kein {label}-Punkt eingegeben.",
    "No se ha introducido ningún período de {etiqueta}.",
    "Nuk është futur asnjë pikë {label}."
  ],
  "Percorso da rimuovere": [
    "Path to remove",
    "Chemin à supprimer",
    "Pfad zum Entfernen",
    "Ruta para eliminar",
    "Rruga për të hequr"
  ],
  "Rimuovi percorso": [
    "Remove path",
    "Supprimer le chemin",
    "Pfad entfernen",
    "Eliminar ruta",
    "Hiq shtegun"
  ],
  "Nessun percorso cavo inserito.": [
    "No cable path entered.",
    "Aucun chemin de câble n'a été indiqué.",
    "Kein Kabelpfad eingegeben.",
    "No se ha introducido ningún cable.",
    "Nuk u hy në shteg kabllor."
  ],
  "Schema LED wall di {panels_base} colonne e {panels_height} righe": [
    "LED wall layout of {panels_base} columns and {panels_height} rows",
    "Disposition d'un mur LED composé de {panels_base} colonnes et de {panels_height} lignes",
    "LED-Wandlayout mit {panels_base} Spalten und {panels_height} Zeilen",
    "Diseño de pared LED con {panels_base} columnas y {panels_height} filas",
    "Paraqitja e murit LED të kolonave {panels_base} dhe rreshtave {panels_height}"
  ],
  "Pannelli: {panels_base} x {panels_height}": [
    "Panels: {panels_base} x {panels_height}",
    "Panneaux : {panels_base} x {panels_height}",
    "Panels: {panels_base} x {panels_height}",
    "Paneles: {panels_base} x {panels_height}",
    "Panelet: {baza_e_paneleve} x {lartësia_e_paneleve}"
  ],
  "Dimensioni wall: {wall_width_mm} x {wall_height_mm} mm": [
    "Wall dimensions: {wall_width_mm} x {wall_height_mm} mm",
    "Dimensions du mur : {largeur_mur_mm} x {hauteur_mur_mm} mm",
    "Wandabmessungen: {wall_width_mm} x {wall_height_mm} mm",
    "Dimensiones de la pared: {wall_width_mm} x {wall_height_mm} mm",
    "Dimensionet e murit: {gjerësia_e_murit_mm} x {lartësia_e_murit_mm} mm"
  ],
  "Dimensioni wall: {wall_width_m:.2f} x {wall_height_m:.2f} m": [
    "Wall dimensions: {wall_width_m:.2f} x {wall_height_m:.2f} m",
    "Dimensions du mur : {wall_width_m:.2f} x {wall_height_m:.2f} m",
    "Wandabmessungen: {wall_width_m:.2f} x {wall_height_m:.2f} m",
    "Dimensiones de la pared: {wall_width_m:.2f} x {wall_height_m:.2f} m",
    "Dimensionet e murit: {gjerësia_e_murit_m: 0.2f} x {lartësia_e_murit_m: 0.2f} m"
  ],
  "Risoluzione totale: {total_width_px} x {total_height_px} px": [
    "Total resolution: {total_width_px} x {total_height_px} px",
    "Résolution totale : {total_width_px} x {total_height_px} px",
    "Gesamtauflösung: {total_width_px} x {total_height_px} px",
    "Resolución total: {total_width_px} x {total_height_px} px",
    "Rezolucioni total: {total_width_px} x {total_height_px} px"
  ],
  "Pixel totali: {total_pixels:,}": [
    "Total pixels: {total_pixels:,}",
    "Nombre total de pixels : {total_pixels:,}",
    "Gesamtpixel: {total_pixels:,}",
    "Píxeles totales: {total_pixels:,}",
    "Pikselë totalë: {total_pixels:,}"
  ],
  "Dimensioni: {panel_width_mm} x {panel_height_mm} mm": [
    "Dimensions: {panel_width_mm} x {panel_height_mm} mm",
    "Dimensions : {largeur_panneau_mm} x {hauteur_panneau_mm} mm",
    "Abmessungen: {panel_width_mm} x {panel_height_mm} mm",
    "Dimensiones: {panel_ancho_mm} x {panel_alto_mm} mm",
    "Përmasat: {gjerësia_e_panelit_mm} x {lartësia_e_panelit_mm} mm"
  ],
  "Pixel pitch: {pixel_pitch:g} mm": [
    "Pixel pitch: {pixel_pitch:g} mm",
    "Pas de pixel : {pixel_pitch:g} mm",
    "Pixelabstand: {pixel_pitch:g} mm",
    "Paso de píxeles: {pixel_pitch:g} mm",
    "Hapësira e pikselit: {pixel_pitch:g} mm"
  ],
  "Risoluzione: {w_px} x {h_px} px": [
    "Resolution: {w_px} x {h_px} px",
    "Résolution : {w_px} x {h_px} px",
    "Auflösung: {w_px} x {h_px} px",
    "Resolución: {w_px} x {h_px} px",
    "Rezolucioni: {w_px} x {h_px} px"
  ],
  "Pixel per pannello: {panel_pixels_total:,}": [
    "Pixels per panel: {panel_pixels_total:,}",
    "Pixels par panneau : {panel_pixels_total:,}",
    "Pixel pro Panel: {panel_pixels_total:,}",
    "Píxeles por panel: {panel_pixels_total:,}",
    "Piksel për panel: {panel_pixels_total:,}"
  ],
  "Assorbimento massimo": [
    "Maximum absorption",
    "Absorption maximale",
    "Maximale Absorption",
    "Máxima absorción",
    "Thithja maksimale"
  ],
  "Per pannello: {max_absorption_per_panel_w:,.0f} W": [
    "Per panel: {max_absorption_per_panel_w:,.0f} W",
    "Par panneau : {max_absorption_per_panel_w:,.0f} W",
    "Pro Paneel: {max_absorption_per_panel_w:,.0f} W",
    "Por panel: {max_absorption_per_panel_w:,.0f} W",
    "Për panel: {max_absorption_per_panel_w:,.0f} W"
  ],
  "Per pannello: n.d.": [
    "Per panel: n.a.",
    "Par panneau : n.d.",
    "Pro Panel: n.a.",
    "Por panel: n.d.",
    "Për panel: nuk ka të dhëna."
  ],
  "Numero pannelli: {panel_count}": [
    "Number of panels: {panel_count}",
    "Nombre de panneaux : {panel_count}",
    "Anzahl der Panels: {panel_count}",
    "Número de paneles: {panel_count}",
    "Numri i paneleve: {panel_count}"
  ],
  "Totale stimato: {total_max_absorption_w:,.0f} W": [
    "Estimated total: {total_max_absorption_w:,.0f} W",
    "Total estimé : {total_max_absorption_w:,.0f} W",
    "Geschätzte Gesamtmenge: {total_max_absorption_w:,.0f} W",
    "Total estimado: {total_max_absorption_w:,.0f} W",
    "Totali i vlerësuar: {total_max_absorption_w:,.0f} W"
  ],
  "Totale stimato: n.d.": [
    "Estimated total: n.a.",
    "Total estimé : n.d.",
    "Geschätzter Gesamtbetrag: k. A.",
    "Total estimado: n.d.",
    "Totali i vlerësuar: n.a."
  ],
  "Potenza: {total_max_absorption_w / 1000:,.2f} kW": [
    "Power: {total_max_absorption_w / 1000:,.2f} kW",
    "Puissance : {total_max_absorption_w / 1000:,.2f} kW",
    "Leistung: {total_max_absorption_w / 1000:,.2f} kW",
    "Potencia: {absorción máxima total w / 1000:,.2f} kW",
    "Fuqia: {total_max_absorption_w / 1000:,.2f} kW"
  ],
  "Potenza: n.d.": [
    "Power: n.a.",
    "Puissance : n.d.",
    "Leistung: k. A.",
    "Potencia: n.d.",
    "Fuqia: e padisponueshme"
  ],
  "Il punto selezionato non corrisponde a un pannello. Riprova.": [
    "The selected point does not correspond to a panel. Try again.",
    "Le point sélectionné ne correspond à aucun panneau. Veuillez réessayer.",
    "Der ausgewählte Punkt entspricht keinem Feld. Bitte versuchen Sie es erneut.",
    "El punto seleccionado no corresponde a ningún panel. Inténtalo de nuevo.",
    "Pika e zgjedhur nuk korrespondon me një panel. Provo përsëri."
  ],
  "Il pannello {panel_id} non appartiene al segmento selezionato.": [
    "The panel {panel_id} does not belong to the selected segment.",
    "Le panneau {panel_id} n'appartient pas au segment sélectionné.",
    "Das Panel {panel_id} gehört nicht zum ausgewählten Segment.",
    "El panel {panel_id} no pertenece al segmento seleccionado.",
    "Paneli {panel_id} nuk i përket segmentit të zgjedhur."
  ],
  "Pannello d'ingresso selezionato: {panel_id}.": [
    "Selected input panel: {panel_id}.",
    "Panneau de saisie sélectionné : {panel_id}.",
    "Ausgewähltes Eingabefeld: {panel_id}.",
    "Panel de entrada seleccionado: {panel_id}.",
    "Paneli i zgjedhur i hyrjes: {panel_id}."
  ],
  "Corrente: rosso · Rete: azzurro (Main continua, Backup tratteggiata). ": [
    "Current: red · Network: light blue (Main solid, Backup dashed).",
    "Courant : rouge · Réseau : bleu clair (Principal en trait plein, Sauvegarde en pointillés).",
    "Aktuell: rot · Netzwerk: hellblau (Hauptlinie durchgezogen, Backup gestrichelt).",
    "Corriente: rojo · Red: azul claro (Principal continua, de respaldo discontinua).",
    "Rryma: e kuqe · Rrjeti: blu e çelët (Kryesor i pandryshuar, Rezervë me pika)."
  ],
  "IN indica il pannello d'ingresso del segmento.": [
    "IN indicates the segment input panel.",
    "IN indique le panneau d'entrée du segment.",
    "IN kennzeichnet das Segment-Eingabefeld.",
    "IN indica el panel de entrada de segmentos.",
    "IN tregon panelin e hyrjes së segmentit."
  ],
  "Schema LED wall - {selected_profile['name']}": [
    "LED wall scheme - {selected_profile['name']}",
    "Schéma de mur LED - {selected_profile['name']}",
    "LED-Wandschema - {selected_profile['name']}",
    "Esquema de pared LED - {selected_profile['name']}",
    "Skema e murit LED - {selected_profile['name']}"
  ],
  "Schema LED wall": [
    "LED wall diagram",
    "Schéma mural LED",
    "LED-Wanddiagramm",
    "Diagrama de pared LED",
    "Diagrami i murit LED"
  ],
  "Salva progetto anonimo": [
    "Save anonymous project",
    "Sauver le projet anonyme",
    "Anonymes Projekt speichern",
    "Proyecto de rescate anónimo",
    "Ruaj projektin anonim"
  ],
  "Scarica PDF (layout e schemi)": [
    "Download PDF (layout and diagrams)",
    "Télécharger le PDF (mise en page et schémas)",
    "PDF herunterladen (Layout und Diagramme)",
    "Descargar PDF (diseño y diagramas)",
    "Shkarko PDF-në (paraqitja dhe diagramet)"
  ],
  "Schema LED wall - {environment} - {maintenance}": [
    "LED wall diagram - {environment} - {maintenance}",
    "Schéma d'un mur LED - {environnement} - {maintenance}",
    "LED-Wanddiagramm - {Umgebung} - {Wartung}",
    "Diagrama de pared LED - {entorno} - {mantenimiento}",
    "Diagrami i murit LED - {mjedisi} - {mirëmbajtja}"
  ],
  "pdf download user=%s": [
    "pdf download user=%s",
    "utilisateur de téléchargement PDF = %s",
    "PDF-Download Benutzer=%s",
    "Descarga de PDF usuario=%s",
    "shkarkim pdf përdoruesi=%s"
  ],
  "Download PDF riservato agli utenti con permesso di esportazione.": [
    "PDF download reserved for users with export permission.",
    "Le téléchargement du fichier PDF est réservé aux utilisateurs disposant des droits d'exportation.",
    "Der PDF-Download ist Benutzern mit Exportberechtigung vorbehalten.",
    "La descarga del PDF está reservada para usuarios con permiso de exportación.",
    "Shkarkimi i PDF-së është i rezervuar për përdoruesit me leje eksportimi."
  ],
  "Salva preventivo": [
    "Save quote",
    "Enregistrer le devis",
    "Zitat speichern",
    "Guardar cotización",
    "Ruaj kuotën"
  ],
  "Ragione sociale": [
    "Company name",
    "Nom de l'entreprise",
    "Name der Firma",
    "Nombre de empresa",
    "Emri i kompanisë"
  ],
  "Installazione - descrizione": [
    "Installation - description",
    "Installation - description",
    "Installation - Beschreibung",
    "Instalación - descripción",
    "Instalimi - përshkrimi"
  ],
  "Prezzo vendita installazione (€)": [
    "Installation sales price (€)",
    "Prix ​​de vente de l'installation (€)",
    "Verkaufspreis für die Installation (€)",
    "Precio de venta de la instalación (€)",
    "Çmimi i shitjes së instalimit (€)"
  ],
  "Spare part (%)": [
    "Spare part (%)",
    "Pièce de rechange (%)",
    "Ersatzteil (%)",
    "Pieza de repuesto (%)",
    "Pjesë këmbimi (%)"
  ],
  "Spare part - importo vendita (€)": [
    "Spare part - sales amount (€)",
    "Pièce détachée - montant de la vente (€)",
    "Ersatzteil - Umsatz (€)",
    "Pieza de repuesto - importe de venta (€)",
    "Pjesë këmbimi - shuma e shitjes (€)"
  ],
  "Note": [
    "Notes",
    "Notes",
    "Anmerkungen",
    "Notas",
    "Shënime"
  ],
  "Costo matrice (riservato admin)": [
    "Matrix cost (admin reserved)",
    "Coût de la matrice (réservé à l'administration)",
    "Matrixkosten (administrativ reserviert)",
    "Coste de la matriz (reservado para administración)",
    "Kostoja e matricës (e rezervuar nga administratori)"
  ],
  "Costo acquisto {model} (€)": [
    "Purchase cost {model} (€)",
    "Prix ​​d'achat {modèle} (€)",
    "Anschaffungskosten {Modell} (€)",
    "Coste de compra {modelo} (€)",
    "Kostoja e blerjes {model} (€)"
  ],
  "Totale preventivo (IVA esclusa)": [
    "Total estimate (VAT excluded)",
    "Estimation totale (TVA exclue)",
    "Gesamtschätzung (ohne MwSt.)",
    "Presupuesto total (IVA excluido)",
    "Vlerësimi total (pa TVSH)"
  ],
  "€ {total_sale:,.2f}": [
    "€ {total_sale:,.2f}",
    "€ {total_vente:,.2f}",
    "€ {total_sale:,.2f}",
    "€ {venta_total:,.2f}",
    "€ {total_shitje:,.2f}"
  ],
  "Scarica preventivo PDF": [
    "Download PDF quote",
    "Télécharger le devis au format PDF",
    "PDF-Angebot herunterladen",
    "Descargar cotización en PDF",
    "Shkarkoni kuotën në PDF"
  ],
  "Compila ragione sociale e prezzi dei componenti per esportare il preventivo.": [
    "Fill in your company name and component prices to export the quote.",
    "Renseignez le nom de votre entreprise et les prix des composants pour exporter le devis.",
    "Geben Sie Ihren Firmennamen und die Preise der Komponenten ein, um das Angebot zu exportieren.",
    "Introduzca el nombre de su empresa y los precios de los componentes para exportar el presupuesto.",
    "Plotësoni emrin e kompanisë suaj dhe çmimet e komponentëve për të eksportuar ofertën."
  ],
  "Salvataggio schema": [
    "Saving scheme",
    "régime d'épargne",
    "Sparprogramm",
    "plan de ahorro",
    "Skema e kursimit"
  ],
  "Progetto in cui salvare lo schema": [
    "Project to save the scheme in",
    "Projet visant à sauver le programme dans",
    "Projekt zur Rettung des Programms",
    "Proyecto para salvar el plan en",
    "Projekti për të ruajtur skemën në"
  ],
  "Salva schema di cablaggio nel progetto": [
    "Save wiring diagram to project",
    "Enregistrer le schéma de câblage dans le projet",
    "Schaltplan im Projekt speichern",
    "Guardar el diagrama de cableado en el proyecto",
    "Ruaj diagramin e instalimeve elektrike në projekt"
  ],
  "Schema di cablaggio e layout salvati nel progetto.": [
    "Wiring diagram and layout saved in the project.",
    "Le schéma de câblage et le plan d'implantation ont été enregistrés dans le projet.",
    "Schaltplan und Layout sind im Projekt gespeichert.",
    "El diagrama de cableado y la disposición se guardaron en el proyecto.",
    "Diagrami i instalimeve elektrike dhe paraqitja e ruajtur në projekt."
  ],
  "Per conservare lo schema di cablaggio, salva un profilo progetto ": [
    "To preserve the wiring diagram, save a project profile",
    "Pour conserver le schéma de câblage, enregistrez un profil de projet.",
    "Um den Schaltplan zu erhalten, speichern Sie ein Projektprofil.",
    "Para conservar el diagrama de cableado, guarde un perfil de proyecto.",
    "Për të ruajtur diagramin e instalimeve elektrike, ruani një profil projekti"
  ],
  "dalla barra laterale.": [
    "from the sidebar.",
    "depuis la barre latérale.",
    "aus der Seitenleiste.",
    "de la barra lateral.",
    "nga shiriti anësor."
  ],
  "Configurazione matrice": [
    "Matrix configuration",
    "Configuration de la matrice",
    "Matrixkonfiguration",
    "Configuración de la matriz",
    "Konfigurimi i matricës"
  ],
  "Riepilogo tecnico": [
    "Technical summary",
    "Résumé technique",
    "Technische Zusammenfassung",
    "Resumen técnico",
    "Përmbledhje teknike"
  ],
  "Matrici NovaStar MCTRL consigliate": [
    "Recommended NovaStar MCTRL Matrices",
    "Matrices MCTRL NovaStar recommandées",
    "Empfohlene NovaStar MCTRL-Matrizen",
    "Matrices NovaStar MCTRL recomendadas",
    "Matricat e rekomanduara NovaStar MCTRL"
  ],
  "NovaStar MCTRL": [
    "NovaStar MCTRL",
    "NovaStar MCTRL",
    "NovaStar MCTRL",
    "NovaStar MCTRL",
    "NovaStar MCTRL"
  ],
  "Risoluzione massima": [
    "Maximum resolution",
    "Résolution maximale",
    "Maximale Auflösung",
    "Resolución máxima",
    "Rezolucioni maksimal"
  ],
  "Capacità massima": [
    "Maximum capacity",
    "Capacité maximale",
    "Maximale Kapazität",
    "Capacidad máxima",
    "Kapaciteti maksimal"
  ],
  "Apri scheda ufficiale": [
    "Open official page",
    "Ouvrir la page officielle",
    "Offizielle Seite öffnen",
    "Abrir página oficial",
    "Hap faqen zyrtare"
  ],
  "La risoluzione {total_width_px} × {total_height_px} px supera la capacità ": [
    "The resolution {total_width_px} × {total_height_px} px exceeds the capacity",
    "La résolution {total_width_px} × {total_height_px} px dépasse la capacité",
    "Die Auflösung {total_width_px} × {total_height_px} px überschreitet die Kapazität",
    "La resolución {total_width_px} × {total_height_px} px excede la capacidad",
    "Rezolucioni {total_width_px} × {total_height_px} px tejkalon kapacitetin"
  ],
  "dei controller MCTRL presenti nel catalogo.": [
    "of the MCTRL controllers present in the catalog.",
    "des contrôleurs MCTRL présents dans le catalogue.",
    "der im Katalog vorhandenen MCTRL-Controller.",
    "de los controladores MCTRL presentes en el catálogo.",
    "të kontrolluesve MCTRL të pranishëm në katalog."
  ],
  "Dati hardware indicativi: verificare sempre le specifiche nel ": [
    "Indicative hardware data: always check the specifications in the",
    "Données matérielles indicatives : vérifiez toujours les spécifications dans le",
    "Richtwerte für die Hardware: Überprüfen Sie immer die Spezifikationen in der",
    "Datos indicativos del hardware: compruebe siempre las especificaciones en el",
    "Të dhëna treguese të harduerit: kontrolloni gjithmonë specifikimet në"
  ],
  "Dettaglio pannelli": [
    "Panel detail",
    "Détail du panneau",
    "Paneeldetails",
    "Detalle del panel",
    "Detajet e panelit"
  ],
  "Shared UI strings; Italian default, English foundation for future localization.": [
    "Shared UI strings; Italian default, English foundation for future localization.",
    "Chaînes d'interface utilisateur partagées ; version italienne par défaut, base anglaise pour les localisations futures.",
    "Gemeinsame UI-Zeichenketten; italienischer Standard, englische Grundlage für zukünftige Lokalisierung.",
    "Cadenas de interfaz de usuario compartidas; italiano por defecto, base en inglés para futura localización.",
    "Vargjet e ndërfaqes së përdoruesit të përbashkëta; italishtja parazgjedhur, anglishtja bazë për lokalizim në të ardhmen."
  ],
  "Lunghezza desiderata (m)": [
    "Desired length (m)",
    "Longueur souhaitée (m)",
    "Gewünschte Länge (m)",
    "Longitud deseada (m)",
    "Gjatësia e dëshiruar (m)"
  ],
  "Lunghezza cabinet (mm)": [
    "Cabinet length (mm)",
    "Longueur du boîtier (mm)",
    "Gehäuselänge (mm)",
    "Longitud del gabinete (mm)",
    "Gjatësia e kabinetit (mm)"
  ],
  "Lunghezza (m)": [
    "Length (m)",
    "Longueur (m)",
    "Länge (m)",
    "Longitud (m)",
    "Gjatësia (m)"
  ],
  "Versione": [
    "Version",
    "Version",
    "Version",
    "Versión",
    "Versioni"
  ],
  "Criterio di dimensionamento": [
    "Sizing criterion",
    "Critère de dimensionnement",
    "Größenkriterium",
    "Criterio de dimensionamiento",
    "Kriteri i madhësisë"
  ],
  "Dimensioni più vicine": [
    "Closest dimensions",
    "Dimensions les plus proches",
    "Nächste Abmessungen",
    "Dimensiones más cercanas",
    "Dimensionet më të afërta"
  ],
  "Entro le misure richieste": [
    "Within the required measures",
    "Dans les mesures requises",
    "Im Rahmen der erforderlichen Maßnahmen",
    "Dentro de las medidas requeridas",
    "Brenda masave të kërkuara"
  ],
  "Copertura completa": [
    "Full coverage",
    "Couverture complète",
    "Vollständige Berichterstattung",
    "Cobertura completa",
    "Mbulim i plotë"
  ],
  "Arrotonda ciascun lato al numero di cabinet più vicino: può superare o restare sotto la misura richiesta.": [
    "Round each side to the nearest cabinet number: it can be over or under the required measurement.",
    "Arrondissez chaque côté au numéro d'armoire le plus proche : la valeur peut être supérieure ou inférieure à la mesure requise.",
    "Runden Sie jede Seite auf die nächstliegende Schranknummer: Das Ergebnis kann über oder unter dem erforderlichen Maß liegen.",
    "Redondea cada lado al número de armario más cercano: puede ser mayor o menor que la medida requerida.",
    "Rrumbullakosni secilën anë në numrin më të afërt të kabinetit: mund të jetë mbi ose nën matjen e kërkuar."
  ],
  "Non supera nessuna delle due misure richieste. Se un cabinet non entra, non propone una configurazione.": [
    "It doesn't exceed either of the two required dimensions. If a cabinet doesn't fit, it doesn't offer a configuration.",
    "Ses dimensions ne dépassent aucune des deux limites requises. Si un meuble ne convient pas, il ne propose aucune configuration.",
    "Es überschreitet keine der beiden erforderlichen Abmessungen. Wenn ein Schrank nicht passt, bietet er keine Konfigurationsmöglichkeit.",
    "No excede ninguna de las dos dimensiones requeridas. Si un mueble no cabe, no ofrece ninguna configuración.",
    "Nuk tejkalon asnjërën nga dy dimensionet e kërkuara. Nëse një kabinet nuk përshtatet, atëherë nuk ofron konfigurim."
  ],
  "Raggiunge o supera entrambe le misure richieste, utilizzando cabinet interi.": [
    "Meets or exceeds both required measurements, using entire cabinets.",
    "Respecte ou dépasse les deux dimensions requises, en utilisant des armoires entières.",
    "Erfüllt oder übertrifft beide geforderten Maße, wobei ganze Schränke verwendet werden.",
    "Cumple o supera ambas medidas requeridas, utilizando gabinetes completos.",
    "Përmbush ose tejkalon të dy matjet e kërkuara, duke përdorur kabinete të tëra."
  ],
  "Desired width (m)": [
    "Desired width (m)",
    "Largeur souhaitée (m)",
    "Gewünschte Breite (m)",
    "Ancho deseado (m)",
    "Gjerësia e dëshiruar (m)"
  ],
  "Cabinet width (mm)": [
    "Cabinet width (mm)",
    "Largeur du meuble (mm)",
    "Schrankbreite (mm)",
    "Ancho del armario (mm)",
    "Gjerësia e kabinetit (mm)"
  ],
  "Width (m)": [
    "Width (m)",
    "Largeur (m)",
    "Breite (m)",
    "Ancho (m)",
    "Gjerësia (m)"
  ],
  "Sizing criterion": [
    "Sizing criteria",
    "Critères de dimensionnement",
    "Größenkriterien",
    "Criterios de dimensionamiento",
    "Kriteret e madhësisë"
  ],
  "Closest dimensions": [
    "Closest dimensions",
    "Dimensions les plus proches",
    "Nächste Abmessungen",
    "Dimensiones más cercanas",
    "Dimensionet më të afërta"
  ],
  "Within requested dimensions": [
    "Within requested dimensions",
    "Dans les dimensions demandées",
    "Innerhalb der angeforderten Abmessungen",
    "Dentro de las dimensiones solicitadas",
    "Brenda dimensioneve të kërkuara"
  ],
  "Full coverage": [
    "Full coverage",
    "Couverture complète",
    "Vollständige Berichterstattung",
    "Cobertura completa",
    "Mbulim i plotë"
  ],
  "Rounds each side to the nearest cabinet count; dimensions may be larger or smaller than requested.": [
    "Rounds each side to the nearest cabinet count; dimensions may be larger or smaller than requested.",
    "Chaque côté est arrondi au nombre d'armoires le plus proche ; les dimensions peuvent être supérieures ou inférieures à celles demandées.",
    "Rundet jede Seite auf die nächste Schrankanzahl; die Abmessungen können größer oder kleiner als gewünscht sein.",
    "Redondea cada lado al número de gabinetes más cercano; las dimensiones pueden ser mayores o menores a las solicitadas.",
    "Rrumbullakos secilën anë në numërimin më të afërt të dollapëve; dimensionet mund të jenë më të mëdha ose më të vogla se sa kërkohet."
  ],
  "Never exceeds either requested dimension. No configuration is offered if a cabinet cannot fit.": [
    "Never exceeds either requested dimension. No configuration is offered if a cabinet cannot fit.",
    "Ne dépasse jamais les dimensions demandées. Aucune configuration n'est proposée si un meuble ne peut pas être installé.",
    "Die angegebenen Maße werden niemals überschritten. Falls ein Schrank nicht passt, wird keine Konfiguration angeboten.",
    "Nunca excede ninguna de las dimensiones solicitadas. No se ofrece ninguna configuración si el mueble no cabe.",
    "Nuk tejkalon kurrë asnjërën nga dimensionet e kërkuara. Nuk ofrohet asnjë konfigurim nëse nuk mund të vendoset një kabinet."
  ],
  "Meets or exceeds both requested dimensions using whole cabinets.": [
    "Meets or exceeds both requested dimensions using whole cabinets.",
    "Respecte ou dépasse les deux dimensions demandées en utilisant des armoires complètes.",
    "Erfüllt oder übertrifft beide geforderten Maße durch die Verwendung ganzer Schränke.",
    "Cumple o supera ambas dimensiones solicitadas utilizando gabinetes completos.",
    "Përmbush ose tejkalon të dy dimensionet e kërkuara duke përdorur kabinete të tëra."
  ],
  "Riepilogo": [
    "Summary",
    "Résumé",
    "Zusammenfassung",
    "Resumen",
    "Përmbledhje"
  ],
  "Matrice": [
    "Matrix",
    "Matrice",
    "Matrix",
    "Matriz",
    "Matricë"
  ],
  "Rete": [
    "Net",
    "Filet",
    "Netto",
    "Neto",
    "Rrjeti"
  ],
  "Potenza": [
    "Power",
    "Pouvoir",
    "Leistung",
    "Fuerza",
    "Fuqia"
  ],
  "Informazioni hardware": [
    "Hardware information",
    "Informations sur le matériel",
    "Hardwareinformationen",
    "Información sobre el hardware",
    "Informacion mbi harduerin"
  ],
  "Progetto LED wall": [
    "LED wall project",
    "projet de mur LED",
    "LED-Wandprojekt",
    "Proyecto de pared LED",
    "Projekti i murit LED"
  ],
  "Layout LED wall": [
    "LED wall layout",
    "agencement du mur LED",
    "LED-Wandlayout",
    "Diseño de pared LED",
    "Paraqitja e murit LED"
  ],
  "Salva progetto": [
    "Save project",
    "Enregistrer le projet",
    "Projekt speichern",
    "Guardar proyecto",
    "Ruaj projektin"
  ],
  "Zoom layout (%)": [
    "Layout Zoom (%)",
    "Zoom de la mise en page (%)",
    "Layout-Zoom (%)",
    "Zoom de diseño (%)",
    "Zmadhimi i Planit (%)"
  ],
  "Area commerciale": [
    "Commercial area",
    "Zone commerciale",
    "Gewerbegebiet",
    "Zona comercial",
    "Zonë tregtare"
  ],
  "Confronto dimensionale con monitor standard": [
    "Size comparison with standard monitors",
    "Comparaison de taille avec les moniteurs standard",
    "Größenvergleich mit Standardmonitoren",
    "Comparación de tamaño con monitores estándar",
    "Krahasimi i madhësisë me monitorët standardë"
  ],
  "Hardware information": [
    "Hardware information",
    "Informations sur le matériel",
    "Hardwareinformationen",
    "Información sobre el hardware",
    "Informacion mbi harduerin"
  ],
  "Panel details": [
    "Panel details",
    "Détails du panneau",
    "Paneldetails",
    "Detalles del panel",
    "Detajet e panelit"
  ],
  "LED wall project": [
    "LED wall project",
    "projet de mur LED",
    "LED-Wandprojekt",
    "Proyecto de pared LED",
    "Projekti i murit LED"
  ],
  "LED wall layout": [
    "LED wall layout",
    "agencement du mur LED",
    "LED-Wandlayout",
    "Diseño de pared LED",
    "Paraqitja e murit LED"
  ],
  "Save project": [
    "Save project",
    "Enregistrer le projet",
    "Projekt speichern",
    "Guardar proyecto",
    "Ruaj projektin"
  ],
  "Layout zoom (%)": [
    "Layout zoom (%)",
    "Zoom de la mise en page (%)",
    "Layout-Zoom (%)",
    "Zoom de diseño (%)",
    "Zmadhimi i faqosjes (%)"
  ],
  "Commercial area": [
    "Commercial area",
    "Zone commerciale",
    "Gewerbegebiet",
    "Zona comercial",
    "Zonë tregtare"
  ],
  "Standard monitor size comparison": [
    "Standard monitor size comparison",
    "Comparaison des tailles d'écran standard",
    "Vergleich der Standardmonitorgrößen",
    "Comparación del tamaño de un monitor estándar",
    "Krahasimi i madhësisë standarde të monitorit"
  ],
  "Résumé": [
    "Résumé",
    "CV",
    "Wieder aufnehmen",
    "Reanudar",
    "CV"
  ],
  "Contrôleur": [
    "Controller",
    "Contrôleur",
    "Regler",
    "Controlador",
    "Kontrolluesi"
  ],
  "Réseau": [
    "Network",
    "Réseau",
    "Netzwerk",
    "Red",
    "Rrjeti"
  ],
  "Informations matériel": [
    "Informations matériel",
    "Matériel d'information",
    "Informationen matériel",
    "Información material",
    "Materiale informacioni"
  ],
  "Détail des panneaux": [
    "Detail of the panels",
    "Détail des panneaux",
    "Detail der Paneele",
    "Detalle de los paneles",
    "Detajet e paneleve"
  ],
  "Projet LED wall": [
    "Project LED wall",
    "Mur LED projeté",
    "LED-Wandprojektion",
    "Proyecto de pantalla LED",
    "Projekti i murit LED"
  ],
  "Disposition LED wall": [
    "LED wall layout",
    "agencement du mur LED",
    "LED-Wandlayout",
    "Diseño de pared LED",
    "Paraqitja e murit LED"
  ],
  "Enregistrer le projet": [
    "Enregistrer le projet",
    "Sauvegarder le projet",
    "Enspeicherer le projet",
    "Enregistrer le projet",
    "Regjistro projektin"
  ],
  "Zoom (%)": [
    "Zoom (%)",
    "Zoom (%)",
    "Zoom (%)",
    "Zoom (%)",
    "Zmadhimi (%)"
  ],
  "Espace commercial": [
    "Commercial space",
    "Espace commercial",
    "Gewerbefläche",
    "Espacio comercial",
    "Hapësirë ​​komerciale"
  ],
  "Comparaison avec les moniteurs standard": [
    "Comparison with standard monitors",
    "Comparaison avec les moniteurs standard",
    "Vergleich mit Standardmonitoren",
    "Comparación con monitores estándar",
    "Krahasimi me monitorët standardë"
  ],
  "Übersicht": [
    "Overview",
    "Aperçu",
    "Überblick",
    "Descripción general",
    "Përmbledhje"
  ],
  "Projekt speichern": [
    "Project speichern",
    "Projets de stockage",
    "Projekt gespeichert",
    "Proyecto guardar",
    "Projekti speichern"
  ],
  "Größenvergleich mit Standardmonitoren": [
    "Größenvergleich mit Standardmonitoren",
    "Größenvergleich mit Standardmonitoren",
    "Größenvergleich mit Standardmonitoren",
    "Grandes monitores con monitores estándar",
    "Größenvergleich mit Standardmonitoren"
  ],
  "Alimentación": [
    "Alimentación",
    "Alimentación",
    "Alimentación",
    "Alimentación",
    "Ushqim"
  ],
  "Información de hardware": [
    "Información de hardware",
    "Information de hardware",
    "Hardwareinformationen",
    "Información de hardware",
    "Informacion mbi harduerin"
  ],
  "Detalle de paneles": [
    "Details of panels",
    "Détails des panneaux",
    "Details der Paneele",
    "Detalles de los paneles",
    "Detajet e paneleve"
  ],
  "Proyecto LED wall": [
    "Project LED wall",
    "Mur LED projeté",
    "LED-Wandprojektion",
    "Proyecto de pantalla LED",
    "Projekti i murit LED"
  ],
  "Diseño LED wall": [
    "LED wall design",
    "Conception de mur LED",
    "LED-Wanddesign",
    "diseño de pared LED",
    "Dizajn muri LED"
  ],
  "Guardar proyecto": [
    "Guardar proyecto",
    "Enregistrer le projet",
    "Projekt speichern",
    "Guardar proyecto",
    "Mbrojtja e projektit"
  ],
  "Área comercial": [
    "Commercial area",
    "Zone commerciale",
    "Gewerbegebiet",
    "Zona comercial",
    "Zonë tregtare"
  ],
  "Comparación con monitores estándar": [
    "Comparison with standard monitors",
    "Comparaison avec les moniteurs standard",
    "Vergleich mit Standardmonitoren",
    "Comparación con monitores estándar",
    "Krahasimi me monitorët standardë"
  ],
  "Përmbledhje": [
    "Përmbledhje",
    "Përmbledhje",
    "Përmbledhje",
    "Përmbledhje",
    "Përmbledhje"
  ],
  "Furnizimi me energji": [
    "Furnizimi me energji",
    "Furnizimi me energji",
    "Furnizimi me energji",
    "Furnizimi me energji",
    "Furnizim me energji"
  ],
  "Informacion mbi pajisjet": [
    "Informacion mbi pajisjet",
    "Information mbi pajisjet",
    "Informacion mbi pajisjet",
    "Información mbi pajisjet",
    "Informacion mbi faqen"
  ],
  "Detajet e paneleve": [
    "Detajet and paneleve",
    "Détajet et paneleve",
    "Detajet und Paneleve",
    "Detajet y paneleve",
    "Detajet dhe paneleve"
  ],
  "Projekti LED wall": [
    "Project LED wall",
    "Mur LED projeté",
    "LED-Wandprojektion",
    "Proyecto de pantalla LED",
    "Projekti i murit LED"
  ],
  "Paraqitja e LED wall": [
    "Paraqitja and LED wall",
    "Paraqitja et mur LED",
    "Paraqitja und LED-Wand",
    "Paraqitja y pared LED",
    "Paraqitja dhe muri LED"
  ],
  "Ruaj projektin": [
    "Ruaj projektin",
    "Projet Ruaj",
    "Ruaj projektin",
    "Ruaj projektin",
    "Projekti Ruaj"
  ],
  "Zmadhimi (%)": [
    "Zmadhimi (%)",
    "Zmadhimi (%)",
    "Zmadhimi (%)",
    "Zmadhimi (%)",
    "Zmadhimi (%)"
  ],
  "Zona tregtare": [
    "Tregtare area",
    "région de Tregtare",
    "Gebiet Tregtare",
    "Área de Tregtare",
    "Zona Tregtare"
  ],
  "Krahasimi i përmasave me monitorët standardë": [
    "Krahasimi i përmasave me monitorët standardë",
    "Krahasimi et je peux me sauvegarder le moniteur standard",
    "Krahasimi hält mich immer auf dem Standardmonitor",
    "Krahasimi y përmasave me monitorët estándar",
    "Krahasimi i përmasave me monitorët standardë"
  ],
  "Gjatësia e dëshiruar (m)": [
    "Gjatësia e dëshiruar (m)",
    "Gjatësia e dëshiruar (m)",
    "Gjatësia e dëshiruar (m)",
    "Gjatësia e dëshiruar (m)",
    "Gjatësia e dëshiruar (m)"
  ],
  "Gjatësia e kabinetit (mm)": [
    "Gjatësia e kabinetit (mm)",
    "Gjatësia e kabinetit (mm)",
    "Gjatësia e kabinetit (mm)",
    "Gjatësia e kabinetit (mm)",
    "Gjatësia e kabinetit (mm)"
  ],
  "Gjatësia (m)": [
    "Gjatësia (m)",
    "Gjatësia (m)",
    "Gjatësia (m)",
    "Gjatësia (m)",
    "Gjatësia (m)"
  ],
  "Kriteri i dimensionimit": [
    "Kriteri i dimensionimit",
    "Kriteri i dimensionimit",
    "Kriterien und Dimensionen",
    "Criterios y dimensiones",
    "Kriteret e dimensionimit"
  ],
  "Përmasat më të afërta": [
    "Përmasat më të afërta",
    "Përmasat më të afërta",
    "Përmasat më të afërta",
    "Përmasat më të afërta",
    "Përmasat më të fundit"
  ],
  "Brenda përmasave të kërkuara": [
    "Brenda përmasave të kërkuara",
    "Brenda permasave të kërkuara",
    "Brenda hat es geschafft",
    "Brenda përmasave të kërkuara",
    "Brenda përmasave të kërkuara"
  ],
  "Mbulim i plotë": [
    "Mbulim i plotë",
    "Mbulim i plotë",
    "Mbulim i plotë",
    "Mbulim i plotë",
    "Mbulim i plotë"
  ],
  "Rrumbullakos secilën anë në numrin më të afërt të kabineteve; përmasat mund të jenë më të mëdha ose më të vogla.": [
    "Rrumbullakos secilën anë në numrin më të afërt të kabineteve; please let me know what you want.",
    "Rrumbullakos secilën anë në numrin më të të afërt të kabineteve; s'il vous plaît laissez-moi savoir ce que vous voulez.",
    "Rrumbullakos sekundiert und nährt die Zahl nach dem Kabinett; Bitte lassen Sie mich wissen, was Sie wollen.",
    "Rrumbullakos secilën anë në numrin më të afërt të kabineteve; por favor déjame saber lo que quieres.",
    "Rrumbullakos anën e një numri më të afërt të kabineteve; ju lutem më tregoni se çfarë dëshironi."
  ],
  "Nuk tejkalon asnjërën nga përmasat e kërkuara. Nëse nuk përshtatet asnjë kabinet, nuk propozohet konfigurim.": [
    "Nuk tejkalon asnjërën nga përmasat e kërkuara. Nëse nuk përshtatet asnjë kabinet, nuk propozohet konfigurim.",
    "Nuk tejkalon asnjërën nga përmasat e kërkuara. Nëse nuk përshtatet asnjë kabinet, nuk propozohet configimim.",
    "Versuchen Sie nicht, die Arbeit zu erledigen und zu beenden. Wenn Sie keinen Schrank mehr haben, können Sie ihn nicht konfigurieren.",
    "Nuk tejkalon asnjërën nga permasat e kërkuara. Nëse nuk përshtatet asnjë kabinet, nuk propozohet konfigurim.",
    "Nuk tejkalon asnjërën nga përmasat e kërkuara. Nëse nuk përshtatet asnjë kabinet, nuk propozohet konfigurim."
  ],
  "Arrin ose tejkalon të dyja përmasat e kërkuara duke përdorur kabinete të plota.": [
    "Arrin ose tejkalon të dyja përmasat e kërkuara duke përdorur kabinete të plota.",
    "Arrin ose tejkalon të dyja përmasat e kërkuara duke përdorur kabinete të plota.",
    "Arrin war kurz davor, zu schlafen, und der Herzog musste sein Kabinett auf die Handlung übertragen.",
    "Arrin ose tejkalon të dyja përmasat e kërkuara duke përdorur kabinete të plota.",
    "Arrin ose mbin të dyja përmasat e kërkuara duke përdorur kabinete të plota."
  ],
  "Lingua / Language": [
    "Language",
    "Langue",
    "Sprache",
    "Idioma",
    "Gjuha"
  ],
  "Français": [
    "French",
    "Français",
    "Französisch",
    "Francés",
    "frëngjisht"
  ],
  "Español": [
    "Spanish",
    "Espagnol",
    "Spanisch",
    "Español",
    "Spanjisht"
  ],
  "© {date.today().year} Davide Pedretti Biagioni · {tr('version')} {APP_VERSION}": [
    "© {date.today().year} Davide Pedretti Biagioni · {tr('version')} {APP_VERSION}",
    "© {date.today().year} Davide Pedretti Biagioni · {tr('version')} {APP_VERSION}",
    "© {date.today().year} Davide Pedretti Biagioni · {tr('version')} {APP_VERSION}",
    "© {date.today().year} Davide Pedretti Biagioni · {tr('version')} {APP_VERSION}",
    "© {date.today().year} Davide Pedretti Biagioni · {tr('version')} {APP_VERSION}"
  ],
  "**{tr('sizing_' + mode, language)}:** {tr('sizing_' + mode + '_help', language)}": [
    "**{tr('sizing_' + mode, language)}:** {tr('sizing_' + mode + '_help', language)}",
    "**{tr('sizing_' + mode, language)}:** {tr('sizing_' + mode + '_help', language)}",
    "**{tr('sizing_' + mode, language)}:** {tr('sizing_' + mode + '_help', language)}",
    "**{tr('sizing_' + mode, language)}:** {tr('sizing_' + mode + '_help', language)}",
    "**{tr('madhësia_' + modaliteti, gjuha)}:** {tr('madhësia_' + modaliteti + '_ndihma', gjuha)}"
  ],
  "EUR {value:,.2f}": [
    "EUR {value:,.2f}",
    "EUR {valeur:,.2f}",
    "EUR {value:,.2f}",
    "EUR {valor:,.2f}",
    "EUR {vlera:,.2f}"
  ],
  "Preventivo LED wall": [
    "LED wall quote",
    "Citation murale LED",
    "LED-Wandzitat",
    "Cita de pared LED",
    "Citat për murin LED"
  ],
  "Spett.le ": [
    "Dear Sir,",
    "Cher Monsieur,",
    "Lieber Herr,",
    "Estimado señor,",
    "I nderuar Zotëri,"
  ],
  "Dimensioni: {width:.2f} x {height:.2f} m": [
    "Dimensions: {width:.2f} x {height:.2f} m",
    "Dimensions : {largeur : 0,2f} x {hauteur : 0,2f} m",
    "Abmessungen: {Breite:.2f} x {Höhe:.2f} m",
    "Dimensiones: {ancho: 0,2f} x {alto: 0,2f} m",
    "Përmasat: {gjerësia: 0.2f} x {lartësia: 0.2f} m"
  ],
  "Ambiente: {environment} - Manutenzione: {maintenance}": [
    "Environment: {environment} - Maintenance: {maintenance}",
    "Environnement : {environment} - Maintenance : {maintenance}",
    "Umgebung: {environment} - Wartung: {maintenance}",
    "Medio ambiente: {environment} - Mantenimiento: {maintenance}",
    "Mjedisi: {mjedisi} - Mirëmbajtja: {mirëmbajtje}"
  ],
  "Descrizione": [
    "Description",
    "Description",
    "Beschreibung",
    "Descripción",
    "Përshkrimi"
  ],
  "Qtà": [
    "Qty",
    "Qté",
    "Menge",
    "Cantidad",
    "Sasia"
  ],
  "Prezzo unitario": [
    "Unit price",
    "Prix ​​unitaire",
    "Stückpreis",
    "Precio unitario",
    "Çmimi për njësi"
  ],
  "Totale": [
    "Total",
    "Total",
    "Gesamt",
    "Total",
    "Totali"
  ],
  "Spare part ({spare_percent:g}%)": [
    "Spare part ({spare_percent:g}%)",
    "Pièce de rechange ({spare_percent:g}%)",
    "Ersatzteil ({spare_percent:g}%)",
    "Pieza de repuesto ({spare_percent:g}%)",
    "Pjesë këmbimi ({spare_percent:g}%)"
  ],
  "Installazione": [
    "Installation",
    "Installation",
    "Installation",
    "Instalación",
    "Instalimi"
  ],
  "Totale IVA esclusa": [
    "Total excluding VAT",
    "Total hors TVA",
    "Gesamtbetrag ohne MwSt.",
    "Total sin IVA",
    "Totali pa TVSH"
  ],
  "UD5 - P. IVA 13463350960": [
    "UD5 - VAT number 13463350960",
    "UD5 - Numéro de TVA 13463350960",
    "UD5 - Umsatzsteuer-Identifikationsnummer 13463350960",
    "UD5 - Número de IVA 13463350960",
    "UD5 - Numri i TVSH-së 13463350960"
  ],
  "Viale Andrea Doria, 20 - 20124 Milano": [
    "Viale Andrea Doria, 20 - 20124 Milan",
    "Viale Andrea Doria, 20 - 20124 Milan",
    "Viale Andrea Doria, 20 - 20124 Mailand",
    "Viale Andrea Doria, 20 - 20124 Milán",
    "Viale Andrea Doria, 20 - 20124 Milan"
  ],
  "Davide Pedretti Biagioni": [
    "Davide Pedretti Biagioni",
    "Davide Pedretti Biagioni",
    "Davide Pedretti Biagioni",
    "Davide Pedretti Biagioni",
    "Davide Pedretti Biagioni"
  ],
  "Le dimensioni del wall e dei pannelli devono essere positive.": [
    "The dimensions of the wall and panels must be positive.",
    "Les dimensions du mur et des panneaux doivent être positives.",
    "Die Abmessungen der Wand und der Paneele müssen positiv sein.",
    "Las dimensiones de la pared y los paneles deben ser positivas.",
    "Dimensionet e murit dhe paneleve duhet të jenë pozitive."
  ],
  "Pannelli: {len(data.get('panels', []))}": [
    "Panels: {len(data.get('panels', []))}",
    "Panneaux : {len(data.get('panels', []))}",
    "Panels: {len(data.get('panels', []))}",
    "Paneles: {len(data.get('panels', []))}",
    "Panelet: {len(data.get('panelet', []))}"
  ],
  "Dimensione: {wall_width:g} x {wall_height:g} mm": [
    "Dimension: {wall_width:g} x {wall_height:g} mm",
    "Dimension : {largeur_mur:g} x {hauteur_mur:g} mm",
    "Abmessung: {wall_width:g} x {wall_height:g} mm",
    "Dimensiones: {ancho_pared:g} x {alto_pared:g} mm",
    "Përmasat: {gjerësia_e_murit:g} x {lartësia_e_murit:g} mm"
  ],
  "Matrice: {data.get('matrix_model') or 'non selezionata'}": [
    "Matrix: {data.get('matrix_model') or 'not selected'}",
    "Matrice : {data.get('matrix_model') ou 'non sélectionné'}",
    "Matrix: {data.get('matrix_model') or 'not selected'}",
    "Matriz: {data.get('matrix_model') o 'no seleccionado'}",
    "Matrica: {data.get('matrix_model') ose 'nuk është zgjedhur'}"
  ],
  "Punti corrente: {sum(p['kind'] == 'power' for p in points)}": [
    "Current points: {sum(p['kind'] == 'power' for p in points)}",
    "Points actuels : {somme(p['kind'] == 'power' pour p dans points)}",
    "Aktuelle Punkte: {sum(p['kind'] == 'power' for p in points)}",
    "Puntos actuales: {sum(p['kind'] == 'power' for p in points)}",
    "Pikat aktuale: {sum(p['kind'] == 'power' për p në pikë)}"
  ],
  "Percorsi corrente: {sum(r.get('kind') == 'power' for r in routes)}": [
    "Current routes: {sum(r.get('kind') == 'power' for r in routes)}",
    "Routes actuelles : {sum(r.get('kind') == 'power' for r in routes)}",
    "Aktuelle Routen: {sum(r.get('kind') == 'power' for r in routes)}",
    "Rutas actuales: {sum(r.get('kind') == 'power' for r in routes)}",
    "Rrugët aktuale: {sum(r.get('kind') == 'power' për r në rrugë)}"
  ],
  "Segmenti elettrici: {len(power_paths)}": [
    "Power Segments: {len(power_paths)}",
    "Segments de puissance : {len(power_paths)}",
    "Stromversorgungssegmente: {len(power_paths)}",
    "Segmentos de potencia: {len(power_paths)}",
    "Segmentet e Fuqisë: {len(shtigjet_e_fuqisë)}"
  ],
  "Segmenti rete: {len(data.get('network_segments', paths_by_segment))}": [
    "Network segments: {len(data.get('network_segments', paths_by_segment))}",
    "Segments de réseau : {len(data.get('network_segments', paths_by_segment))}",
    "Netzwerksegmente: {len(data.get('network_segments', paths_by_segment))}",
    "Segmentos de red: {len(data.get('network_segments', paths_by_segment))}",
    "Segmentet e rrjetit: {len(data.get('segmentet_e_rrjetit', shtigjet_nga_segmenti))}"
  ],
  "Porte M (Main) / B (Backup)": [
    "Ports M (Main) / B (Backup)",
    "Ports M (Principal) / B (Secours)",
    "Anschlüsse M (Hauptanschluss) / B (Backup)",
    "Puertos M (Principal) / B (Respaldo)",
    "Portat M (Kryesore) / B (Rezervë)"
  ],
  "... altre {len(assignments) - len(visible_assignments)} porte": [
    "... other {len(assignments) - len(visible_assignments)} ports",
    "... autres ports {len(assignments) - len(visible_assignments)}",
    "... andere {len(assignments) - len(visible_assignments)} Ports",
    "... otros {len(asignaciones) - len(asignaciones_visibles)} puertos",
    "... porte të tjera {len(assignments) - len(visible_assignments)}"
  ],
  "Rete Main": [
    "Main Network",
    "Réseau principal",
    "Hauptnetz",
    "Red principal",
    "Rrjeti Kryesor"
  ],
  "Rete Backup": [
    "Backup Network",
    "Réseau de secours",
    "Backup-Netzwerk",
    "Red de respaldo",
    "Rrjeti i Rezervimit"
  ],
  "Punti rete": [
    "Network points",
    "Points de réseau",
    "Netzwerkpunkte",
    "Puntos de red",
    "Pikat e rrjetit"
  ],
  "Schema di rete": [
    "Network diagram",
    "Diagramme de réseau",
    "Netzwerkdiagramm",
    "Diagrama de red",
    "Diagrama e rrjetit"
  ],
  "Schema di corrente": [
    "Current diagram",
    "Schéma actuel",
    "Stromdiagramm",
    "Diagrama actual",
    "Diagrami aktual"
  ],
  "Punti corrente: {sum(point['kind'] == 'power' for point in visible_points)}": [
    "Current points: {sum(point['kind'] == 'power' for point in visible_points)}",
    "Points actuels : {somme(point['kind'] == 'power' pour point dans visible_points)}",
    "Aktuelle Punkte: {sum(point['kind'] == 'power' for point in visible_points)}",
    "Puntos actuales: {sum(point['kind'] == 'power' for point in visible_points)}",
    "Pikat aktuale: {sum(point['kind'] == 'power' për pikën në pikat_e_dukshme)}"
  ],
  "Percorsi rete: {len(network_paths)}": [
    "Network Paths: {len(network_paths)}",
    "Chemins réseau : {len(network_paths)}",
    "Netzwerkpfade: {len(network_paths)}",
    "Rutas de red: {len(network_paths)}",
    "Shtigjet e Rrjetit: {len(rrjetet_e_rrjetit)}"
  ],
  "Segmenti rete: {len(data.get('network_segments', []))}": [
    "Network segments: {len(data.get('network_segments', []))}",
    "Segments de réseau : {len(data.get('network_segments', []))}",
    "Netzwerksegmente: {len(data.get('network_segments', []))}",
    "Segmentos de red: {len(data.get('network_segments', []))}",
    "Segmentet e rrjetit: {len(data.get('segmentet_e_rrjetit', []))}"
  ],
  "Altri segmenti nel tracciato": [
    "Other segments in the track",
    "Autres segments du circuit",
    "Weitere Abschnitte der Strecke",
    "Otros segmentos de la pista",
    "Segmente të tjera në pistë"
  ],
  "Sorgente: {segment['source_point_id']}": [
    "Source: {segment['source_point_id']}",
    "Source : {segment['source_point_id']}",
    "Quelle: {segment['source_point_id']}",
    "Fuente: {segmento['source_point_id']}",
    "Burimi: {segment['source_point_id']}"
  ],
  "Pannelli: ": [
    "Panels:",
    "Panneaux :",
    "Paneele:",
    "Paneles:",
    "Panelet:"
  ],
  "Porte Main / Backup": [
    "Main / Backup Ports",
    "Ports principaux / de secours",
    "Haupt-/Backup-Anschlüsse",
    "Puertos principales/de respaldo",
    "Portat kryesore / rezervë"
  ],
  "({assignment['role']}) -> {assignment['segment_id']}": [
    "({assignment['role']}) -> {assignment['segment_id']}",
    "({assignment['role']}) -> {assignment['segment_id']}",
    "({assignment['role']}) -> {assignment['segment_id']}",
    "({assignment['role']}) -> {assignment['segment_id']}",
    "({assignment['rol']}) -> {assignment['segment_id']}"
  ],
  "... altre {len(assignments) - 24} porte": [
    "... more {len(assignments) - 24} ports",
    "... plus de ports {len(affectations) - 24}",
    "... weitere {len(assignments) - 24} Ports",
    "... más {len(asignaciones) - 24} puertos",
    "... më shumë {len(detyra) - 24} porta"
  ],
  "Pagina {page_number} di {len(pages)}": [
    "Page {page_number} of {len(pages)}",
    "Page {page_number} sur {len(pages)}",
    "Seite {page_number} von {len(pages)}",
    "Página {page_number} de {len(pages)}",
    "Faqja {page_number} nga {len(pages)}"
  ],
  "Il pannello di ingresso deve appartenere al segmento.": [
    "The input panel must belong to the segment.",
    "Le panneau d'entrée doit appartenir au segment.",
    "Das Eingabefeld muss zum Segment gehören.",
    "El panel de entrada debe pertenecer al segmento.",
    "Paneli i të dhënave duhet t'i përkasë segmentit."
  ],
  "Un pannello non può comparire più di una volta nel segmento.": [
    "A panel cannot appear more than once in the segment.",
    "Un panneau ne peut apparaître qu'une seule fois dans le segment.",
    "Ein Panel darf in dem Segment nur einmal erscheinen.",
    "Un panel no puede aparecer más de una vez en el segmento.",
    "Një panel nuk mund të shfaqet më shumë se një herë në segment."
  ],
  "S verticale": [
    "S vertical",
    "S vertical",
    "S vertikal",
    "S vertical",
    "S vertikale"
  ],
  "Lineare orizzontale": [
    "Horizontal linear",
    "Linéaire horizontal",
    "Horizontale lineare",
    "Línea horizontal",
    "Horizontale lineare"
  ],
  "Lineare verticale": [
    "Vertical linear",
    "linéaire vertical",
    "Vertikale lineare",
    "Lineal vertical",
    "Linear vertikal"
  ],
  "S orizzontale": [
    "Horizontal S",
    "Horizontal S",
    "Horizontal S",
    "Horizontal S",
    "Horizontal S"
  ],
  "Preset di rete sconosciuto: {preset}.": [
    "Unknown network preset: {preset}.",
    "Préréglage réseau inconnu : {preset}.",
    "Unbekanntes Netzwerk-Preset: {preset}.",
    "Configuración de red desconocida: {preset}.",
    "Paracaktim i panjohur i rrjetit: {paracaktuar}."
  ],
  "Il segmento contiene pannelli non presenti nel layout.": [
    "The segment contains panels not present in the layout.",
    "Ce segment contient des panneaux absents de la mise en page.",
    "Das Segment enthält Panels, die im Layout nicht vorhanden sind.",
    "Este segmento contiene paneles que no están presentes en el diseño.",
    "Segmenti përmban panele që nuk janë të pranishme në paraqitje."
  ],
  "Il percorso contiene pannelli non presenti nel layout.": [
    "The path contains panels not present in the layout.",
    "Le chemin contient des panneaux qui ne figurent pas dans la mise en page.",
    "Der Pfad enthält Bereiche, die im Layout nicht vorhanden sind.",
    "La ruta contiene paneles que no están presentes en el diseño.",
    "Shtegu përmban panele që nuk janë të pranishme në paraqitje."
  ],
  "La coordinata '{label}' deve essere compresa tra ": [
    "The coordinate '{label}' must be between",
    "La coordonnée '{label}' doit être comprise entre",
    "Die Koordinate '{label}' muss zwischen",
    "La coordenada '{label}' debe estar entre",
    "Koordinata '{label}' duhet të jetë midis"
  ],
  "Il cablaggio del progetto deve essere un oggetto.": [
    "The project wiring must be one object.",
    "Le câblage du projet doit constituer un seul objet.",
    "Die Projektverdrahtung muss ein einzelnes Objekt sein.",
    "El cableado del proyecto debe ser un solo objeto.",
    "Lidhja elektrike e projektit duhet të jetë një objekt."
  ],
  "Punti e percorsi del cablaggio devono essere liste.": [
    "Wiring points and routes must be listed.",
    "Les points de raccordement et les itinéraires des câbles doivent être répertoriés.",
    "Die Verdrahtungspunkte und -wege müssen aufgelistet werden.",
    "Deben indicarse los puntos y las rutas del cableado.",
    "Pikat dhe rrugët e instalimeve elektrike duhet të renditen."
  ],
  "I segmenti dei pannelli devono essere un oggetto.": [
    "Panel segments must be one object.",
    "Les segments de panneau doivent constituer un seul objet.",
    "Die Paneelsegmente müssen ein einziges Objekt bilden.",
    "Los segmentos del panel deben ser un solo objeto.",
    "Segmentet e panelit duhet të jenë një objekt i vetëm."
  ],
  "Porte e segmenti di rete devono essere liste.": [
    "Ports and network segments must be lists.",
    "Les ports et les segments de réseau doivent être listés.",
    "Ports und Netzwerksegmente müssen Listen sein.",
    "Los puertos y los segmentos de red deben ser listas.",
    "Portet dhe segmentet e rrjetit duhet të jenë lista."
  ],
  "I segmenti di alimentazione devono essere una lista.": [
    "Power segments must be a list.",
    "Les segments de puissance doivent être listés.",
    "Die Leistungssegmente müssen eine Liste sein.",
    "Los segmentos de potencia deben ser una lista.",
    "Segmentet e fuqisë duhet të jenë një listë."
  ],
  "Ogni punto di collegamento deve essere un oggetto.": [
    "Each connection point must be an object.",
    "Chaque point de connexion doit être un objet.",
    "Jeder Verbindungspunkt muss ein Objekt sein.",
    "Cada punto de conexión debe ser un objeto.",
    "Çdo pikë lidhjeje duhet të jetë një objekt."
  ],
  "Ogni punto di collegamento deve avere un ID.": [
    "Each connection point must have an ID.",
    "Chaque point de connexion doit avoir un identifiant.",
    "Jeder Verbindungspunkt muss eine ID haben.",
    "Cada punto de conexión debe tener un ID.",
    "Çdo pikë lidhjeje duhet të ketë një ID."
  ],
  "L'ID punto '{point_id}' è duplicato.": [
    "The point ID '{point_id}' is duplicated.",
    "L'identifiant du point '{point_id}' est dupliqué.",
    "Die Punkt-ID '{point_id}' ist doppelt vorhanden.",
    "El ID del punto '{point_id}' está duplicado.",
    "ID-ja e pikës '{point_id}' është dublikuar."
  ],
  "Il tipo punto deve essere 'power' oppure 'network'.": [
    "The point type must be 'power' or 'network'.",
    "Le type de point doit être « puissance » ou « réseau ».",
    "Der Punkttyp muss „Strom“ oder „Netzwerk“ sein.",
    "El tipo de punto debe ser 'alimentación' o 'red'.",
    "Lloji i pikës duhet të jetë 'energji' ose 'rrjet'."
  ],
  "Ogni percorso cavo deve essere un oggetto.": [
    "Each cable path must be an object.",
    "Chaque chemin de câble doit être un objet.",
    "Jeder Kabelpfad muss ein Objekt sein.",
    "Cada ruta de cable debe ser un objeto.",
    "Çdo shteg kabllor duhet të jetë një objekt."
  ],
  "Ogni percorso cavo deve avere un ID.": [
    "Each cable path must have an ID.",
    "Chaque chemin de câble doit avoir un identifiant.",
    "Jeder Kabelpfad muss eine ID haben.",
    "Cada ruta de cableado debe tener un identificador.",
    "Çdo shteg kabllor duhet të ketë një ID."
  ],
  "L'ID percorso '{route_id}' è duplicato.": [
    "The route ID '{route_id}' is duplicated.",
    "L'identifiant de route '{route_id}' est dupliqué.",
    "Die Routen-ID '{route_id}' ist doppelt vorhanden.",
    "El ID de ruta '{route_id}' está duplicado.",
    "ID-ja e itinerarit '{route_id}' është dublikuar."
  ],
  "Il tipo percorso deve essere 'power' oppure 'network'.": [
    "The path type must be 'power' or 'network'.",
    "Le type de chemin doit être « alimentation » ou « réseau ».",
    "Der Pfadtyp muss „Strom“ oder „Netzwerk“ sein.",
    "El tipo de ruta debe ser 'power' o 'network'.",
    "Lloji i shtegut duhet të jetë 'energji' ose 'rrjet'."
  ],
  "Il percorso deve collegare due punti distinti.": [
    "The path must connect two distinct points.",
    "Le chemin doit relier deux points distincts.",
    "Der Pfad muss zwei verschiedene Punkte verbinden.",
    "El camino debe conectar dos puntos distintos.",
    "Rruga duhet të lidhë dy pika të dallueshme."
  ],
  "Il percorso fa riferimento a un punto inesistente.": [
    "The path refers to a non-existent point.",
    "Le chemin fait référence à un point inexistant.",
    "Der Pfad verweist auf einen nicht existierenden Punkt.",
    "La ruta hace referencia a un punto inexistente.",
    "Rruga i referohet një pike joekzistente."
  ],
  "I punti iniziale e finale devono essere dello stesso tipo del cavo.": [
    "The start and end points must be of the same type as the cable.",
    "Les points de départ et d'arrivée doivent être du même type que le câble.",
    "Die Start- und Endpunkte müssen vom gleichen Typ wie das Kabel sein.",
    "Los puntos de inicio y fin deben ser del mismo tipo que el cable.",
    "Pikat e fillimit dhe të mbarimit duhet të jenë të të njëjtit lloj si kablloja."
  ],
  "Le tappe del percorso devono essere una lista.": [
    "The stages of the journey must be a list.",
    "Les étapes du voyage doivent être listées.",
    "Die Etappen der Reise müssen in einer Liste zusammengefasst werden.",
    "Las etapas del viaje deben ser una lista.",
    "Fazat e udhëtimit duhet të jenë një listë."
  ],
  "Ogni tappa del percorso deve essere un oggetto.": [
    "Each stage of the journey must be an object.",
    "Chaque étape du voyage doit être un objet.",
    "Jede Etappe der Reise muss ein Objekt sein.",
    "Cada etapa del viaje debe ser un objeto.",
    "Çdo fazë e udhëtimit duhet të jetë një objekt."
  ],
  "Ogni percorso di rete deve avere un ID segmento.": [
    "Each network path must have a segment ID.",
    "Chaque chemin réseau doit avoir un identifiant de segment.",
    "Jeder Netzwerkpfad muss eine Segment-ID haben.",
    "Cada ruta de red debe tener un ID de segmento.",
    "Çdo shteg rrjeti duhet të ketë një ID segmenti."
  ],
  "Pannello e segmento devono avere un ID non vuoto.": [
    "Panel and segment must have a non-empty ID.",
    "Le panneau et le segment doivent avoir un ID non vide.",
    "Panel und Segment müssen eine nicht leere ID haben.",
    "El panel y el segmento deben tener un ID no vacío.",
    "Paneli dhe segmenti duhet të kenë një ID jo-bosh."
  ],
  "La matrice selezionata non è presente nel catalogo MCTRL.": [
    "The selected matrix is ​​not present in the MCTRL catalog.",
    "La matrice sélectionnée n'est pas présente dans le catalogue MCTRL.",
    "Die ausgewählte Matrix ist im MCTRL-Katalog nicht vorhanden.",
    "La matriz seleccionada no está presente en el catálogo MCTRL.",
    "Matrica e zgjedhur nuk është e pranishme në katalogun MCTRL."
  ],
  "Ogni configurazione porta deve essere un oggetto.": [
    "Each port configuration must be an object.",
    "Chaque configuration de port doit être un objet.",
    "Jede Portkonfiguration muss ein Objekt sein.",
    "Cada configuración de puerto debe ser un objeto.",
    "Çdo konfigurim porte duhet të jetë një objekt."
  ],
  "Il numero porta deve essere un intero positivo.": [
    "The port number must be a positive integer.",
    "Le numéro de port doit être un entier positif.",
    "Die Portnummer muss eine positive ganze Zahl sein.",
    "El número de puerto debe ser un número entero positivo.",
    "Numri i portit duhet të jetë një numër i plotë pozitiv."
  ],
  "Il tipo porta deve essere ethernet oppure optical.": [
    "The port type must be ethernet or optical.",
    "Le type de port doit être Ethernet ou optique.",
    "Der Porttyp muss Ethernet oder optisch sein.",
    "El tipo de puerto debe ser Ethernet u óptico.",
    "Lloji i portit duhet të jetë ethernet ose optik."
  ],
  "Il ruolo della porta deve essere M (Main) oppure B (Backup).": [
    "The port role must be M (Main) or B (Backup).",
    "Le rôle du port doit être M (Principal) ou B (Secours).",
    "Die Portrolle muss M (Hauptport) oder B (Backup-Port) sein.",
    "El rol del puerto debe ser M (Principal) o B (Respaldo).",
    "Roli i portit duhet të jetë M (Kryesor) ose B (Rezervë)."
  ],
  "Ogni porta configurata deve avere un ID segmento.": [
    "Each configured port must have a segment ID.",
    "Chaque port configuré doit avoir un ID de segment.",
    "Jeder konfigurierte Port muss eine Segment-ID haben.",
    "Cada puerto configurado debe tener un ID de segmento.",
    "Çdo port i konfiguruar duhet të ketë një ID segmenti."
  ],
  "La porta {port_type} {port} è assegnata più di una volta.": [
    "The port {port_type} {port} is assigned more than once.",
    "Le port {port_type} {port} est attribué plusieurs fois.",
    "Der Port {port_type} {port} wird mehrfach zugewiesen.",
    "El puerto {port_type} {port} se asigna más de una vez.",
    "Porta {port_type} {port} është caktuar më shumë se një herë."
  ],
  "Il segmento '{segment_id.strip()}' ha più di una porta {role}.": [
    "Segment '{segment_id.strip()}' has more than one {role} port.",
    "Le segment '{segment_id.strip()}' possède plus d'un port {role}.",
    "Das Segment '{segment_id.strip()}' hat mehr als einen {role}-Port.",
    "El segmento '{segment_id.strip()}' tiene más de un puerto {role}.",
    "Segmenti '{segment_id.strip()}' ka më shumë se një portë {role}."
  ],
  "Seleziona una matrice MCTRL prima di assegnare le porte.": [
    "Select an MCTRL matrix before assigning ports.",
    "Sélectionnez une matrice MCTRL avant d'affecter les ports.",
    "Wählen Sie vor der Portzuweisung eine MCTRL-Matrix aus.",
    "Seleccione una matriz MCTRL antes de asignar los puertos.",
    "Zgjidhni një matricë MCTRL përpara se të caktoni portat."
  ],
  "La porta {port_type} {port} non è disponibile sulla {matrix_model}.": [
    "The port {port_type} {port} is not available on the {matrix_model}.",
    "Le port {port_type} {port} n'est pas disponible sur le {matrix_model}.",
    "Der Port {port_type} {port} ist auf dem {matrix_model} nicht verfügbar.",
    "El puerto {port_type} {port} no está disponible en el {matrix_model}.",
    "Porta {port_type} {port} nuk është e disponueshme në {matrix_model}."
  ],
  "Ogni segmento di rete deve essere un oggetto.": [
    "Each network segment must be an object.",
    "Chaque segment de réseau doit être un objet.",
    "Jedes Netzwerksegment muss ein Objekt sein.",
    "Cada segmento de red debe ser un objeto.",
    "Çdo segment rrjeti duhet të jetë një objekt."
  ],
  "Ogni segmento di rete deve avere un ID.": [
    "Each network segment must have an ID.",
    "Chaque segment de réseau doit avoir un identifiant.",
    "Jedes Netzwerksegment muss eine ID haben.",
    "Cada segmento de red debe tener un ID.",
    "Çdo segment rrjeti duhet të ketë një ID."
  ],
  "L'ID segmento '{segment_id}' è duplicato.": [
    "The segment ID '{segment_id}' is duplicated.",
    "L'identifiant de segment '{segment_id}' est dupliqué.",
    "Die Segment-ID '{segment_id}' ist doppelt vorhanden.",
    "El ID de segmento '{segment_id}' está duplicado.",
    "ID-ja e segmentit '{segment_id}' është dublikuar."
  ],
  "Il preset del segmento di rete non è valido.": [
    "The network segment preset is invalid.",
    "Le préréglage du segment réseau est invalide.",
    "Das voreingestellte Netzwerksegment ist ungültig.",
    "El segmento de red preestablecido no es válido.",
    "Paracaktimi i segmentit të rrjetit është i pavlefshëm."
  ],
  "Ogni segmento deve contenere almeno un ID pannello.": [
    "Each segment must contain at least one panel ID.",
    "Chaque segment doit contenir au moins un identifiant de panneau.",
    "Jedes Segment muss mindestens eine Panel-ID enthalten.",
    "Cada segmento debe contener al menos un identificador de panel.",
    "Çdo segment duhet të përmbajë të paktën një ID paneli."
  ],
  "Il pannello '{panel_id}' è già assegnato al segmento ": [
    "The panel '{panel_id}' is already assigned to the segment",
    "Le panneau '{panel_id}' est déjà affecté au segment",
    "Das Panel '{panel_id}' ist dem Segment bereits zugewiesen.",
    "El panel '{panel_id}' ya está asignado al segmento.",
    "Paneli '{panel_id}' i është caktuar tashmë segmentit"
  ],
  "Ogni segmento deve avere un pannello di ingresso.": [
    "Each segment must have an entrance panel.",
    "Chaque segment doit comporter un panneau d'entrée.",
    "Jeder Abschnitt muss über eine Eingangsklappe verfügen.",
    "Cada segmento debe tener un panel de entrada.",
    "Çdo segment duhet të ketë një panel hyrës."
  ],
  "Ogni segmento di alimentazione deve essere un oggetto.": [
    "Each power segment must be an object.",
    "Chaque segment d'alimentation doit être un objet.",
    "Jedes Leistungssegment muss ein Objekt sein.",
    "Cada segmento de potencia debe ser un objeto.",
    "Çdo segment i fuqisë duhet të jetë një objekt."
  ],
  "Ogni segmento di alimentazione deve avere un ID.": [
    "Each power segment must have an ID.",
    "Chaque segment d'alimentation doit avoir un identifiant.",
    "Jedes Leistungssegment muss eine ID haben.",
    "Cada segmento de potencia debe tener una identificación.",
    "Çdo segment i fuqisë duhet të ketë një ID."
  ],
  "L'ID segmento elettrico '{segment_id}' è duplicato.": [
    "The electrical segment ID '{segment_id}' is duplicated.",
    "L'identifiant du segment électrique '{segment_id}' est dupliqué.",
    "Die elektrische Segment-ID '{segment_id}' ist doppelt vorhanden.",
    "El ID del segmento eléctrico '{segment_id}' está duplicado.",
    "ID-ja e segmentit elektrik '{segment_id}' është dublikuar."
  ],
  "Ogni segmento di alimentazione deve avere un punto sorgente.": [
    "Each power segment must have a source point.",
    "Chaque segment d'alimentation doit avoir un point de source.",
    "Jedes Leistungssegment muss einen Einspeisepunkt haben.",
    "Cada segmento de energía debe tener un punto de origen.",
    "Çdo segment i energjisë duhet të ketë një pikë burimi."
  ],
  "Il punto sorgente deve essere un punto di corrente esistente.": [
    "The source point must be an existing current point.",
    "Le point source doit être un point de courant existant.",
    "Der Quellpunkt muss ein bereits vorhandener Strompunkt sein.",
    "El punto de origen debe ser un punto de corriente existente.",
    "Pika burimore duhet të jetë një pikë aktuale ekzistuese."
  ],
  "Il preset del segmento elettrico non è valido.": [
    "The electrical segment preset is invalid.",
    "Le préréglage du segment électrique est invalide.",
    "Die Voreinstellung für das elektrische Segment ist ungültig.",
    "El ajuste preestablecido del segmento eléctrico no es válido.",
    "Parametrat e paracaktuar të segmentit elektrik janë të pavlefshëm."
  ],
  "Ogni segmento di alimentazione deve contenere almeno un pannello.": [
    "Each power segment must contain at least one panel.",
    "Chaque segment d'alimentation doit contenir au moins un panneau.",
    "Jedes Stromversorgungssegment muss mindestens ein Panel enthalten.",
    "Cada segmento de alimentación debe contener al menos un panel.",
    "Çdo segment i energjisë duhet të përmbajë të paktën një panel."
  ],
  "Un pannello non può comparire più di una volta nel segmento elettrico.": [
    "A panel cannot appear more than once in the electrical segment.",
    "Un panneau ne peut apparaître qu'une seule fois dans la section électrique.",
    "Im elektrischen Segment darf ein Bedienfeld nur einmal vorkommen.",
    "Un panel no puede aparecer más de una vez en el segmento eléctrico.",
    "Një panel nuk mund të shfaqet më shumë se një herë në segmentin elektrik."
  ],
  "Il pannello '{panel_id}' è già assegnato a un segmento elettrico.": [
    "The panel '{panel_id}' is already assigned to an electrical segment.",
    "Le panneau '{panel_id}' est déjà affecté à un segment électrique.",
    "Das Panel '{panel_id}' ist bereits einem elektrischen Segment zugeordnet.",
    "El panel '{panel_id}' ya está asignado a un segmento eléctrico.",
    "Paneli '{panel_id}' i është caktuar tashmë një segmenti elektrik."
  ],
  "Ogni segmento di alimentazione deve avere un pannello di ingresso.": [
    "Each power segment must have an input panel.",
    "Chaque segment d'alimentation doit comporter un panneau d'entrée.",
    "Jedes Stromversorgungssegment muss über ein Eingangsfeld verfügen.",
    "Cada segmento de alimentación debe tener un panel de entrada.",
    "Çdo segment i energjisë duhet të ketë një panel hyrjeje."
  ],
  "MCTRL R5": [
    "MCTRL R5",
    "MCTRL R5",
    "MCTRL R5",
    "MCTRL R5",
    "MCTRL R5"
  ],
  "LED Display Controller": [
    "LED Display Controller",
    "Contrôleur d'affichage LED",
    "LED-Display-Controller",
    "Controlador de pantalla LED",
    "Kontrolluesi i ekranit LED"
  ],
  "8 x Gigabit Ethernet; 2 x 10G optical": [
    "8 x Gigabit Ethernet; 2 x 10G optical",
    "8 ports Ethernet Gigabit ; 2 ports optiques 10G",
    "8 x Gigabit-Ethernet; 2 x 10G optisch",
    "8 puertos Gigabit Ethernet; 2 puertos ópticos de 10G.",
    "8 x Gigabit Ethernet; 2 x 10G optik"
  ],
  "LED wall fino a 4K": [
    "LED wall up to 4K",
    "Mur d'écrans LED jusqu'à 4K",
    "LED-Wand bis zu 4K",
    "Pantalla LED de hasta 4K",
    "Mur LED deri në 4K"
  ],
  "Controller MCTRL con ingressi 6G-SDI, DVI e HDMI 1.4.": [
    "MCTRL controller with 6G-SDI, DVI and HDMI 1.4 inputs.",
    "Contrôleur MCTRL avec entrées 6G-SDI, DVI et HDMI 1.4.",
    "MCTRL-Controller mit 6G-SDI-, DVI- und HDMI 1.4-Eingängen.",
    "Controlador MCTRL con entradas 6G-SDI, DVI y HDMI 1.4.",
    "Kontrollues MCTRL me hyrje 6G-SDI, DVI dhe HDMI 1.4."
  ],
  "16 x Gigabit Ethernet; 4 x 10G optical": [
    "16 x Gigabit Ethernet; 4 x 10G optical",
    "16 ports Ethernet Gigabit ; 4 ports optiques 10G",
    "16 x Gigabit-Ethernet; 4 x 10G optisch",
    "16 puertos Gigabit Ethernet; 4 puertos ópticos de 10G.",
    "16 x Gigabit Ethernet; 4 x 10G optik"
  ],
  "LED wall 4K e ad alta risoluzione": [
    "4K and high resolution LED walls",
    "Murs LED 4K et haute résolution",
    "4K- und hochauflösende LED-Wände",
    "Pantallas LED 4K y de alta resolución",
    "Mure LED 4K dhe me rezolucion të lartë"
  ],
  "Controller MCTRL4K con ingressi DP 1.2, HDMI 2.0 e DVI.": [
    "MCTRL4K controller with DP 1.2, HDMI 2.0 and DVI inputs.",
    "Manette MCTRL4K avec entrées DP 1.2, HDMI 2.0 et DVI.",
    "MCTRL4K-Controller mit DP 1.2-, HDMI 2.0- und DVI-Eingängen.",
    "Controlador MCTRL4K con entradas DP 1.2, HDMI 2.0 y DVI.",
    "Kontrollues MCTRL4K me hyrje DP 1.2, HDMI 2.0 dhe DVI."
  ],
  "6 x Gigabit Ethernet": [
    "6 x Gigabit Ethernet",
    "6 ports Ethernet Gigabit",
    "6 x Gigabit-Ethernet",
    "6 x Gigabit Ethernet",
    "6 x Gigabit Ethernet"
  ],
  "LED wall fino a 1920 x 1200": [
    "LED wall up to 1920 x 1200",
    "Mur d'écrans LED jusqu'à 1920 x 1200",
    "LED-Wand bis zu 1920 x 1200",
    "Pantalla LED de hasta 1920 x 1200",
    "Mur LED deri në 1920 x 1200"
  ],
  "Controller MCTRL con ingressi DVI e HDMI 1.3.": [
    "MCTRL controller with DVI and HDMI 1.3 inputs.",
    "Manette MCTRL avec entrées DVI et HDMI 1.3.",
    "MCTRL-Controller mit DVI- und HDMI 1.3-Eingängen.",
    "Controlador MCTRL con entradas DVI y HDMI 1.3.",
    "Kontrollues MCTRL me hyrje DVI dhe HDMI 1.3."
  ],
  "4 x Gigabit Ethernet": [
    "4 x Gigabit Ethernet",
    "4 ports Ethernet Gigabit",
    "4 x Gigabit-Ethernet",
    "4 x Gigabit Ethernet",
    "4 x Gigabit Ethernet"
  ],
  "Controller MCTRL compatto per installazioni di piccola/media dimensione.": [
    "Compact MCTRL controller for small/medium sized installations.",
    "Contrôleur MCTRL compact pour installations de petite et moyenne taille.",
    "Kompakter MCTRL-Controller für kleine/mittelgroße Installationen.",
    "Controlador MCTRL compacto para instalaciones pequeñas/medianas.",
    "Kontrollues kompakt MCTRL për instalime të vogla/mesme."
  ],
  "LED wall fino a 1,3 milioni di pixel": [
    "LED wall up to 1.3 million pixels",
    "Mur LED jusqu'à 1,3 million de pixels",
    "LED-Wand mit bis zu 1,3 Millionen Pixeln",
    "Pantalla LED de hasta 1,3 millones de píxeles",
    "Mur LED deri në 1.3 milion piksel"
  ],
  "MCTRL660 PRO": [
    "MCTRL660 PRO",
    "MCTRL660 PRO",
    "MCTRL660 PRO",
    "MCTRL660 PRO",
    "MCTRL660 PRO"
  ],
  "6 x Gigabit Ethernet; 2 x 10G optical": [
    "6 x Gigabit Ethernet; 2 x 10G optical",
    "6 ports Ethernet Gigabit ; 2 ports optiques 10G",
    "6 x Gigabit-Ethernet; 2 x 10G optisch",
    "6 puertos Gigabit Ethernet; 2 puertos ópticos de 10G.",
    "6 x Gigabit Ethernet; 2 x 10G optik"
  ],
  "LED wall fino a 3,9 milioni di pixel": [
    "LED wall up to 3.9 million pixels",
    "Mur d'images LED jusqu'à 3,9 millions de pixels",
    "LED-Wand mit bis zu 3,9 Millionen Pixeln",
    "Pantalla LED de hasta 3,9 millones de píxeles",
    "Mur LED deri në 3.9 milion piksel"
  ],
  "Controller MCTRL PRO con ingressi DVI, HDMI 1.4 e 3G-SDI.": [
    "MCTRL PRO controller with DVI, HDMI 1.4 and 3G-SDI inputs.",
    "Contrôleur MCTRL PRO avec entrées DVI, HDMI 1.4 et 3G-SDI.",
    "MCTRL PRO Controller mit DVI-, HDMI 1.4- und 3G-SDI-Eingängen.",
    "Controlador MCTRL PRO con entradas DVI, HDMI 1.4 y 3G-SDI.",
    "Kontrollues MCTRL PRO me hyrje DVI, HDMI 1.4 dhe 3G-SDI."
  ],
  "2 x Gigabit Ethernet": [
    "2 x Gigabit Ethernet",
    "2 ports Ethernet Gigabit",
    "2 x Gigabit-Ethernet",
    "2 x Gigabit Ethernet",
    "2 x Gigabit Ethernet"
  ],
  "Controller MCTRL compatto con ingresso DVI.": [
    "Compact MCTRL controller with DVI input.",
    "Manette MCTRL compacte avec entrée DVI.",
    "Kompakter MCTRL-Controller mit DVI-Eingang.",
    "Controlador MCTRL compacto con entrada DVI.",
    "Kontrollues kompakt MCTRL me hyrje DVI."
  ],
  "Restituisce i controller MCTRL del catalogo ufficiale adatti alla risoluzione.": [
    "Returns the MCTRL controllers from the official catalog suitable for the resolution.",
    "Renvoie les contrôleurs MCTRL du catalogue officiel compatibles avec la résolution.",
    "Gibt die für die Auflösung geeigneten MCTRL-Controller aus dem offiziellen Katalog zurück.",
    "Devuelve los controladores MCTRL del catálogo oficial adecuados para la resolución.",
    "Kthen kontrolluesit MCTRL nga katalogu zyrtar të përshtatshëm për rezolucionin."
  ],
  "Le dimensioni della risoluzione devono essere maggiori di zero.": [
    "Resolution size must be greater than zero.",
    "La résolution doit être supérieure à zéro.",
    "Die Auflösung muss größer als null sein.",
    "El tamaño de la resolución debe ser mayor que cero.",
    "Madhësia e rezolucionit duhet të jetë më e madhe se zero."
  ],
  "Mantiene il calcolo legacy delle schede riceventi, senza usarlo per la matrice MCTRL.": [
    "Keeps legacy receiver card calculation, without using it for the MCTRL matrix.",
    "Conserve le calcul de la carte réceptrice héritée, sans l'utiliser pour la matrice MCTRL.",
    "Behält die Berechnung der alten Empfängerkarte bei, ohne sie für die MCTRL-Matrix zu verwenden.",
    "Conserva el cálculo de la tarjeta receptora heredada, sin utilizarlo para la matriz MCTRL.",
    "Ruan llogaritjen e kartës së marrësit të trashëguar, pa e përdorur atë për matricën MCTRL."
  ],
  "Le dimensioni del pannello devono essere maggiori di zero.": [
    "The panel size must be greater than zero.",
    "La taille du panneau doit être supérieure à zéro.",
    "Die Panelgröße muss größer als null sein.",
    "El tamaño del panel debe ser mayor que cero.",
    "Madhësia e panelit duhet të jetë më e madhe se zero."
  ],
  "Calcola i pixel per pannello a partire dalle dimensioni e dal passo.": [
    "Calculate pixels per panel from dimensions and pitch.",
    "Calculer le nombre de pixels par panneau à partir des dimensions et du pas.",
    "Berechnen Sie die Pixel pro Panel anhand der Abmessungen und des Pixelabstands.",
    "Calcula los píxeles por panel a partir de las dimensiones y el paso.",
    "Llogarit pikselët për panel nga dimensionet dhe lartësia."
  ],
  "Il pixel pitch deve essere maggiore di zero.": [
    "The pixel pitch must be greater than zero.",
    "Le pas de pixel doit être supérieur à zéro.",
    "Der Pixelabstand muss größer als null sein.",
    "El tamaño del píxel debe ser mayor que cero.",
    "Hapësira e pikselit duhet të jetë më e madhe se zero."
  ],
  "Frontale": [
    "Front",
    "Devant",
    "Front",
    "Frente",
    "Përpara"
  ],
  "Posteriore": [
    "Rear",
    "Arrière",
    "Hinteren",
    "Trasero",
    "Pjesa e pasme"
  ],
  "Frontale e posteriore": [
    "Front and rear",
    "Avant et arrière",
    "Vorder- und Rückseite",
    "Delantero y trasero",
    "Përpara dhe prapa"
  ]
}
for _label, _values in _SHEET_LABELS.items():
    for _lang, _value in zip(('en','fr','de','es','sq'), _values):
        if _value:
            STRINGS[_lang].setdefault(_label, _value)
for _key, _italian in STRINGS['it'].items():
    for _lang in ('en','fr','de','es','sq'):
        if _italian in STRINGS[_lang]:
            STRINGS[_lang].setdefault(_key, STRINGS[_lang][_italian])
