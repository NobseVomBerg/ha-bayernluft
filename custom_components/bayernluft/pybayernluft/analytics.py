"""Running totals computed from the live data.

- Moisture: the device reports the moisture transport in g/24 h (negative =
  water leaves the house). Integrated over time it gives the litres of water
  removed and brought in.
- Air flow: the device computes the transport as
  flow [m³/h] x 24 h x (abs. humidity supply - abs. humidity extract) [g/m³]
  with a fixed flow per stage ("standard conditions"). Solving for the flow
  over many samples gives that flow per stage.
- Heat: recovered heat = air density x heat capacity x supply flow x
  (supply air - outdoor air temperature). An estimate: with the winter frost
  protection active the "outdoor" sensor measures mixed air.

Everything here is plain Python; the integration feeds every live frame and
stores `to_dict()` between restarts.
"""

from __future__ import annotations

import statistics
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from .models import LiveData

AIR_DENSITY = 1.2  # kg/m³
AIR_HEAT_CAPACITY = 1005.0  # J/(kg K)
SECONDS_PER_DAY = 86400.0

MAX_GAP = 120.0  # s; longer gaps between samples are not integrated
MIN_HUMIDITY_DIFFERENCE = 0.5  # g/m³; below, rounding makes the flow too inaccurate
MIN_TRANSPORT = 20.0  # g/24 h
SAMPLES_PER_STAGE = 200
MIN_SAMPLES = 20
FLOW_RANGE = (1.0, 500.0)  # m³/h, plausible values


def _usable_for_flow(data: LiveData) -> bool:
    return (
        data.humidity_transport is not None
        and data.abs_humidity_in is not None
        and data.abs_humidity_out is not None
        and data.speed_in is not None
        and data.speed_in == data.speed_out
        and data.speed_in > 0
        and not data.cross_ventilation
        and not data.defrost
        and abs(data.abs_humidity_in - data.abs_humidity_out) >= MIN_HUMIDITY_DIFFERENCE
        and abs(data.humidity_transport) >= MIN_TRANSPORT
    )


@dataclass
class FlowEstimator:
    """Learns the air flow per fan stage from the device's own transport figure."""

    samples: dict[int, deque[float]] = field(default_factory=dict)

    def add(self, data: LiveData) -> None:
        """Add one live sample if it allows a precise estimate."""
        if not _usable_for_flow(data):
            return
        transport = data.humidity_transport
        abs_in, abs_out, stage = data.abs_humidity_in, data.abs_humidity_out, data.speed_in
        if transport is None or abs_in is None or abs_out is None or stage is None:
            return
        flow = transport / (24.0 * (abs_in - abs_out))
        if not FLOW_RANGE[0] <= flow <= FLOW_RANGE[1]:
            return
        stage_samples = self.samples.setdefault(stage, deque(maxlen=SAMPLES_PER_STAGE))
        stage_samples.append(round(flow, 2))

    def flow(self, stage: int | None) -> float | None:
        """Median flow of a stage in m³/h, once enough samples exist."""
        if stage is None:
            return None
        values = self.samples.get(stage)
        if not values or len(values) < MIN_SAMPLES:
            return None
        return statistics.median(values)

    def known(self) -> dict[int, float]:
        """All stages with a learned flow."""
        return {
            stage: value
            for stage in sorted(self.samples)
            if (value := self.flow(stage)) is not None
        }


@dataclass
class Analytics:
    """Totals of one unit."""

    water_removed_g: float = 0.0
    water_added_g: float = 0.0
    heat_recovered_wh: float = 0.0
    flow: FlowEstimator = field(default_factory=FlowEstimator)
    _last_time: float | None = field(default=None, repr=False)
    _last: LiveData | None = field(default=None, repr=False)

    def feed(self, now: float, data: LiveData) -> None:
        """Add one live sample taken at monotonic time `now` (seconds)."""
        self.flow.add(data)
        last, last_time = self._last, self._last_time
        self._last, self._last_time = data, now
        if last is None or last_time is None:
            return
        dt = now - last_time
        if dt <= 0 or dt > MAX_GAP:
            return
        # Left-point rule: the previous value held until now.
        if last.humidity_transport is not None:
            grams = last.humidity_transport * dt / SECONDS_PER_DAY
            if grams < 0:
                self.water_removed_g += -grams
            else:
                self.water_added_g += grams
        power = self.heat_power(last)
        if power is not None and power > 0:
            self.heat_recovered_wh += power * dt / 3600.0

    def heat_power(self, data: LiveData) -> float | None:
        """Estimated recovered heat in W, or None if it cannot be estimated."""
        if (
            data.temp_in is None
            or data.temp_fresh is None
            or data.cross_ventilation
            or data.defrost
            or not data.speed_in
        ):
            return None
        flow = self.flow.flow(data.speed_in)
        if flow is None:
            return None
        return AIR_DENSITY * AIR_HEAT_CAPACITY * flow / 3600.0 * (data.temp_in - data.temp_fresh)

    @property
    def water_removed_l(self) -> float:
        """Water removed from the house in litres."""
        return self.water_removed_g / 1000.0

    @property
    def water_added_l(self) -> float:
        """Water brought into the house in litres."""
        return self.water_added_g / 1000.0

    @property
    def heat_recovered_kwh(self) -> float:
        """Recovered heat in kWh (estimate)."""
        return self.heat_recovered_wh / 1000.0

    def to_dict(self) -> dict[str, Any]:
        """Serialize the totals and learned flows."""
        return {
            "water_removed_g": round(self.water_removed_g, 3),
            "water_added_g": round(self.water_added_g, 3),
            "heat_recovered_wh": round(self.heat_recovered_wh, 3),
            "flow_samples": {
                str(stage): list(values) for stage, values in self.flow.samples.items()
            },
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> Analytics:
        """Restore from `to_dict()`; tolerates missing or broken data."""
        result = cls()
        if not isinstance(data, Mapping):
            return result
        for name in ("water_removed_g", "water_added_g", "heat_recovered_wh"):
            value = data.get(name)
            if isinstance(value, int | float) and value >= 0:
                setattr(result, name, float(value))
        samples = data.get("flow_samples")
        if isinstance(samples, Mapping):
            for stage, values in samples.items():
                if not str(stage).isdigit() or not isinstance(values, list):
                    continue
                result.flow.samples[int(stage)] = deque(
                    (float(v) for v in values if isinstance(v, int | float)),
                    maxlen=SAMPLES_PER_STAGE,
                )
        return result
