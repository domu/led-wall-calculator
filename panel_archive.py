import json
import math
from pathlib import Path
from typing import Any

from wiring_plan import validate_wiring_plan


PANEL_ARCHIVE_PATH = Path(__file__).with_name("panel_archive.json")
_PROFILE_FIELDS = (
    "name",
    "manufacturer",
    "project",
    "panels_across",
    "panels_down",
    "width_mm",
    "height_mm",
    "pixel_pitch_mm",
    "max_absorption_w",
)


def _validate_profile(profile: Any) -> dict[str, Any]:
    if not isinstance(profile, dict):
        raise ValueError("Ogni profilo pannello deve essere un oggetto.")

    for field in ("name", "manufacturer", "project"):
        value = profile.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Il campo '{field}' è obbligatorio.")

    panel_counts = {
        "panels_across": profile.get("panels_across", 4),
        "panels_down": profile.get("panels_down", 3),
    }
    for field, value in panel_counts.items():
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"Il campo '{field}' deve essere un intero maggiore di zero.")

    for field in ("width_mm", "height_mm", "pixel_pitch_mm", "max_absorption_w"):
        value = profile.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"Il campo '{field}' deve essere un numero.")
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"Il campo '{field}' deve essere maggiore di zero.")

    validated_profile = {
        **{field: profile[field] for field in _PROFILE_FIELDS if field not in panel_counts},
        **panel_counts,
    }
    if "wiring" in profile:
        validated_profile["wiring"] = validate_wiring_plan(profile["wiring"])
    return validated_profile


def load_panel_archive(path: Path = PANEL_ARCHIVE_PATH) -> list[dict[str, Any]]:
    """Carica e valida i profili dei pannelli dal file JSON versionato."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("L'archivio pannelli deve contenere una lista JSON.")
    return [_validate_profile(profile) for profile in data]


def _profile_key(profile: dict[str, Any]) -> tuple[str, str, str]:
    return tuple(
        profile[field].strip().casefold()
        for field in ("name", "manufacturer", "project")
    )


def _write_panel_archive(archive: list[dict[str, Any]], path: Path) -> None:
    path.write_text(
        json.dumps(archive, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def save_panel_profile(
    profile: dict[str, Any], path: Path = PANEL_ARCHIVE_PATH
) -> list[dict[str, Any]]:
    """Aggiunge un profilo non duplicato e salva l'archivio JSON."""
    validated_profile = _validate_profile(profile)
    archive = load_panel_archive(path)
    if any(
        _profile_key(saved_profile) == _profile_key(validated_profile)
        for saved_profile in archive
    ):
        raise ValueError("Questo pannello è già presente nell'archivio.")

    archive.append(validated_profile)
    _write_panel_archive(archive, path)
    return archive


def update_panel_profile(
    index: int,
    profile: dict[str, Any],
    path: Path = PANEL_ARCHIVE_PATH,
) -> list[dict[str, Any]]:
    """Aggiorna un profilo salvato senza consentire identità duplicate."""
    validated_profile = _validate_profile(profile)
    archive = load_panel_archive(path)
    if (
        isinstance(index, bool)
        or not isinstance(index, int)
        or not 0 <= index < len(archive)
    ):
        raise ValueError("Il profilo selezionato non esiste più nell'archivio.")

    for saved_index, saved_profile in enumerate(archive):
        if (
            saved_index != index
            and _profile_key(saved_profile) == _profile_key(validated_profile)
        ):
            raise ValueError("Esiste già un pannello con questo nome, produttore e progetto.")

    archive[index] = validated_profile
    _write_panel_archive(archive, path)
    return archive


def calculate_total_max_absorption(
    panel_count: int, max_absorption_per_panel_w: float
) -> float:
    """Calcola la potenza massima teorica dell'intero wall in Watt."""
    if isinstance(panel_count, bool) or not isinstance(panel_count, int) or panel_count <= 0:
        raise ValueError("Il numero di pannelli deve essere maggiore di zero.")
    if (
        isinstance(max_absorption_per_panel_w, bool)
        or not isinstance(max_absorption_per_panel_w, (int, float))
        or not math.isfinite(max_absorption_per_panel_w)
        or max_absorption_per_panel_w <= 0
    ):
        raise ValueError("L'assorbimento massimo per pannello deve essere maggiore di zero.")
    return panel_count * max_absorption_per_panel_w
