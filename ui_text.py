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
    st.sidebar.selectbox("Lingua / Language", ["it", "en", "fr", "de", "es", "sq"],
                         format_func=lambda v: {"it":"Italiano","en":"English","fr":"Français","de":"Deutsch","es":"Español","sq":"Shqip"}[v],
                         key="ui_language")


def tr(key, language=None):
    language = language or st.session_state.get("ui_language", "it")
    return STRINGS.get(language, STRINGS["it"]).get(key, STRINGS["it"].get(key, key))


def render_footer():
    st.divider()
    st.caption(f"© {date.today().year} Davide Pedretti Biagioni · {tr('version')} {APP_VERSION}")


def sizing_selector(key, language=None):
    modes = ["nearest", "within", "cover"]
    help_text = "\n\n".join(f"**{tr('sizing_' + mode, language)}:** {tr('sizing_' + mode + '_help', language)}" for mode in modes)
    mode = st.selectbox(tr("sizing_label", language), modes, key=key,
                        format_func=lambda value: tr("sizing_" + value, language),
                        help=help_text)
    st.caption(tr("sizing_" + mode + "_help", language))
    return mode
