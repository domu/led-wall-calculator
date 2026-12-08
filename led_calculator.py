import json
import time
from pathlib import Path

import pandas as pd
import streamlit as st
from app_version import APP_VERSION
from ui_text import render_footer, sizing_selector, tr
from led_products import PRODUCTS, MAINTENANCE, matching_product
from access_portal import pricing_settings, cabinet_cost, matrix_base_cost, portal, render_sale_price, pricing_admin, pricing_view, pricing_value, log
from advanced_sizing import cabinet_count, viewing_distances, annual_energy
from panel_archive import (
    calculate_total_max_absorption,
    load_panel_archive,
    save_panel_profile,
    update_panel_profile,
)
from wall_layout import (
    build_panel_layout,
    calculate_display_cell_size,
    find_panel_at,
)
from wiring_canvas import render_wiring_canvas
from wiring_pdf import build_project_pdf
from export_filename import pdf_filename
from quote_extras import quote_extras
from wiring_plan import (
    ETHERNET_PORT_PIXEL_CAPACITY,
    NETWORK_ROUTE_PRESETS,
    calculate_ethernet_port_usage,
    empty_wiring_plan,
    next_network_segment_id,
    next_power_segment_id,
    order_selected_panels,
    order_network_panels,
    panel_center_path,
    power_segment_path,
    validate_wiring_plan,
)
from novastar_catalog import (
    get_recommended_controller,
    calculate_panel_pixels,
    novastar_products,
)

st.set_page_config(
    page_title="LED wall calculator",
    page_icon=":material/dashboard:",
    layout="wide",
)

from user_manual import build_user_manual

engineering_user = portal()
transfer = st.session_state.pop("commercial_transfer", None)
if transfer:
    st.session_state["project_import"] = transfer
    st.session_state["project_profile"] = -1
    st.session_state["project_environment"] = transfer.get("environment", "Indoor")
    st.session_state["project_maintenance"] = transfer.get("maintenance", "Da definire")
    for name, value in {
        "panel_width": transfer["cw"], "panel_height": transfer["ch"],
        "panel_pitch": transfer["pitch"], "panel_absorption": transfer["power"],
        "panels_across": transfer["nx"], "panels_down": transfer["ny"],
        "native_enabled": transfer["native"], "native_x": max(1,transfer["px"]),
        "native_y": max(1,transfer["py"]),
    }.items():
        st.session_state[f"{name}_profile_-1"] = value
    for key in ("width","height","mode","fraction","hours","tariff"):
        st.session_state[f"project_{key}"] = transfer[key]
    st.session_state["wall_wiring_manual"] = empty_wiring_plan()
    st.success(tr("Configurazione commerciale importata nell'area progetto."))

if "wall_wiring_manual" not in st.session_state:
    st.session_state["wall_wiring_manual"] = empty_wiring_plan()

# ── Sidebar: configurazione pannelli ────────────────────────────────
panel_archive = load_panel_archive()

with st.sidebar:
    st.title(tr(tr("Specifiche pannello")), icon=":material/tune:")
    st.caption(tr("Cambia tema dal menu in alto a destra → Settings → Appearance."))

    def apply_catalog_product():
        p = PRODUCTS.get(st.session_state.get("project_catalog"))
        if p:
            st.session_state["project_profile"] = -1
            for k, v in {"panel_width_profile_-1":p["width"], "panel_height_profile_-1":p["height"], "panel_pitch_profile_-1":p["pitch"], "native_enabled_profile_-1":False, "project_environment":p["environment"], "project_maintenance":p["maintenance"]}.items():
                st.session_state[k] = v
    st.selectbox(tr(tr("Prodotto a catalogo")), ["Manuale", *PRODUCTS], key="project_catalog", on_change=apply_catalog_product)
    environment = st.selectbox(tr(tr("Ambiente")), ["Indoor", "Outdoor"], key="project_environment")
    maintenance = st.selectbox(tr(tr("Manutenzione")), MAINTENANCE, key="project_maintenance")
    profile_options = [-1, *range(len(panel_archive))]

    def format_profile_option(index: int) -> str:
        if index == -1:
            return "Inserimento manuale"
        profile = panel_archive[index]
        return f"{profile['name']} — {profile['manufacturer']} · {profile['project']}"

    selected_profile_index = st.selectbox(
        tr("Tipo di pannello"),
        options=profile_options,
        key="project_profile",
        format_func=format_profile_option,
        help="Seleziona un profilo salvato oppure inserisci le specifiche manualmente.",
    )
    selected_profile = (
        None if selected_profile_index == -1 else panel_archive[selected_profile_index]
    )
    profile_widget_key = f"profile_{selected_profile_index}"

    col1, col2 = st.columns(2)
    with col1:
        panel_width_mm = st.number_input(
            tr("Larghezza pannello (mm)"),
            min_value=1,
            value=int(selected_profile["width_mm"]) if selected_profile else 960,
            step=10,
            help="Dimensione base del singolo pannello in millimetri",
            key=f"panel_width_{profile_widget_key}",
        )
    with col2:
        panel_height_mm = st.number_input(
            tr("Altezza pannello (mm)"),
            min_value=1,
            value=int(selected_profile["height_mm"]) if selected_profile else 640,
            step=10,
            help="Dimensione altezza del singolo pannello in millimetri",
            key=f"panel_height_{profile_widget_key}",
        )

    pixel_pitch = st.number_input(
        tr("Pixel Pitch (mm)"),
        min_value=0.1,
        max_value=100.0,
        value=float(selected_profile["pixel_pitch_mm"]) if selected_profile else 2.5,
        step=0.5,
        help="Distanza tra due pixel adiacenti (pixel pitch) in millimetri",
        key=f"panel_pitch_{profile_widget_key}",
    )

    max_absorption_per_panel_w = st.number_input(
        tr("Assorbimento massimo per pannello (W)"),
        min_value=0,
        value=int(selected_profile["max_absorption_w"]) if selected_profile else 0,
        step=10,
        help="Valore massimo dichiarato dal produttore; lascia 0 se non disponibile.",
        key=f"panel_absorption_{profile_widget_key}",
    )

    panels_base = st.number_input(
        tr("N° pannelli di base (orizzontale)"),
        min_value=1,
        value=selected_profile["panels_across"] if selected_profile else 4,
        step=1,
        help="Quanti pannelli affiancati sull'asse orizzontale",
        key=f"panels_across_{profile_widget_key}",
    )
    panels_height = st.number_input(
        tr("N° pannelli in altezza (verticale)"),
        min_value=1,
        value=selected_profile["panels_down"] if selected_profile else 3,
        step=1,
        help="Quanti pannelli impilati sull'asse verticale",
        key=f"panels_down_{profile_widget_key}",
    )

    native_enabled = st.checkbox(tr("Usa risoluzione nativa cabinet"), key=f"native_enabled_{profile_widget_key}")
    if native_enabled:
        native_x = st.number_input(tr("Pixel orizzontali cabinet"), min_value=1, value=max(1,round(panel_width_mm/pixel_pitch)), key=f"native_x_{profile_widget_key}")
        native_y = st.number_input(tr("Pixel verticali cabinet"), min_value=1, value=max(1,round(panel_height_mm/pixel_pitch)), key=f"native_y_{profile_widget_key}")

    with st.expander(tr("Dimensionamento da misure desiderate")):
        tw = st.number_input(tr("Larghezza desiderata (m)"), min_value=0.01, value=4.0, key="project_width")
        th = st.number_input(tr(tr("Altezza desiderata (m)")), min_value=0.01, value=2.25, key="project_height")
        mode = sizing_selector("project_mode")
        nx = cabinet_count(tw * 1000, panel_width_mm, mode)
        ny = cabinet_count(th * 1000, panel_height_mm, mode)
        st.write(f"Proposta: {nx} × {ny} cabinet")
        st.caption(f"Dimensioni: {nx * panel_width_mm / 1000:.3f} × {ny * panel_height_mm / 1000:.3f} m")
        def apply_sizing():
            st.session_state[f"panels_across_{profile_widget_key}"] = nx
            st.session_state[f"panels_down_{profile_widget_key}"] = ny
        st.button(tr("Applica dimensionamento"), on_click=apply_sizing, disabled=nx < 1 or ny < 1)
        if nx < 1 or ny < 1:
            st.warning(tr("Nessun cabinet intero rientra nelle misure."))

    if selected_profile:
        st.caption(
            f"Produttore: {selected_profile['manufacturer']} · "
            f"Progetto: {selected_profile['project']}"
        )

    with st.expander(tr("Aggiungi un profilo"), icon=":material/add:"):
        st.caption(
            tr("Vengono salvati layout, assorbimento massimo per pannello e schema di cablaggio.")
        )
        with st.form("save_panel_profile_form"):
            profile_name = st.text_input(tr("Nome del pannello"))
            profile_manufacturer = st.text_input("Produttore")
            profile_project = st.text_input(tr("Progetto associato"))
            save_profile = st.form_submit_button(
                "Aggiungi all'archivio", icon=":material/save:"
            )

        if save_profile:
            try:
                save_panel_profile(
                    {
                        "name": profile_name,
                        "manufacturer": profile_manufacturer,
                        "project": profile_project,
                        "panels_across": panels_base,
                        "panels_down": panels_height,
                        "width_mm": panel_width_mm,
                        "height_mm": panel_height_mm,
                        "pixel_pitch_mm": pixel_pitch,
                        "max_absorption_w": max_absorption_per_panel_w,
                        "wiring": st.session_state["wall_wiring_manual"],
                    }
                )
            except ValueError as error:
                st.error(str(error))
            else:
                st.session_state["panel_archive_notice"] = (
                    f"Profilo '{profile_name.strip()}' aggiunto."
                )
                st.rerun()

    if selected_profile:
        with st.expander(
            tr("Modifica o duplica il profilo selezionato"),
            icon=":material/edit:",
        ):
            with st.form(f"edit_panel_profile_{selected_profile_index}"):
                edit_name = st.text_input(
                    tr("Nome del pannello"),
                    value=selected_profile["name"],
                    key=f"edit_name_{selected_profile_index}",
                )
                edit_manufacturer = st.text_input(
                    "Produttore",
                    value=selected_profile["manufacturer"],
                    key=f"edit_manufacturer_{selected_profile_index}",
                )
                edit_project = st.text_input(
                    tr("Progetto associato"),
                    value=selected_profile["project"],
                    key=f"edit_project_{selected_profile_index}",
                )
                size_col1, size_col2 = st.columns(2)
                with size_col1:
                    edit_width = st.number_input(
                        tr("Larghezza (mm)"),
                        min_value=1,
                        value=int(selected_profile["width_mm"]),
                        step=10,
                        key=f"edit_width_{selected_profile_index}",
                    )
                with size_col2:
                    edit_height = st.number_input(
                        tr("Altezza (mm)"),
                        min_value=1,
                        value=int(selected_profile["height_mm"]),
                        step=10,
                        key=f"edit_height_{selected_profile_index}",
                    )

                power_col1, power_col2 = st.columns(2)
                with power_col1:
                    edit_pitch = st.number_input(
                        tr("Pixel pitch (mm)"),
                        min_value=0.1,
                        value=float(selected_profile["pixel_pitch_mm"]),
                        step=0.5,
                        key=f"edit_pitch_{selected_profile_index}",
                    )
                with power_col2:
                    edit_absorption = st.number_input(
                        tr("Assorbimento massimo (W)"),
                        min_value=1,
                        value=int(selected_profile["max_absorption_w"]),
                        step=10,
                        key=f"edit_absorption_{selected_profile_index}",
                    )
                layout_col1, layout_col2 = st.columns(2)
                with layout_col1:
                    edit_panels_across = st.number_input(
                        tr("Pannelli orizzontali"),
                        min_value=1,
                        value=selected_profile["panels_across"],
                        step=1,
                        key=f"edit_panels_across_{selected_profile_index}",
                    )
                with layout_col2:
                    edit_panels_down = st.number_input(
                        tr("Pannelli verticali"),
                        min_value=1,
                        value=selected_profile["panels_down"],
                        step=1,
                        key=f"edit_panels_down_{selected_profile_index}",
                    )
                update_profile = st.form_submit_button(
                    "Salva modifiche", icon=":material/save:"
                )

            if update_profile:
                try:
                    update_panel_profile(
                        selected_profile_index,
                        {
                            "name": edit_name,
                            "manufacturer": edit_manufacturer,
                            "project": edit_project,
                            "panels_across": edit_panels_across,
                            "panels_down": edit_panels_down,
                            "width_mm": edit_width,
                            "height_mm": edit_height,
                            "pixel_pitch_mm": edit_pitch,
                            "max_absorption_w": edit_absorption,
                            "wiring": selected_profile.get(
                                "wiring", empty_wiring_plan()
                            ),
                        },
                    )
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.session_state["panel_archive_notice"] = (
                        f"Profilo '{edit_name.strip()}' aggiornato."
                    )
                    st.rerun()

            st.caption(tr("La copia mantiene le specifiche del profilo selezionato."))
            with st.form(
                f"duplicate_panel_profile_{selected_profile_index}_{len(panel_archive)}"
            ):
                duplicate_name = st.text_input(
                    tr("Nome della copia"),
                    value=f"{selected_profile['name']} - copia {len(panel_archive) + 1}",
                    key=f"duplicate_name_{selected_profile_index}_{len(panel_archive)}",
                )
                duplicate_profile = st.form_submit_button(
                    "Duplica profilo", icon=":material/content_copy:"
                )

            if duplicate_profile:
                duplicated_data = dict(selected_profile)
                duplicated_data["name"] = duplicate_name
                try:
                    save_panel_profile(duplicated_data)
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.session_state["panel_archive_notice"] = (
                        f"Copia '{duplicate_name.strip()}' aggiunta all'archivio."
                    )
                    st.rerun()

    if "panel_archive_notice" in st.session_state:
        st.success(st.session_state.pop("panel_archive_notice"))

    if engineering_user.get("role") == "admin":
        st.download_button(
            tr("Scarica archivio JSON"),
            data=json.dumps(panel_archive, ensure_ascii=False, indent=2),
            file_name="panel_archive.json",
            mime="application/json",
            icon=":material/download:",
        )
        st.caption(
            tr("Su Streamlit Cloud, scarica e versiona il JSON aggiornato nel repository ") +
            "per conservare i profili anche dopo un nuovo deploy."
        )

    st.markdown("---")
    st.caption(f"Versione applicazione: v{APP_VERSION}")
    st.download_button(
        tr("Scarica manuale utente (PDF)"),
        data=build_user_manual(),
        file_name="manuale_utente_2.0.4.pdf",
        mime="application/pdf",
        icon=":material/menu_book:",
    )
    st.markdown(
        "[Davide Pedretti Biagioni - 2026](https://linktr.ee/davide.pedrettibiagioni)"
    )


