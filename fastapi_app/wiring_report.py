from pathlib import Path

from led_products import matching_product
from wiring_pdf import build_project_pdf

from .project_wiring import CONTROLLERS, diagram_data, summarize_wiring


LOGO_PATH = Path(__file__).with_name("ds-manager-logo.png")
FOOTER = "© 2026 Davide Pedretti Biagioni  ·  davide.pedrettibiagioni@gmail.com  ·  +39 340 919 1257"


def section(title, *lines):
    return {"title": title, "lines": lines}


def build_wiring_report(record, geometry, plan):
    config = record["configuration"]
    title = "Bozza non salvata" if record.get("is_draft") else record["name"]
    if geometry is None:
        return build_project_pdf(
            None, title=title, logo_path=str(LOGO_PATH), footer=FOOTER,
            report_sections={
                "Pannello e matrice": [section(
                    "Dati disponibili",
                    f"Dimensioni richieste: {config['width']:g} × {config['height']:g} m",
                    f"Cabinet: {config['cw']:g} × {config['ch']:g} mm",
                    f"Pitch: {config['pitch']:g} mm",
                    f"Ambiente: {config['environment']}",
                    f"Potenza max: {config['power']:g} W" if config["power"] else "Potenza max: non impostata",
                )],
                "Schema di rete e porte": [section("Rete dati", "Schema non disponibile.")],
                "Schema di potenza": [section("Alimentazione", "Schema non disponibile.")],
            },
        )

    nx, ny, width, height, px, py, watts = geometry
    model = plan["matrix_model"]
    controller = CONTROLLERS.get(model)
    controller_info = [
        f"{controller['ethernet_ports']} Ethernet · {controller['optical_ports']} ottiche",
        f"Risoluzione max: {controller['max_resolution_width']} × {controller['max_resolution_height']} px",
        f"Capacità: {controller['total_pixels']:,} px",
    ] if controller else []
    product = matching_product(width, height, config["pitch"], config["environment"])
    panel = [
        section("Cabinet",
                f"Modello: {product or 'configurazione manuale'}",
                f"Formato: {width:g} × {height:g} mm",
                f"Pitch: {config['pitch']:g} mm",
                f"Risoluzione: {px} × {py} px",
                f"Ambiente: {config['environment']}",
                f"Manutenzione: {config['maintenance']}",
                f"Potenza max: {watts:g} W" if watts else "Potenza max: non impostata"),
        section("LED wall",
                f"Griglia: {nx} × {ny} · {nx * ny} cabinet",
                f"Dimensione: {nx * width:g} × {ny * height:g} mm",
                f"Risoluzione: {nx * px} × {ny * py} px"),
        section("Matrice / controller", model or "Non selezionata", *controller_info),
    ]

    summary = summarize_wiring(geometry, plan)
    port_usage = {port["port"]: port for port in summary["usage"]}
    assignments = {(port["port_type"], port["port"]): port for port in plan["port_assignments"]}
    port_rows = []
    if controller:
        for port_type, label in (("ethernet", "ETH"), ("optical", "OPT")):
            for number in range(1, controller[f"{port_type}_ports"] + 1):
                assignment = assignments.get((port_type, number))
                if assignment:
                    detail = f"{assignment['role']} - {assignment['segment_id']}"
                    usage = port_usage.get(number) if port_type == "ethernet" else None
                    if usage:
                        detail += f" · {usage['pixel_count']:,} px"
                        if usage["remaining_pixels"] < 0:
                            detail += " · oltre limite"
                else:
                    detail = "Libera"
                port_rows.append(f"{label} {number:02d}   {detail}")
    network = [
        section("Rete dati", f"Matrice: {model or 'non selezionata'}",
                f"Segmenti: {len(summary['network'])}",
                f"Collegamenti liberi: {sum(route['kind'] == 'network' for route in plan['routes'] if not route['id'].startswith('tratta-'))}",
                f"Copertura: {summary['network_covered']} / {nx * ny} cabinet",
                "Linea continua: principale · stesso colore attenuato e tratteggiato: backup"),
        section("Porte matrice · M principale / B backup", *(port_rows or ["Nessuna matrice selezionata"])),
    ]

    circuit_rows = [
        f"{group['id']}  ·  {len(group['panels'])} cabinet  ·  "
        + (f"{group['watts']:,.0f} W" if group["watts"] is not None else "W non disponibili")
        for group in summary["power"]
    ]
    listed = circuit_rows[:34]
    if len(circuit_rows) > len(listed):
        listed.append(f"Altri {len(circuit_rows) - len(listed)} circuiti nello schema.")
    assigned_watts = summary["power_covered"] * watts
    power = [
        section("Alimentazione",
                f"Circuiti: {len(circuit_rows)}",
                f"Collegamenti liberi: {sum(route['kind'] == 'power' for route in plan['routes'] if not route['id'].startswith('tratta-'))}",
                f"Copertura: {summary['power_covered']} / {nx * ny} cabinet",
                f"Carico assegnato: {assigned_watts:,.0f} W" if watts else "Potenza per cabinet non impostata",
                f"Potenza max del wall: {summary['total_watts']:,.0f} W" if watts else "Potenza max del wall: non disponibile",
                "Rosso tratteggiato: linea di alimentazione"),
        section("Carico per circuito", *(listed or ["Nessun circuito salvato"])),
    ]

    data = diagram_data(geometry, plan)
    data["network_panel_segment_details"] = {
        cabinet: group["id"] for group in summary["network"] for cabinet in group["panels"]
    }
    data["power_panel_segment_details"] = {
        cabinet: group["id"] for group in summary["power"] for cabinet in group["panels"]
    }
    return build_project_pdf(
        data, title=title, logo_path=str(LOGO_PATH), footer=FOOTER,
        report_sections={"Pannello e matrice": panel, "Schema di rete e porte": network, "Schema di potenza": power},
    )
