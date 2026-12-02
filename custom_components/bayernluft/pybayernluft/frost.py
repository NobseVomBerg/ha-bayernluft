"""Frost protection for split operation (unit control off).

With its control on, the unit protects its heat exchanger itself: a sensor at
the fresh-air inlet watches the air, and once it gets close to freezing the small
frost-protection fan mixes some warm room air into the fresh air, so that the
condensate in the exchanger does not freeze. With the control off (the only way
to run supply and extract apart) this is off too, and the manufacturer hands it
to the home automation explicitly.

FrostControl does what the unit does, built from the unit's help text and its
settings (on at -1 °C, off at +1 °C, output 0-50 in steps of 5): below the "on"
temperature it raises the frost output one step per interval, above the "off"
temperature it lowers it, in between it holds. While the frost fan runs, the
inlet sensor measures the mixed air, so this is a closed loop. If even the full
output does not lift the air above the "on" temperature for `emergency_after`
seconds, it asks to switch the unit control back on (the unit then runs its own
frost protection, including its emergency program).

The manufacturer's own description of the algorithm is not public; thresholds
and timing here are the unit's documented defaults.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .models import LiveData

FROST_ON_BELOW = -1.0  # °C at the fresh-air inlet (unit default "Frostschutz ein ab")
FROST_OFF_ABOVE = 1.0  # °C (unit default "Frostschutz aus ab")
FROST_STEP = 5
FROST_MAX = 50
FROST_INTERVAL = 60.0  # seconds between two steps
FROST_EMERGENCY_AFTER = 600.0  # seconds at full output and still too cold


@dataclass(frozen=True)
class FrostStep:
    """What the frost control wants now."""

    output: int | None = None  # new frost output (0-50)
    emergency: bool = False  # switch the unit control back on


def split_running(data: LiveData) -> bool:
    """True while the unit control is off and a fan runs (split operation)."""
    return data.system_on is False and max(data.speed_in or 0, data.speed_out or 0) > 0


@dataclass
class FrostControl:
    """Closed-loop frost protection for split operation."""

    on_below: float = FROST_ON_BELOW
    off_above: float = FROST_OFF_ABOVE
    step: int = FROST_STEP
    maximum: int = FROST_MAX
    interval: float = FROST_INTERVAL
    emergency_after: float = FROST_EMERGENCY_AFTER
    _last_change: float | None = field(default=None, repr=False)
    _cold_at_max_since: float | None = field(default=None, repr=False)

    def reset(self) -> None:
        """Forget timers (the unit control is on again)."""
        self._last_change = None
        self._cold_at_max_since = None

    def update(self, now: float, data: LiveData) -> FrostStep | None:
        """Look at one frame; return what to change, or None."""
        if data.system_on is not False:
            # the unit runs its own frost protection
            self.reset()
            return None
        output = data.speed_antifreeze or 0
        if not split_running(data):
            # no air moves: nothing can freeze, the frost fan may rest
            self._cold_at_max_since = None
            return FrostStep(output=0) if output > 0 else None
        temp = data.temp_fresh
        if temp is None:
            return None

        if output >= self.maximum and temp <= self.on_below:
            if self._cold_at_max_since is None:
                self._cold_at_max_since = now
            elif now - self._cold_at_max_since >= self.emergency_after:
                self.reset()
                return FrostStep(emergency=True)
        else:
            self._cold_at_max_since = None

        if self._last_change is not None and now - self._last_change < self.interval:
            return None
        if temp <= self.on_below and output < self.maximum:
            target = min(self.maximum, output + self.step)
        elif temp >= self.off_above and output > 0:
            target = max(0, output - self.step)
        else:
            return None
        self._last_change = now
        return FrostStep(output=target)

    def protecting(self, data: LiveData) -> bool:
        """True while this control drives the frost fan in split operation."""
        return split_running(data) and (data.speed_antifreeze or 0) > 0

    def at_limit(self, data: LiveData) -> bool:
        """True if the full frost output does not keep the inlet air above "on"."""
        return (
            split_running(data)
            and (data.speed_antifreeze or 0) >= self.maximum
            and data.temp_fresh is not None
            and data.temp_fresh <= self.on_below
        )