# ── Calcoli ─────────────────────────────────────────────────────
w_px, h_px = (native_x, native_y) if native_enabled else calculate_panel_pixels(panel_width_mm, panel_height_mm, pixel_pitch)
panel_pixels_total = w_px * h_px
wall_width_mm = panels_base * panel_width_mm
wall_height_mm = panels_height * panel_height_mm
wall_width_m = wall_width_mm / 1000
wall_height_m = wall_height_mm / 1000
panel_count = panels_base * panels_height
total_width_px = w_px * panels_base
total_height_px = h_px * panels_height
total_pixels = panel_pixels_total * panel_count
total_max_absorption_w = (
    calculate_total_max_absorption(panel_count, max_absorption_per_panel_w)
    if max_absorption_per_panel_w > 0
    else None
)
recommendations = get_recommended_controller(total_width_px, total_height_px)

summary_data = {
    "Parametro": [
        "Risoluzione totale (L × A)",
        "Pixel totali LED",
        "Pannello pixel (L × A)",
        "Dimensione wall (m)",
        "Densità pixel/m²",
    ],
    "Valore": [
        f"{total_width_px} × {total_height_px}",
        f"{total_pixels:,}",
        f"{w_px} × {h_px}",
        f"{wall_width_m:.3f} × {wall_height_m:.3f}",
        f"{total_pixels / (wall_width_m * wall_height_m):,.0f}" if (wall_width_m * wall_height_m) > 0 else "N/A",
    ],
}

panel_power_label = (
    f"{max_absorption_per_panel_w:,} W"
    if max_absorption_per_panel_w > 0
    else "assorb. n.d."
)
panel_layout = build_panel_layout(
    panels_base,
    panels_height,
    panel_width_mm,
    panel_height_mm,
    w_px,
    h_px,
    max_absorption_per_panel_w or None,
)
panel_details = [
    {
        "Pannello": f"P{panel['row']},{panel['column']}",
        "Colonna (x)": panel["x_mm"],
        "Riga (y)": panel["y_mm"],
        "Pixel X": panel["width_px"],
        "Pixel Y": panel["height_px"],
        "Area pixel": panel["pixel_count"],
        "Assorbimento massimo (W)": panel["max_absorption_w"],
    }
    for panel in panel_layout
]

st.title(tr("LED wall calculator"), icon=":material/dashboard:")
st.caption(tr("Dimensionamento pannelli, hardware NovaStar e assorbimento elettrico."))
if selected_profile:
    st.caption(
        f"Profilo: {selected_profile['name']} · {selected_profile['manufacturer']} · "
        f"Progetto {selected_profile['project']}"
    )

product_code = matching_product(panel_width_mm, panel_height_mm, pixel_pitch, environment)
commercial_tab = None
list_tab = None
if pricing_admin(engineering_user):
    layout_tab, commercial_tab, list_tab = st.tabs([tr("project_title"), tr("Configurazione commerciale"), tr("Gestione listino")])
elif pricing_view(engineering_user):
    layout_tab, commercial_tab = st.tabs([tr("project_title"), tr("Configurazione commerciale")])
else:
    layout_tab = st.container()

if list_tab is not None:
    pricing_settings(engineering_user, product_code, list_tab, show_config=False)
if commercial_tab is not None:
    pricing_settings(engineering_user, product_code, commercial_tab, show_list=False)
    with commercial_tab:
        render_sale_price(engineering_user, panel_count, product_code)

