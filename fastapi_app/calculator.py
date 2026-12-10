import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from advanced_sizing import annual_energy, cabinet_count, viewing_distances
from led_products import matching_product


class WallInput(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    width: float = Field(4, ge=0.1, le=10000)
    height: float = Field(2.5, ge=0.1, le=10000)
    cw: int = Field(500, ge=1, le=100000)
    ch: int = Field(500, ge=1, le=100000)
    pitch: float = Field(2.5, ge=0.1, le=100)
    mode: Literal["nearest", "within", "cover"] = "nearest"
    environment: Literal["Indoor", "Outdoor"] = "Indoor"
    maintenance: Literal["Da definire", "Frontale", "Posteriore", "Frontale e posteriore"] = "Da definire"
    px: int | None = Field(None, ge=1, le=1000000)
    py: int | None = Field(None, ge=1, le=1000000)
    power: float = Field(0, ge=0, le=1000000)
    fraction: float = Field(35, ge=0, le=100)
    hours: float = Field(12, ge=0, le=24)
    tariff: float = Field(0.28, ge=0, le=10000)


def calculate(data: WallInput):
    if (data.px is None) != (data.py is None):
        raise ValueError("Indica entrambe le dimensioni in pixel del cabinet.")
    nx = cabinet_count(data.width * 1000, data.cw, data.mode)
    ny = cabinet_count(data.height * 1000, data.ch, data.mode)
    if not nx or not ny:
        return None

    px = data.px or round(data.cw / data.pitch)
    py = data.py or round(data.ch / data.pitch)
    width = nx * data.cw / 1000
    height = ny * data.ch / 1000
    area = width * height
    kwh, cost = annual_energy(data.power * nx * ny, data.fraction / 100, data.hours, 365, data.tariff)
    monitors = []
    for inches in (55, 65, 75, 85, 100):
        diagonal = inches * 0.0254
        mw, mh = diagonal * 16 / math.hypot(16, 9), diagonal * 9 / math.hypot(16, 9)
        monitors.append(dict(inches=inches, width=mw, height=mh, ratio=area / (mw * mh)))
    return dict(nx=nx, ny=ny, width=width, height=height, area=area,
                resolution_x=nx * px, resolution_y=ny * py, estimated=data.px is None,
                minimum_distance=viewing_distances(data.pitch)[0], kwh=kwh, cost=cost,
                product=matching_product(data.cw, data.ch, data.pitch, data.environment),
                diagonal=math.hypot(width, height) / 0.0254, monitors=monitors)


def wall_form_values(form):
    values = {key: form.get(key) for key in WallInput.model_fields if key in form}
    if form.get("native") == "on":
        values.update(px=form.get("px", ""), py=form.get("py", ""))
    else:
        values.pop("px", None)
        values.pop("py", None)
    return values
