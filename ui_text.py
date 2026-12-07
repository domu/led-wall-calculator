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


def tr(key, language="it"):
    return STRINGS.get(language, STRINGS["it"]).get(key, STRINGS["it"].get(key, key))


def render_footer():
    st.divider()
    st.caption(f"© {date.today().year} Davide Pedretti Biagioni · {tr('version')} {APP_VERSION}")


def sizing_selector(key, language="it"):
    modes = ["nearest", "within", "cover"]
    help_text = "\n\n".join(f"**{tr('sizing_' + mode, language)}:** {tr('sizing_' + mode + '_help', language)}" for mode in modes)
    mode = st.selectbox(tr("sizing_label", language), modes, key=key,
                        format_func=lambda value: tr("sizing_" + value, language),
                        help=help_text)
    st.caption(tr("sizing_" + mode + "_help", language))
    return mode