with layout_tab:
    st.header(tr("project_title"), icon=":material/visibility:")
    st.caption(tr("Configura la matrice, poi rete e alimentazione. Il disegno è sopra le tre schede operative."))
    preview_col = st.container()
    with preview_col:
        st.subheader(tr("layout"))
        save_toolbar = st.container()
        save_panel = save_toolbar.popover("Salva", icon=":material/save:")
        save_section = save_panel.container()
        export_section = save_panel.container()
        canvas_section = preview_col.container(
            key="wall-layout-canvas",
        )
        layout_zoom = st.slider(tr("zoom"), 50, 200, 100, 10, key="project_layout_zoom")
        preview_legend_section = preview_col.container()
        layout_scale = min(1100 / (panels_base * panel_width_mm), 560 / (panels_height * panel_height_mm)) * layout_zoom / 100
        cell_width_px = panel_width_mm * layout_scale
        cell_height_px = panel_height_mm * layout_scale
    overview_tab, matrix_tab, network_tab, power_tab = st.tabs(
        [tr("overview"), tr("matrix"), tr("network"), tr("power")]
    )
    with overview_tab:
        st.caption(f"Ambiente: {environment} · Manutenzione: {maintenance}")
        with st.expander("Configurazione", expanded=True, icon=":material/tune:"):
            wall_cols = st.columns(4)
            wall_cols[0].metric("Pannelli", f"{panels_base} × {panels_height}")
            wall_cols[1].metric("Dimensioni", f"{wall_width_m:.2f} × {wall_height_m:.2f} m")
            wall_cols[2].metric("Risoluzione", f"{total_width_px} × {total_height_px} px")
            wall_cols[3].metric("Pixel totali", f"{total_pixels:,}")

        with st.expander(tr(tr("Specifiche pannello")), expanded=True, icon=":material/bar_chart:"):
            panel_cols = st.columns(4)
            panel_cols[0].metric("Dimensioni", f"{panel_width_mm} × {panel_height_mm} mm")
            panel_cols[1].metric("Pixel pitch", f"{pixel_pitch:g} mm")
            panel_cols[2].metric("Risoluzione pannello", f"{w_px} × {h_px} px")
            panel_cols[3].metric("Pixel per pannello", f"{panel_pixels_total:,}")

        with st.expander(tr("Assorbimento elettrico massimo"), expanded=True, icon=":material/analytics:"):
            if total_max_absorption_w is not None:
                power_cols = st.columns(3)
                power_cols[0].metric(
                    "Per pannello", f"{max_absorption_per_panel_w:,.0f} W"
                )
                power_cols[1].metric("Numero pannelli", f"{panel_count}")
                power_cols[2].metric(
                    "Totale stimato", f"{total_max_absorption_w:,.0f} W"
                )
                st.caption(
                    f"Equivalente a {total_max_absorption_w / 1000:,.2f} kW. "
                    "La stima non include controller, alimentatori o altri apparati."
                )
            else:
                st.info(tr("Inserisci l'assorbimento massimo per pannello nella barra laterale."))

        with st.expander(tr("Distanza di visione e geometria"), expanded=True):
            minimum, _ = viewing_distances(pixel_pitch)
            cols = st.columns(3)
            cols[0].metric("Superficie", f"{wall_width_m * wall_height_m:.2f} m²")
            cols[1].metric("Aspect ratio", f"{wall_width_m / wall_height_m:.3f}:1")
            cols[2].metric("Distanza minima", f"{minimum:.2f} m")
            st.caption(tr("Stime indicative, dipendenti da contenuto e osservatore."))
            weight = st.number_input(tr("Peso per cabinet (kg; 0 = non noto)"), min_value=0.0, value=0.0)
            if weight:
                st.metric(tr("Peso totale cabinet, esclusa struttura"), f"{weight * panel_count:.1f} kg")

        with st.expander(tr("Consumi e costi energetici"), expanded=True):
            fraction = st.slider(tr("Assorbimento medio stimato (% del massimo)"), 0, 100, 35, key="project_fraction")
            hours = st.number_input(tr("Ore al giorno"), min_value=0.0, max_value=24.0, value=12.0, key="project_hours")
            days = st.number_input(tr("Giorni all'anno"), min_value=0, max_value=366, value=365)
            tariff = st.number_input(tr("Tariffa energia (€/kWh)"), min_value=0.0, value=0.28, key="project_tariff")
            if total_max_absorption_w is not None:
                kwh, cost = annual_energy(total_max_absorption_w, fraction / 100, hours, days, tariff)
                cols = st.columns(2)
                cols[0].metric("Consumo annuale stimato", f"{kwh:,.1f} kWh")
                cols[1].metric("Costo annuale stimato", f"€ {cost:,.2f}")
            else:
                st.info(tr("Inserisci la potenza massima del cabinet."))
            st.caption(tr("Stima semplificata; esclusi standby, climatizzazione e apparati ausiliari."))

    matrix_controls = matrix_tab.container(border=True)
    network_controls = network_tab.container(border=True)
    power_controls = power_tab.container(border=True)
    matrix_section = matrix_controls.container()
    route_section = network_controls.container()
    network_points_section = network_controls.container()
    power_section = power_controls.container()
    power_points_section = power_controls.container()
    wiring_state_key = (
        "wall_wiring_manual"
        if selected_profile is None
        else f"wall_wiring_profile_{selected_profile_index}"
    )
    if wiring_state_key not in st.session_state:
        wiring_source = (
            None if selected_profile is None else selected_profile.get("wiring")
        )
        st.session_state[wiring_state_key] = validate_wiring_plan(wiring_source)
    wiring_plan = validate_wiring_plan(st.session_state[wiring_state_key])
    st.session_state[wiring_state_key] = wiring_plan
    interaction_mode_key = f"wiring_interaction_{profile_widget_key}"
    st.session_state.setdefault(interaction_mode_key, "view")
    if st.session_state[interaction_mode_key] in {
        "matrix_point",
        "select_power_entry",
        "add_power",
    }:
        st.session_state[interaction_mode_key] = "view"
    pending_entry_widget_key = f"wiring_pending_entry_widget_{profile_widget_key}"
    pending_entry_panels_key = f"wiring_pending_entry_panels_{profile_widget_key}"
    pending_entry_segment_key = f"wiring_pending_entry_segment_{profile_widget_key}"
    pending_entry_selection_key = f"wiring_pending_entry_selection_{profile_widget_key}"
    entry_notice_key = f"wiring_entry_notice_{profile_widget_key}"

    panel_ids = [str(panel["id"]) for panel in panel_layout]
    if not wiring_plan["network_segments"] and wiring_plan["panel_segments"]:
        legacy_groups = {}
        for panel_id, segment_id in wiring_plan["panel_segments"].items():
            if panel_id in panel_ids:
                legacy_groups.setdefault(segment_id, []).append(panel_id)
        wiring_plan["network_segments"] = []
        for segment_id, segment_panels in legacy_groups.items():
            ordered_panel_ids = order_network_panels(
                panel_layout,
                segment_panels,
                "horizontal_snake_up",
            )
            wiring_plan["network_segments"].append(
                {
                    "id": segment_id,
                    "preset": "horizontal_snake_up",
                    "entry_panel_id": ordered_panel_ids[0],
                    "panel_ids": ordered_panel_ids,
                }
            )

    def refresh_panel_segment_labels() -> None:
        labels_by_panel = {}
        for segment in wiring_plan["network_segments"]:
            for step, panel_id in enumerate(segment["panel_ids"], start=1):
                entry_note = " IN" if step == 1 else ""
                labels_by_panel.setdefault(panel_id, []).append(
                    f"{segment['id']} {step}/{len(segment['panel_ids'])}{entry_note}"
                )
        for panel_id in panel_ids:
            wiring_plan["panel_segments"].pop(panel_id, None)
        wiring_plan["panel_segments"].update(
            {
                panel_id: " · ".join(segment_labels)
                for panel_id, segment_labels in labels_by_panel.items()
            }
        )

    def arm_canvas_interaction(mode: str) -> None:
        st.session_state[interaction_mode_key] = mode

    def arm_entry_selection(
        entry_widget_key: str,
        segment_id: str,
        selected_panel_ids: list[str],
    ) -> None:
        st.session_state.pop(entry_notice_key, None)
        st.session_state[pending_entry_widget_key] = entry_widget_key
        st.session_state[pending_entry_segment_key] = segment_id
        st.session_state[pending_entry_panels_key] = selected_panel_ids
        st.session_state[interaction_mode_key] = "select_entry"

    matrix_ethernet_port_count = 0
    matrix_model_for_usage = wiring_plan["matrix_model"]
    port_assignments_for_usage = list(wiring_plan["port_assignments"])
    with matrix_section.expander(
        tr("Matrice MCTRL e porte Main/Backup"),
        icon=":material/settings_input_component:",
        expanded=True,
    ):
        st.caption(
            tr("Seleziona prima il modello: puoi assegnare solo le uscite presenti nella ") +
            "configurazione della matrice come M (Main/primaria) o B (backup)."
        )
        recommended_models = [controller["model"] for controller in recommendations]
        saved_model = wiring_plan["matrix_model"]
        matrix_options = list(recommended_models)
        if saved_model and saved_model not in matrix_options:
            matrix_options.insert(0, saved_model)
            st.warning(
                f"{saved_model} non è tra le matrici consigliate per la risoluzione corrente."
            )
        if matrix_options:
            default_model_index = (
                matrix_options.index(saved_model)
                if saved_model in matrix_options
                else 0
            )
            matrix_widget_key = f"wiring_matrix_model_{profile_widget_key}"
            if st.session_state.get(matrix_widget_key) not in matrix_options:
                st.session_state[matrix_widget_key] = matrix_options[
                    default_model_index
                ]
            matrix_model = st.selectbox(
                tr("Matrice MCTRL"),
                options=matrix_options,
                index=default_model_index,
                key=matrix_widget_key,
            )
            matrix_info = next(
                product
                for product in novastar_products
                if product["model"] == matrix_model
            )
            matrix_model_for_usage = matrix_model
            matrix_ethernet_port_count = matrix_info["ethernet_ports"]
            st.caption(
                f"Uscite disponibili: {matrix_info['ethernet_ports']} Ethernet, "
                f"{matrix_info['optical_ports']} ottiche."
            )
            port_descriptors = [
                (f"ETH {port}", "ethernet", port)
                for port in range(1, matrix_info["ethernet_ports"] + 1)
            ] + [
                (f"OPT {port}", "optical", port)
                for port in range(1, matrix_info["optical_ports"] + 1)
            ]
            if saved_model == matrix_model:
                existing_port_assignments = {
                    (
                        assignment.get("port_type", "ethernet"),
                        assignment["port"],
                    ): assignment
                    for assignment in wiring_plan["port_assignments"]
                }
            else:
                existing_port_assignments = {}

            network_segment_ids = [
                segment["id"] for segment in wiring_plan["network_segments"]
            ]
            if network_segment_ids:
                st.caption(
                    tr("Collega ogni uscita della matrice a un segmento: scegli prima ") +
                    "il ruolo M/B e poi il segmento S1, S2, S3…"
                )
                port_rows = []
                for port_label, port_type, port_number in port_descriptors:
                    assignment = existing_port_assignments.get(
                        (port_type, port_number), {}
                    )
                    segment_id = assignment.get("segment_id")
                    port_rows.append(
                        {
                            "Porta": port_label,
                            "Ruolo": assignment.get("role", "—"),
                            "Segmento": (
                                segment_id
                                if segment_id in network_segment_ids
                                else "—"
                            ),
                        }
                    )
                port_by_label = {
                    port_label: (port_type, port_number)
                    for port_label, port_type, port_number in port_descriptors
                }
                segment_signature = "_".join(network_segment_ids)
                port_table = st.data_editor(
                    pd.DataFrame(port_rows),
                    column_config={
                        "Porta": st.column_config.TextColumn(
                            "Porta matrice",
                            disabled=True,
                        ),
                        "Ruolo": st.column_config.SelectboxColumn(
                            "Servizio",
                            options=["—", "M", "B"],
                            help="M = Main/primaria; B = backup.",
                        ),
                        "Segmento": st.column_config.SelectboxColumn(
                            "Collegamento",
                            options=["—", *network_segment_ids],
                            help="Seleziona il segmento servito da questa porta.",
                        ),
                    },
                    num_rows="fixed",
                    hide_index=True,
                    key=(
                        f"wiring_port_table_{profile_widget_key}_"
                        f"{matrix_model}_{segment_signature}"
                    ),
                )
                port_assignments_for_usage = []
                incomplete_ports = []
                for row in port_table.to_dict("records"):
                    role = row["Ruolo"]
                    port_label = row["Porta"]
                    segment_id = row["Segmento"]
                    if role in {"M", "B"} and segment_id not in network_segment_ids:
                        incomplete_ports.append(port_label)
                    elif role in {"M", "B"}:
                        port_type, port_number = port_by_label[port_label]
                        port_assignments_for_usage.append(
                            {
                                "port_type": port_type,
                                "port": port_number,
                                "role": role,
                                "segment_id": segment_id,
                            }
                        )
                if st.button(
                    tr("Applica collegamenti porte"),
                    key=f"apply_matrix_ports_{profile_widget_key}",
                ):
                    if incomplete_ports:
                        st.error(
                            tr("Seleziona un segmento per le porte: ")
                            + ", ".join(incomplete_ports)
                        )
                    else:
                        wiring_plan["matrix_model"] = matrix_model
                        wiring_plan["port_assignments"] = port_assignments_for_usage
                        try:
                            wiring_plan = validate_wiring_plan(wiring_plan)
                        except ValueError as error:
                            st.error(str(error))
                        else:
                            st.session_state[wiring_state_key] = wiring_plan
                            st.success(
                                f"Collegate {len(port_assignments_for_usage)} porte al controller "
                                f"{matrix_model}."
                            )
            else:
                st.info(
                    tr("Crea prima un segmento di rete: potrai poi collegarlo ") +
                    "direttamente alle porte Ethernet della matrice."
                )
        else:
            st.warning(
                tr("Non ci sono matrici MCTRL consigliate per la risoluzione corrente.")
            )

    matrix_usage_section = matrix_section.container()

    with route_section.expander(
        tr("Punto d'ingresso e percorso rete"),
        icon=":material/hub:",
        expanded=True,
    ):
        entry_notice = st.session_state.get(entry_notice_key)
        if entry_notice:
            notice_kind, notice_text = entry_notice
            if notice_kind == "success":
                st.success(notice_text)
            else:
                st.warning(notice_text)
        st.caption(
            tr("Ogni segmento raggruppa i pannelli attraversati da una porta. ") +
            "Le porte M e B dello stesso segmento seguono la stessa sequenza."
        )
        existing_segments = wiring_plan["network_segments"]
        segment_options = ["Nuovo segmento", *[segment["id"] for segment in existing_segments]]
        selected_segment_widget_key = f"edit_network_segment_{profile_widget_key}"
        if st.session_state.get(selected_segment_widget_key) not in segment_options:
            st.session_state[selected_segment_widget_key] = "Nuovo segmento"
        selected_segment_option = st.selectbox(
            tr("Segmento da configurare"),
            options=segment_options,
            key=selected_segment_widget_key,
        )
        editing_segment = next(
            (
                segment
                for segment in existing_segments
                if segment["id"] == selected_segment_option
            ),
            None,
        )
        segment_id = (
            editing_segment["id"]
            if editing_segment
            else next_network_segment_id(existing_segments)
        )
        segment_widget_suffix = (
            f"edit_{selected_segment_option}"
            if editing_segment
            else f"new_{segment_id}"
        )
        st.caption(
            f"ID segmento: {segment_id}"
            if editing_segment
            else f"Nuovo segmento: {segment_id} (assegnato automaticamente)"
        )
        panels_used_by_other_segments = {
            panel_id
            for segment in existing_segments
            if not editing_segment or segment["id"] != editing_segment["id"]
            for panel_id in segment["panel_ids"]
        }
        available_panel_ids = [
            panel_id
            for panel_id in panel_ids
            if panel_id not in panels_used_by_other_segments
        ]
        if not available_panel_ids:
            st.info(tr("Tutti i pannelli del layout sono già assegnati ad altri segmenti."))
        selected_segment_panels = st.multiselect(
            tr("Pannelli e ordine del percorso"),
            options=available_panel_ids,
            default=(
                [
                    panel_id
                    for panel_id in editing_segment["panel_ids"]
                    if panel_id in panel_ids
                ]
                if editing_segment
                else []
            ),
            key=f"network_segment_panels_{profile_widget_key}_{segment_widget_suffix}",
            help="L'ordine di selezione definisce il percorso. Il pannello di ingresso viene portato all'inizio mantenendo la sequenza.",
        )
        preview_network_segments = [
            (
                {**segment, "panel_ids": list(selected_segment_panels)}
                if editing_segment and segment["id"] == editing_segment["id"]
                else segment
            )
            for segment in existing_segments
        ]
        if not editing_segment and selected_segment_panels:
            preview_network_segments.append(
                {
                    "id": segment_id,
                    "panel_ids": list(selected_segment_panels),
                }
            )
        if matrix_ethernet_port_count:
            ethernet_usage = calculate_ethernet_port_usage(
                panel_layout,
                preview_network_segments,
                port_assignments_for_usage,
                matrix_ethernet_port_count,
            )
            with matrix_usage_section:
                st.subheader(tr("Utilizzo porte Ethernet"))
                st.caption(
                    f"Capacità di riferimento: {ETHERNET_PORT_PIXEL_CAPACITY:,} pixel per porta. "
                    "Il carico si aggiorna mentre selezioni i pannelli."
                )
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Uscita": f"ETH {usage['port']}",
                                "Collegamento": (
                                    f"{usage['segment_id']} · {usage['role']}"
                                    if usage["segment_id"]
                                    else "—"
                                ),
                                "Pixel": f"{usage['pixel_count']:,}",
                                "Residui": f"{usage['remaining_pixels']:,}",
                                "Utilizzo": f"{usage['utilization_percent']:.1f}%",
                            }
                            for usage in ethernet_usage
                        ]
                    ),
                    width="stretch",
                    hide_index=True,
                )
                over_capacity = [
                    usage
                    for usage in ethernet_usage
                    if usage["pixel_count"] > ETHERNET_PORT_PIXEL_CAPACITY
                ]
                if over_capacity:
                    port_warnings = "; ".join(
                        f"ETH {usage['port']}: {usage['pixel_count']:,} px "
                        f"({usage['utilization_percent']:.1f}%)"
                        for usage in over_capacity
                    )
                    st.warning(
                        tr("Capacità di 650.000 pixel superata: ") + port_warnings
                    )
        selected_preset = st.selectbox(
            tr("Template cablaggio rete"), options=list(NETWORK_ROUTE_PRESETS),
            index=list(NETWORK_ROUTE_PRESETS).index(editing_segment["preset"] if editing_segment else "manual"),
            format_func=lambda p: NETWORK_ROUTE_PRESETS[p]["label"],
            key=f"network_preset_{profile_widget_key}_{segment_widget_suffix}",
        )
        entry_panel_widget_key = (
            f"network_segment_entry_{profile_widget_key}_{segment_widget_suffix}"
        )
        if selected_segment_panels:
            default_order = list(selected_segment_panels)
            saved_entry_panel = (
                editing_segment.get("entry_panel_id")
                if editing_segment
                else default_order[0]
            )
            if saved_entry_panel not in selected_segment_panels:
                saved_entry_panel = default_order[0]
            if (
                st.session_state.get(pending_entry_widget_key)
                == entry_panel_widget_key
                and st.session_state.get(pending_entry_selection_key)
                in selected_segment_panels
            ):
                st.session_state[entry_panel_widget_key] = st.session_state[
                    pending_entry_selection_key
                ]
                st.session_state.pop(pending_entry_widget_key, None)
                st.session_state.pop(pending_entry_panels_key, None)
                st.session_state.pop(pending_entry_segment_key, None)
                st.session_state.pop(pending_entry_selection_key, None)
            if st.session_state.get(entry_panel_widget_key) not in selected_segment_panels:
                st.session_state[entry_panel_widget_key] = saved_entry_panel
            entry_panel_id = st.selectbox(
                tr("Pannello di ingresso"),
                options=selected_segment_panels,
                key=entry_panel_widget_key,
                help="Selezionalo qui o usa il pulsante per indicarlo direttamente sul layout.",
            )
            st.button(
                tr("Scegli ingresso cliccando sul layout"),
                icon=":material/ads_click:",
                disabled=not selected_segment_panels,
                on_click=arm_entry_selection,
                args=(
                    entry_panel_widget_key,
                    segment_id,
                    list(selected_segment_panels),
                ),
                key=f"select_entry_panel_{profile_widget_key}_{segment_widget_suffix}",
            )
            if (
                st.session_state[interaction_mode_key] == "select_entry"
                and st.session_state.get(pending_entry_segment_key)
                == segment_id
            ):
                st.info(
                    tr("Clicca un pannello appartenente a questo segmento nel layout a sinistra.")
                )
        else:
            entry_panel_id = None
            st.info(tr("Seleziona prima i pannelli del segmento."))
        if st.button(
            tr("Salva percorso rete"),
            key=f"save_network_segment_{profile_widget_key}",
            disabled=(
                not segment_id
                or not selected_segment_panels
                or entry_panel_id is None
            ),
        ):
            try:
                ordered_panel_ids = order_network_panels(
                    panel_layout, selected_segment_panels, selected_preset, entry_panel_id
                )
            except ValueError as error:
                st.error(str(error))
            else:
                remaining_segments = (
                    [
                        segment
                        for segment in wiring_plan["network_segments"]
                        if segment["id"] != editing_segment["id"]
                    ]
                    if editing_segment
                    else list(wiring_plan["network_segments"])
                )
                if any(
                    segment["id"].casefold() == segment_id.casefold()
                    for segment in remaining_segments
                ):
                    st.error(f"Il segmento '{segment_id}' esiste già.")
                else:
                    wiring_plan["network_segments"] = [
                        *remaining_segments,
                        {
                            "id": segment_id,
                            "preset": selected_preset,
                            "entry_panel_id": entry_panel_id,
                            "panel_ids": ordered_panel_ids,
                        },
                    ]
                    refresh_panel_segment_labels()
                    st.session_state[wiring_state_key] = validate_wiring_plan(
                        wiring_plan
                    )
                    st.rerun()

        if wiring_plan["network_segments"]:
            port_summary = {}
            for assignment in wiring_plan["port_assignments"]:
                port_summary.setdefault(assignment["segment_id"], []).append(
                    f"{assignment['role']} · "
                    f"{'ETH' if assignment.get('port_type', 'ethernet') == 'ethernet' else 'OPT'} "
                    f"{assignment['port']}"
                )
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Segmento": segment["id"],
                            "Ingresso": segment["entry_panel_id"],
                            "Ordine pannelli": " → ".join(segment["panel_ids"]),
                            "Porte": " / ".join(
                                port_summary.get(segment["id"], ["Da configurare"])
                            ),
                        }
                        for segment in wiring_plan["network_segments"]
                    ]
                ),
                width="stretch",
                hide_index=True,
            )
            segment_to_remove_field, segment_to_remove_action = st.columns([3, 2], vertical_alignment="bottom")
            segment_to_remove = segment_to_remove_field.selectbox(
                tr("Segmento da eliminare"),
                options=[segment["id"] for segment in wiring_plan["network_segments"]],
                key=f"remove_network_segment_select_{profile_widget_key}",
            )
            if segment_to_remove_action.button(
                tr("Elimina segmento"),
                width="stretch",
                key=f"remove_network_segment_{profile_widget_key}",
            ):
                wiring_plan["network_segments"] = [
                    segment
                    for segment in wiring_plan["network_segments"]
                    if segment["id"] != segment_to_remove
                ]
                wiring_plan["port_assignments"] = [
                    assignment
                    for assignment in wiring_plan["port_assignments"]
                    if assignment["segment_id"] != segment_to_remove
                ]
                refresh_panel_segment_labels()
                st.session_state[wiring_state_key] = wiring_plan
                st.rerun()
        else:
            st.caption(tr("Nessun segmento di rete configurato."))

    network_segments_for_canvas = [
        segment
        for segment in wiring_plan["network_segments"]
        if not editing_segment or segment["id"] != editing_segment["id"]
    ]
    if selected_segment_panels and entry_panel_id:
        network_segments_for_canvas.append(
            {
                "id": segment_id,
                "preset": selected_preset,
                "entry_panel_id": entry_panel_id,
                "panel_ids": order_network_panels(
                    panel_layout, selected_segment_panels, selected_preset, entry_panel_id
                ),
            }
        )

    network_action_key = f"wiring_network_action_{profile_widget_key}"
    network_action = network_points_section.selectbox(
        tr("Punti di rete"),
        options=["view", "add_network"],
        format_func=lambda value: (
            "Esplora rete" if value == "view" else "Aggiungi punto rete sul layout"
        ),
        key=network_action_key,
    )
    if network_action == "add_network":
        network_points_section.info(
            tr("Clicca sul layout a sinistra per posizionare un punto rete.")
        )

    existing_power_points = [
        point for point in wiring_plan["points"] if point["kind"] == "power"
    ]
    occupied_source_panels = {
        panel_id
        for point in existing_power_points
        if (panel_id := find_panel_at(panel_layout, point["x"], point["y"]))
        is not None
    }
    available_source_panels = [
        panel_id for panel_id in panel_ids if panel_id not in occupied_source_panels
    ]
    power_section.markdown(tr("**1. Selezione ingresso**"))
    power_section.caption(tr("Scegli il cabinet su cui arriva l’alimentazione e crea il punto di ingresso, oppure usa un ingresso già presente."))
    if available_source_panels:
        source_panel_widget_key = f"power_source_panel_{profile_widget_key}"
        if st.session_state.get(source_panel_widget_key) not in available_source_panels:
            st.session_state[source_panel_widget_key] = available_source_panels[0]
        source_field, source_action = power_section.columns([3, 2], vertical_alignment="bottom")
        source_panel_id = source_field.selectbox(
            tr("Cabinet di ingresso"),
            options=available_source_panels,
            key=source_panel_widget_key,
        )
        if source_action.button(
            tr("Crea ingresso di alimentazione"),
            width="stretch",
            key=f"add_power_source_{profile_widget_key}",
        ):
            source_panel = next(
                panel for panel in panel_layout if str(panel["id"]) == source_panel_id
            )
            existing_ids = {point["id"] for point in wiring_plan["points"]}
            suffix = 1
            point_id = f"AC-{suffix}"
            while point_id in existing_ids:
                suffix += 1
                point_id = f"AC-{suffix}"
            wiring_plan["points"].append(
                {
                    "id": point_id,
                    "kind": "power",
                    "x": (source_panel["column"] - 0.5) / panels_base,
                    "y": (source_panel["row"] - 0.5) / panels_height,
                }
            )
            st.session_state[wiring_state_key] = validate_wiring_plan(wiring_plan)
            st.rerun()
    else:
        power_section.caption(
            tr("Tutti i pannelli hanno già un punto sorgente di corrente.")
        )

    with power_section.expander(
        tr("Configurazione circuito"),
        icon=":material/electrical_services:",
        expanded=True,
    ):
        existing_power_segments = wiring_plan["power_segments"]
        power_segment_options = [
            "Nuovo segmento",
            *[segment["id"] for segment in existing_power_segments],
        ]
        selected_power_segment_key = (
            f"edit_power_segment_{profile_widget_key}"
        )
        if (
            st.session_state.get(selected_power_segment_key)
            not in power_segment_options
        ):
            st.session_state[selected_power_segment_key] = "Nuovo segmento"
        selected_power_segment = st.selectbox(
            tr("Segmento elettrico da configurare"),
            options=power_segment_options,
            key=selected_power_segment_key,
        )
        editing_power_segment = next(
            (
                segment
                for segment in existing_power_segments
                if segment["id"] == selected_power_segment
            ),
            None,
        )
        power_segment_id = (
            editing_power_segment["id"]
            if editing_power_segment
            else next_power_segment_id(existing_power_segments)
        )
        power_widget_suffix = (
            f"edit_{selected_power_segment}"
            if editing_power_segment
            else f"new_{power_segment_id}"
        )
        st.caption(
            f"ID segmento: {power_segment_id}"
            if editing_power_segment
            else f"Nuovo segmento: {power_segment_id} (assegnato automaticamente)"
        )

        source_point_ids = [
            point["id"]
            for point in wiring_plan["points"]
            if point["kind"] == "power"
        ]
        source_point_id = None
        if source_point_ids:
            source_point_widget_key = (
                f"power_segment_source_{profile_widget_key}_{power_widget_suffix}"
            )
            saved_source_point = (
                editing_power_segment.get("source_point_id")
                if editing_power_segment
                else source_point_ids[0]
            )
            if st.session_state.get(source_point_widget_key) not in source_point_ids:
                st.session_state[source_point_widget_key] = (
                    saved_source_point
                    if saved_source_point in source_point_ids
                    else source_point_ids[0]
                )
            source_point_id = st.selectbox(
                tr("Ingresso di alimentazione"),
                options=source_point_ids,
                key=source_point_widget_key,
            )
        else:
            st.info(tr("Aggiungi un punto di corrente sul layout da usare come sorgente."))

        panels_used_by_other_power_segments = {
            panel_id
            for segment in existing_power_segments
            if (
                not editing_power_segment
                or segment["id"] != editing_power_segment["id"]
            )
            for panel_id in segment["panel_ids"]
        }
        available_power_panel_ids = [
            panel_id
            for panel_id in panel_ids
            if panel_id not in panels_used_by_other_power_segments
        ]
        if not available_power_panel_ids:
            st.info(
                tr("Tutti i pannelli del layout sono già assegnati ad altri segmenti elettrici.")
            )
        source_point = next((point for point in wiring_plan["points"] if point["id"] == source_point_id), None)
        source_cabinet = find_panel_at(panel_layout, source_point["x"], source_point["y"]) if source_point else None
        entry_options = available_power_panel_ids
        power_entry_widget_key = f"power_segment_entry_{profile_widget_key}_{power_widget_suffix}"
        power_entry_panel_id = None
        if entry_options and source_point_id:
            preferred_entry = editing_power_segment.get("entry_panel_id") if editing_power_segment else source_cabinet
            if st.session_state.get(power_entry_widget_key) not in entry_options:
                st.session_state[power_entry_widget_key] = preferred_entry if preferred_entry in entry_options else entry_options[0]
            power_entry_panel_id = st.selectbox(tr("Primo cabinet del circuito"), entry_options, key=power_entry_widget_key)
        st.markdown(tr("**2. Selezione cabinet**"))
        st.caption(tr("Seleziona gli altri cabinet nell’ordine in cui devono essere alimentati. Il primo cabinet viene incluso automaticamente."))
        other_options = [pid for pid in available_power_panel_ids if pid != power_entry_panel_id]
        other_key = f"power_other_panels_{profile_widget_key}_{power_widget_suffix}"
        if other_key in st.session_state:
            st.session_state[other_key] = [pid for pid in st.session_state[other_key] if pid in other_options]
        other_panels = st.multiselect(
            tr("Cabinet successivi"), other_options,
            default=[pid for pid in editing_power_segment["panel_ids"] if pid in other_options] if editing_power_segment else [],
            key=other_key, disabled=power_entry_panel_id is None,
        )
        selected_power_panels = [power_entry_panel_id, *other_panels] if power_entry_panel_id else []
        preset_field, circuit_action = st.columns([3, 2], vertical_alignment="bottom")
        selected_power_preset = preset_field.selectbox(
            tr("Template cablaggio potenza"), options=list(NETWORK_ROUTE_PRESETS),
            index=list(NETWORK_ROUTE_PRESETS).index(editing_power_segment["preset"] if editing_power_segment else "manual"),
            format_func=lambda p: NETWORK_ROUTE_PRESETS[p]["label"],
            key=f"power_preset_{profile_widget_key}_{power_widget_suffix}",
        )
        st.markdown(tr("**3. Verifica e salva**"))
        if selected_power_panels:
            st.write(" → ".join(order_network_panels(panel_layout, selected_power_panels, selected_power_preset, power_entry_panel_id)))
            st.metric(tr("Cabinet nel circuito"), len(selected_power_panels))
            if max_absorption_per_panel_w:
                st.metric(tr("Potenza massima circuito"), f"{len(selected_power_panels)*max_absorption_per_panel_w:,.0f} W")

        if circuit_action.button(
            tr("Salva segmento di alimentazione"),
            width="stretch",
            key=f"save_power_segment_{profile_widget_key}",
            disabled=(
                not source_point_id
                or not selected_power_panels
                or power_entry_panel_id is None
            ),
        ):
            try:
                ordered_power_panel_ids = order_network_panels(
                    panel_layout, selected_power_panels, selected_power_preset, power_entry_panel_id
                )
            except ValueError as error:
                st.error(str(error))
            else:
                remaining_power_segments = (
                    [
                        segment
                        for segment in existing_power_segments
                        if segment["id"] != editing_power_segment["id"]
                    ]
                    if editing_power_segment
                    else list(existing_power_segments)
                )
                if any(
                    segment["id"].casefold() == power_segment_id.casefold()
                    for segment in remaining_power_segments
                ):
                    st.error(
                        f"Il segmento elettrico '{power_segment_id}' esiste già."
                    )
                else:
                    wiring_plan["power_segments"] = [
                        *remaining_power_segments,
                        {
                            "id": power_segment_id,
                            "source_point_id": source_point_id,
                            "preset": selected_power_preset,
                            "entry_panel_id": power_entry_panel_id,
                            "panel_ids": ordered_power_panel_ids,
                        },
                    ]
                    try:
                        validated_power_plan = validate_wiring_plan(wiring_plan)
                    except ValueError as error:
                        st.error(str(error))
                    else:
                        st.session_state[wiring_state_key] = validated_power_plan
                        st.rerun()

        if existing_power_segments:
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Segmento": segment["id"],
                            "Sorgente": segment["source_point_id"],
                            "Ingresso": segment["entry_panel_id"],
                            "Ordine pannelli": " → ".join(segment["panel_ids"]),
                        }
                        for segment in existing_power_segments
                    ]
                ),
                width="stretch",
                hide_index=True,
            )
            power_segment_to_remove_field, power_segment_to_remove_action = st.columns([3, 2], vertical_alignment="bottom")
            power_segment_to_remove = power_segment_to_remove_field.selectbox(
                tr("Segmento elettrico da eliminare"),
                options=[segment["id"] for segment in existing_power_segments],
                key=f"remove_power_segment_select_{profile_widget_key}",
            )
            if power_segment_to_remove_action.button(
                tr("Elimina segmento elettrico"),
                width="stretch",
                key=f"remove_power_segment_{profile_widget_key}",
            ):
                wiring_plan["power_segments"] = [
                    segment
                    for segment in existing_power_segments
                    if segment["id"] != power_segment_to_remove
                ]
                st.session_state[wiring_state_key] = validate_wiring_plan(
                    wiring_plan
                )
                st.rerun()
        else:
            st.caption(tr("Nessun segmento di alimentazione configurato."))

    power_segments_for_canvas = [
        segment
        for segment in wiring_plan["power_segments"]
        if (
            not editing_power_segment
            or segment["id"] != editing_power_segment["id"]
        )
    ]
    if source_point_id and selected_power_panels and power_entry_panel_id:
        power_segments_for_canvas.append(
            {
                "id": power_segment_id,
                "source_point_id": source_point_id,
                "preset": selected_power_preset,
                "entry_panel_id": power_entry_panel_id,
                "panel_ids": order_network_panels(
                    panel_layout, selected_power_panels, selected_power_preset, power_entry_panel_id
                ),
            }
        )

    for points_section, point_kind, label in (
        (network_points_section, "network", "rete"),
        (power_points_section, "power", "corrente"),
    ):
        with points_section.expander(
            f"Gestisci punti e percorsi {label}",
            icon=":material/edit:",
        ):
            active_points = [
                point
                for point in wiring_plan["points"]
                if point["kind"] == point_kind
            ]
            if active_points:
                point_options = [point["id"] for point in active_points]
                remove_point_key = (
                    f"wiring_remove_point_{profile_widget_key}_{point_kind}"
                )
                if st.session_state.get(remove_point_key) not in point_options:
                    st.session_state[remove_point_key] = point_options[0]
                point_id_to_remove_field, point_id_to_remove_action = st.columns([3, 2], vertical_alignment="bottom")
                point_id_to_remove = point_id_to_remove_field.selectbox(
                    tr("Punto da rimuovere"),
                    options=point_options,
                    key=remove_point_key,
                )
                if point_id_to_remove_action.button(
                    tr("Rimuovi punto"),
                    width="stretch",
                    key=f"remove_point_{profile_widget_key}_{point_kind}",
                ):
                    dependent_routes = [
                        route["id"]
                        for route in wiring_plan["routes"]
                        if (
                            route["kind"] == point_kind
                            and point_id_to_remove
                            in (route["start_point_id"], route["end_point_id"])
                        )
                    ]
                    dependent_power_segments = [
                        segment["id"]
                        for segment in wiring_plan["power_segments"]
                        if segment["source_point_id"] == point_id_to_remove
                    ]
                    dependencies = [*dependent_routes, *dependent_power_segments]
                    if dependencies:
                        st.error(
                            tr("Rimuovi prima i collegamenti che usano il punto: ")
                            + ", ".join(dependencies)
                        )
                    else:
                        wiring_plan["points"] = [
                            point
                            for point in wiring_plan["points"]
                            if point["id"] != point_id_to_remove
                        ]
                        st.session_state[wiring_state_key] = wiring_plan
            else:
                st.caption(f"Nessun punto di {label} inserito.")

            active_routes = [
                route
                for route in wiring_plan["routes"]
                if route["kind"] == point_kind
            ]
            if active_routes:
                route_options = [route["id"] for route in active_routes]
                remove_route_key = (
                    f"wiring_remove_route_{profile_widget_key}_{point_kind}"
                )
                if st.session_state.get(remove_route_key) not in route_options:
                    st.session_state[remove_route_key] = route_options[0]
                route_id_to_remove_field, route_id_to_remove_action = st.columns([3, 2], vertical_alignment="bottom")
                route_id_to_remove = route_id_to_remove_field.selectbox(
                    tr("Percorso da rimuovere"),
                    options=route_options,
                    key=remove_route_key,
                )
                if route_id_to_remove_action.button(
                    tr("Rimuovi percorso"),
                    width="stretch",
                    key=f"remove_route_{profile_widget_key}_{point_kind}",
                ):
                    wiring_plan["routes"] = [
                        route
                        for route in wiring_plan["routes"]
                        if not (
                            route["kind"] == point_kind
                            and route["id"] == route_id_to_remove
                        )
                    ]
                    st.session_state[wiring_state_key] = wiring_plan
            else:
                st.caption(tr("Nessun percorso cavo inserito."))

    panel_by_id = {str(panel["id"]): panel for panel in panel_layout}
    point_by_id = {point["id"]: point for point in wiring_plan["points"]}
    panel_segment_details = {}
    network_panel_segment_details = {}
    power_panel_segment_details = {}
    network_paths = []
    power_paths = []
    for segment in network_segments_for_canvas:
        visible_panel_ids = [
            panel_id
            for panel_id in segment["panel_ids"]
            if panel_id in panel_by_id
        ]
        for step, panel_id in enumerate(visible_panel_ids, start=1):
            entry_note = " IN" if panel_id == segment["entry_panel_id"] else ""
            segment_label = (
                f"{segment['id']} {step}/{len(visible_panel_ids)}{entry_note}"
            )
            panel_segment_details.setdefault(panel_id, []).append(segment_label)
            network_panel_segment_details.setdefault(panel_id, []).append(
                segment_label
            )
        segment_ports = [
            assignment
            for assignment in wiring_plan["port_assignments"]
            if assignment["segment_id"] == segment["id"]
        ]
        if not visible_panel_ids:
            continue
        path_points = panel_center_path(panel_layout, visible_panel_ids)
        path_assignments = segment_ports or [{"role": "M", "port_label": ""}]
        for assignment in path_assignments:
            port = assignment.get("port")
            port_label = ""
            if port is not None:
                port_type_label = (
                    "ETH"
                    if assignment.get("port_type", "ethernet") == "ethernet"
                    else "OPT"
                )
                port_label = f"{port_type_label} {port}"
            network_paths.append(
                {
                    "segment_id": segment["id"],
                    "role": assignment["role"],
                    "port": port,
                    "port_label": port_label,
                    "points": path_points,
                }
            )

    for segment in power_segments_for_canvas:
        visible_panel_ids = [
            panel_id
            for panel_id in segment["panel_ids"]
            if panel_id in panel_by_id
        ]
        for step, panel_id in enumerate(visible_panel_ids, start=1):
            entry_note = " IN" if panel_id == segment["entry_panel_id"] else ""
            segment_label = (
                f"{segment['id']} {step}/{len(visible_panel_ids)}{entry_note}"
            )
            panel_segment_details.setdefault(panel_id, []).append(segment_label)
            power_panel_segment_details.setdefault(panel_id, []).append(
                segment_label
            )
        source_point = point_by_id[segment["source_point_id"]]
        if not visible_panel_ids:
            continue
        path_points = power_segment_path(
            panel_layout,
            visible_panel_ids,
            source_point,
        )
        power_paths.append(
            {
                "segment_id": segment["id"],
                "source_point_id": segment["source_point_id"],
                "points": path_points,
            }
        )

    canvas_mode = st.session_state[interaction_mode_key]
    if canvas_mode == "view" and network_action == "add_network":
        canvas_mode = "add_network"
    canvas_data = {
        "aria_label": (
            f"Schema LED wall di {panels_base} colonne e {panels_height} righe"
        ),
        "wall_width_mm": int(panels_base * panel_width_mm),
        "wall_height_mm": int(panels_height * panel_height_mm),
        "panel_width_mm": int(panel_width_mm),
        "panel_height_mm": int(panel_height_mm),
        "display_width_px": int(panels_base * cell_width_px),
        "display_height_px": int(panels_height * cell_height_px),
        "panels": panel_layout,
        "points": wiring_plan["points"],
        "routes": wiring_plan["routes"],
        "panel_segments": wiring_plan["panel_segments"],
        "panel_segment_details": {
            panel_id: " · ".join(segment_details)
            for panel_id, segment_details in panel_segment_details.items()
        },
        "network_panel_segment_details": {
            panel_id: " · ".join(segment_details)
            for panel_id, segment_details in network_panel_segment_details.items()
        },
        "power_panel_segment_details": {
            panel_id: " · ".join(segment_details)
            for panel_id, segment_details in power_panel_segment_details.items()
        },
        "network_segments": network_segments_for_canvas,
        "network_paths": network_paths,
        "power_segments": power_segments_for_canvas,
        "power_paths": power_paths,
        "port_assignments": wiring_plan["port_assignments"],
        "matrix_model": wiring_plan["matrix_model"],
        "project_summary": [
            {
                "title": "Configurazione",
                "lines": [
                    f"Pannelli: {panels_base} x {panels_height}",
                    f"Dimensioni wall: {wall_width_mm} x {wall_height_mm} mm",
                    f"Dimensioni wall: {wall_width_m:.2f} x {wall_height_m:.2f} m",
                    f"Risoluzione totale: {total_width_px} x {total_height_px} px",
                    f"Pixel totali: {total_pixels:,}",
                ],
            },
            {
                "title": "Specifiche pannello",
                "lines": [
                    f"Dimensioni: {panel_width_mm} x {panel_height_mm} mm",
                    f"Pixel pitch: {pixel_pitch:g} mm",
                    f"Risoluzione: {w_px} x {h_px} px",
                    f"Pixel per pannello: {panel_pixels_total:,}",
                ],
            },
            {
                "title": "Assorbimento massimo",
                "lines": [
                    (
                        f"Per pannello: {max_absorption_per_panel_w:,.0f} W"
                        if total_max_absorption_w is not None
                        else "Per pannello: n.d."
                    ),
                    f"Numero pannelli: {panel_count}",
                    (
                        f"Totale stimato: {total_max_absorption_w:,.0f} W"
                        if total_max_absorption_w is not None
                        else "Totale stimato: n.d."
                    ),
                    (
                        f"Potenza: {total_max_absorption_w / 1000:,.2f} kW"
                        if total_max_absorption_w is not None
                        else "Potenza: n.d."
                    ),
                ],
            },
        ],
        "mode": canvas_mode,
    }
    with canvas_section:
        canvas_result = render_wiring_canvas(
            canvas_data,
            key=f"wiring_canvas_{profile_widget_key}",
        )
    if canvas_result.canvas_click is not None:
        click = canvas_result.canvas_click
        interaction_mode = canvas_mode
        if interaction_mode == "select_entry":
            panel_id = find_panel_at(panel_layout, click["x"], click["y"])
            allowed_panel_ids = st.session_state.get(pending_entry_panels_key, [])
            if panel_id is None:
                st.session_state[entry_notice_key] = (
                    "warning",
                    "Il punto selezionato non corrisponde a un pannello. Riprova.",
                )
            elif panel_id not in allowed_panel_ids:
                st.session_state[entry_notice_key] = (
                    "warning",
                    f"Il pannello {panel_id} non appartiene al segmento selezionato.",
                )
            else:
                st.session_state[pending_entry_selection_key] = panel_id
                st.session_state[entry_notice_key] = (
                    "success",
                    f"Pannello d'ingresso selezionato: {panel_id}.",
                )
                st.session_state[interaction_mode_key] = "view"
            st.rerun()
        elif interaction_mode == "add_network":
            kind = "network"
            prefix = "NET"
            existing_ids = {point["id"] for point in wiring_plan["points"]}
            suffix = 1
            point_id = f"{prefix}-{suffix}"
            while point_id in existing_ids:
                suffix += 1
                point_id = f"{prefix}-{suffix}"
            wiring_plan["points"].append(
                {
                    "id": point_id,
                    "kind": kind,
                    "x": click["x"],
                    "y": click["y"],
                }
            )
        st.session_state[wiring_state_key] = validate_wiring_plan(wiring_plan)
        st.rerun()

    with preview_legend_section:
        st.caption(
            tr("Corrente: rosso · Rete: azzurro (Main continua, Backup tratteggiata). ") +
            "IN indica il pannello d'ingresso del segmento."
        )

    with export_section:
        st.subheader(tr("Salva progetto anonimo"))
        if engineering_user["pdf"]:
            st.download_button(
                tr("Scarica PDF (layout e schemi)"),
                data=build_project_pdf(canvas_data, title=f"Schema LED wall - {environment} - {maintenance}"),
                file_name=pdf_filename("schema-led-wall"),
                mime="application/pdf",
                icon=":material/picture_as_pdf:",
                key=f"download_project_pdf_{profile_widget_key}",
                on_click=lambda: log.info(tr("pdf download user=%s"), engineering_user["username"]),
            )
        else:
            st.info(tr("Download PDF riservato agli utenti con permesso di esportazione."))

    if commercial_tab is not None:
        with commercial_tab:
            st.subheader(tr("Salva preventivo"))
            customer = st.text_input(tr("Ragione sociale (facoltativa)"), key="quote_customer")
            customer_details = {}
            with st.expander(tr("Dati cliente e installazione (facoltativi)")):
                fields = (
                    ("address", "Indirizzo sede legale"), ("city", "CAP, città e provincia"),
                    ("country", "Paese"), ("vat", "Partita IVA"),
                    ("tax_code", "Codice fiscale"), ("contact", "Referente cliente"),
                    ("email", "Email"), ("phone", "Telefono"),
                    ("pec", "PEC"), ("sdi", "Codice SDI"),
                )
                for i in range(0, len(fields), 2):
                    cols = st.columns(2)
                    for col, (field, label) in zip(cols, fields[i:i+2]):
                        customer_details[field] = col.text_input(tr(label), key="quote_customer_" + field).strip()
                customer_details["installation_address"] = st.text_area(tr("Indirizzo di installazione LED"), key="quote_installation_address").strip()

            from datetime import datetime, timedelta
            from zoneinfo import ZoneInfo
            meta = st.columns(3)
            offer_date = meta[0].date_input(tr("Data offerta"), value=datetime.now(ZoneInfo("Europe/Rome")).date(), key="quote_date")
            validity = meta[1].number_input(tr("Validità (giorni solari)"), min_value=1, value=15, step=1, key="quote_validity")
            salesperson = meta[2].text_input(tr("Nome commerciale"), value=engineering_user["username"], key="quote_salesperson")
            st.caption(f"{tr('Scadenza')}: {(offer_date + timedelta(days=validity)):%d/%m/%Y}")
            payment = st.text_input(tr("Condizioni di pagamento"), value=tr("Da definire"), key="quote_payment")
            services = []
            with st.expander(tr("Servizi accessori")):
                for service_id, label in (
                    ("structure", "Struttura di sostegno"),
                    ("dismantling", "Smontaggio"),
                    ("support", "Assistenza tecnica"),
                    ("power", "Fornitura elettrica in prossimità dello schermo"),
                    ("site", "Costi di cantiere"),
                    ("permits", "Permessi e autorizzazioni"),
                    ("transport", "Trasporto"),
                    ("commissioning", "Collaudo"),
                    ("training", "Formazione"),
                    ("maintenance", "Servizi di manutenzione"),
                ):
                    cols = st.columns([3, 2, 2], vertical_alignment="center")
                    cols[0].write(tr(label))
                    customer_supply = service_id in ("structure", "power")
                    options = ["Escluso", "Incluso", "Fornita dal cliente" if customer_supply else "Opzionale"]
                    status_key = "quote_service_status_" + service_id
                    if st.session_state.get(status_key, "Escluso") not in options:
                        st.session_state[status_key] = "Escluso"
                    status = cols[1].selectbox(tr("Stato"), options, format_func=lambda value: tr({"Escluso": "Esclusa", "Incluso": "Inclusa"}.get(value, value) if customer_supply else value), key=status_key, label_visibility="collapsed")
                    amount = cols[2].number_input(tr("Prezzo vendita (€)"), min_value=0.0, key="quote_service_price_" + service_id, disabled=status in ("Escluso", "Fornita dal cliente"), label_visibility="collapsed")
                    services.append((label, status, amount))
            st.caption(tr("Il montaggio è gestito nella voce installazione. Le opzioni non concorrono al totale."))
            installation = st.text_area(tr("Installazione - descrizione"), key="quote_installation")
            installation_price = st.number_input(tr("Prezzo vendita installazione (€)"), min_value=0.0, key="quote_installation_price")
            spare_percent = st.number_input(tr("Spare part (%)"), min_value=0.0, max_value=100.0, key="quote_spare_percent")
            spare_price = st.number_input(tr("Spare part - importo vendita (€)"), min_value=0.0, key="quote_spare_price")
            notes = st.text_area(tr("Note"), key="quote_notes")
            with st.expander(tr("Extra")):
                player = st.selectbox(tr("Player"), ["none", "Windows", "Android"], format_func=lambda p: tr("Nessuno") if p == "none" else p, key="quote_extra_player")
                novisign = st.checkbox(tr("Licenza NoviSign - 250 €/anno"), key="quote_extra_novisign")
                if player != "Windows":
                    st.session_state["quote_extra_remote"] = False
                remote = st.checkbox(tr("Assistenza remota PC Windows - 60 €/anno"), key="quote_extra_remote", disabled=player != "Windows")
                extras = quote_extras(player, novisign, remote)
                st.caption(f"{tr('Player')}: € {extras['one_off']:,.2f}")

            model = matrix_model_for_usage
            matrix_cost = pricing_value(f"matrix_cost_{model}", matrix_base_cost(model)) if model else 0.0
            if model and pricing_view(engineering_user):
                st.caption(f"Costo acquisto matrice {model}: € {matrix_cost:,.2f}")
            from decimal import Decimal, ROUND_HALF_UP
            def sale_amount(cost, markup):
                return (Decimal(str(cost)) * (1 + Decimal(str(markup))/100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            cabinet_sale = sale_amount(cabinet_cost(product_code), pricing_value("pricing_markup"))
            matrix_sale = sale_amount(matrix_cost, pricing_value("pricing_matrix_markup"))
            total_sale = cabinet_sale * panel_count + matrix_sale + Decimal(str(installation_price)) + Decimal(str(spare_price)) + sum((Decimal(str(amount)) for _, status, amount in services if status == "Incluso"), Decimal("0"))
            total_sale += extras["one_off"] + extras["annual"] + extras["remote_annual"]
            totals = st.columns(2)
            totals[0].metric(tr("Totale offerta primo anno (IVA esclusa)"), f"€ {total_sale:,.2f}")
            totals[1].metric(tr("Rinnovo annuale dal secondo anno"), f"€ {extras['annual'] + extras['remote_annual']:,.2f}")
            include_signatures = st.checkbox(tr("Includi spazio firme per accettazione"), value=True, key="quote_include_signatures")
            missing = []
            if cabinet_sale <= 0:
                missing.append(tr("Prezzo vendita cabinet"))
            if model and matrix_sale <= 0:
                missing.append(tr("Prezzo vendita controller") + " - " + str(model))
            if not salesperson.strip():
                missing.append(tr("Nome commerciale"))
            if installation_price > 0 and not installation.strip():
                missing.append(tr("Installazione - descrizione"))
            if engineering_user["pdf"]:
                if missing:
                    @st.dialog(tr("Completa i dati del preventivo"))
                    def quote_missing_dialog():
                        st.warning(tr("Completa le seguenti voci prima di scaricare il preventivo."))
                        for item in missing:
                            st.write("• " + item)
                        if st.button(tr("Chiudi"), key="quote_missing_close"):
                            st.rerun()

                    if st.button(tr("Scarica preventivo"), key="quote_validate_download"):
                        quote_missing_dialog()
                else:
                    from quote_pdf import build_quote_pdf
                    st.download_button(tr("Scarica preventivo"), data=build_quote_pdf(customer, wall_width_m, wall_height_m, panel_count, cabinet_sale, model, matrix_sale, installation, installation_price, notes, spare_percent, spare_price, environment, maintenance, services=services, offer_date=offer_date, validity=validity, salesperson=salesperson, payment=payment, extras=extras, customer_details=customer_details, pitch=pixel_pitch, product_code=product_code, include_signatures=include_signatures), file_name=pdf_filename("preventivo-led-wall", customer), mime="application/pdf")
            else:
                st.caption(tr("Esportazione non autorizzata per questo profilo."))


    with save_section:
        st.subheader(tr("Salvataggio schema"))
        save_profile_index_field, save_profile_index_action = st.columns([3, 2], vertical_alignment="bottom")
        save_profile_index = save_profile_index_field.selectbox(
            tr("Progetto in cui salvare lo schema"),
            options=profile_options,
            index=(
                profile_options.index(selected_profile_index)
                if selected_profile_index in profile_options
                else 0
            ),
            format_func=format_profile_option,
            key=f"save_profile_{profile_widget_key}",
        )
        save_profile = (
            None if save_profile_index == -1 else panel_archive[save_profile_index]
        )
        if save_profile:
            if save_profile_index_action.button(
                tr("Salva schema di cablaggio nel progetto"),
                width="stretch",
                icon=":material/save:",
                key=f"save_wiring_{profile_widget_key}",
            ):
                updated_profile = {
                    **save_profile,
                    "panels_across": int(panels_base),
                    "panels_down": int(panels_height),
                    "width_mm": panel_width_mm,
                    "height_mm": panel_height_mm,
                    "pixel_pitch_mm": pixel_pitch,
                    "max_absorption_w": max_absorption_per_panel_w,
                    "wiring": validate_wiring_plan(wiring_plan),
                }
                try:
                    update_panel_profile(
                        save_profile_index,
                        updated_profile,
                    )
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.session_state["panel_archive_notice"] = (
                        "Schema di cablaggio e layout salvati nel progetto."
                    )
                    st.rerun()
        else:
            st.info(
                tr("Per conservare lo schema di cablaggio, salva un profilo progetto ") +
                "dalla barra laterale."
            )



with st.expander(tr('hardware_info'), expanded=False):
    st.header(tr("Configurazione matrice"), icon=":material/settings:")
    with st.container(border=True):
        st.subheader(tr("Riepilogo tecnico"))
        st.dataframe(
            pd.DataFrame(summary_data),
            width="stretch",
            hide_index=True,
        )

    st.subheader(tr("Matrici NovaStar MCTRL consigliate"), icon=":material/build:")
    if recommendations:
        for controller in recommendations:
            with st.container(border=True):
                st.subheader(controller["model"])
                st.badge(
                    "NovaStar MCTRL",
                    icon=":material/settings:",
                    color="blue",
                )
                controller_cols = st.columns(3)
                controller_cols[0].metric(
                    "Risoluzione massima",
                    f"{controller['max_resolution_width']} × "
                    f"{controller['max_resolution_height']}",
                )
                controller_cols[1].metric(
                    "Capacità massima",
                    f"{controller['total_pixels']:,} px",
                )
                controller_cols[2].metric("Uscite", controller["ports"])
                st.caption(controller["description"])
                st.caption(controller["recommended_use"])
                st.link_button(
                    "Apri scheda ufficiale",
                    controller["official_url"],
                    icon=":material/description:",
                )
    else:
        st.warning(
            f"La risoluzione {total_width_px} × {total_height_px} px supera la capacità "
            "dei controller MCTRL presenti nel catalogo.",
            icon=":material/warning:",
        )
    st.caption(
        tr("Dati hardware indicativi: verificare sempre le specifiche nel ") +
        "[catalogo ufficiale NovaStar](https://www.novastar.tech)."
    )

with st.expander(tr('panel_details'), expanded=False):
    st.header(tr("Dettaglio pannelli"), icon=":material/table_chart:")
    st.dataframe(
        pd.DataFrame(panel_details),
        width="stretch",
        hide_index=True,
    )

render_footer()
