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
    },
    "en": {
        "target_length": "Desired width (m)",
        "cabinet_length": "Cabinet width (mm)",
        "length_m": "Width (m)",
        "version": "Version",
    },
}


def tr(key, language="it"):
    return STRINGS.get(language, STRINGS["it"]).get(key, STRINGS["it"].get(key, key))


def render_footer():
    st.divider()
    st.caption(f"© {date.today().year} Davide Pedretti Biagioni · {tr('version')} {APP_VERSION}")
