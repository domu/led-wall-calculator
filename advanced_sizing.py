"""Pure calculations for the advanced LED wall configurator."""
import math


def cabinet_count(target_mm, cabinet_mm, mode="nearest"):
    if not all(math.isfinite(v) and v > 0 for v in (target_mm, cabinet_mm)):
        raise ValueError("Dimensions must be positive and finite")
    ratio = target_mm / cabinet_mm
    if mode == "within":
        return math.floor(ratio)
    if mode == "cover":
        return math.ceil(ratio)
    if mode == "nearest":
        return max(1, math.floor(ratio + 0.5))
    raise ValueError("Unknown sizing mode")


def viewing_distances(pitch_mm):
    if not math.isfinite(pitch_mm) or pitch_mm <= 0:
        raise ValueError("Invalid pixel pitch")
    return pitch_mm, pitch_mm / (1000 * math.tan(math.pi / 10800))


def annual_energy(max_w, fraction, hours, days, tariff):
    if not all(math.isfinite(v) for v in (max_w, fraction, hours, days, tariff)):
        raise ValueError("Values must be finite")
    if max_w < 0 or not 0 <= fraction <= 1 or not 0 <= hours <= 24 or not 0 <= days <= 366 or tariff < 0:
        raise ValueError("Invalid energy parameters")
    kwh = max_w / 1000 * fraction * hours * days
    return kwh, kwh * tariff
