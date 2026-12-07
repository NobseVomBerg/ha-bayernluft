"""Remember how the unit runs, to restore it after a power cut.

After the mains power was cut, the unit (WSCR264602, 07.12.2026) came back with
its control off and both fans at 0: separate supply/extract stages are not kept,
and nothing runs until someone switches it on. It may also start in its
automatic by itself; either way the split setting is lost.

RunState is what the owner last chose: split (supply, extract), the unit control
on (automatic or a fixed stage), or off. The integration stores it while the
connection is up and compares it with the unit after an interruption.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from .models import LiveData

type RunMode = Literal["off", "control", "split"]


@dataclass(frozen=True, slots=True)
class RunState:
    """How the unit runs: off, unit control on, or supply and extract apart."""

    mode: RunMode
    supply: int = 0
    extract: int = 0
    stage: int | None = None  # fixed stage while the control is on; None = automatic

    @classmethod
    def from_data(cls, data: LiveData) -> RunState | None:
        """Read the state from live data; None while the unit does not tell."""
        if data.system_on is None:
            return None
        if data.system_on:
            # a stage set by hand freezes the automatic; the timer runs its own stage
            fixed = data.speed_frozen and not data.timer_active
            stage = data.speed if fixed and data.speed else None
            return cls("control", stage=stage)
        supply = data.speed_in or 0
        extract = data.speed_out or 0
        if supply or extract:
            return cls("split", supply=supply, extract=extract)
        return cls("off")

    def matches(self, data: LiveData) -> bool:
        """Return True if the unit runs like this (the frost fan does not count)."""
        return RunState.from_data(data) == self

    def to_dict(self) -> dict[str, Any]:
        """Serialize for storage."""
        return {
            "mode": self.mode,
            "supply": self.supply,
            "extract": self.extract,
            "stage": self.stage,
        }

    @classmethod
    def from_dict(cls, raw: object) -> RunState | None:
        """Read a stored state; None if missing or unusable."""
        if not isinstance(raw, dict) or raw.get("mode") not in ("off", "control", "split"):
            return None
        try:
            supply = int(raw.get("supply") or 0)
            extract = int(raw.get("extract") or 0)
            stage = raw.get("stage")
            stage = None if stage is None else int(stage)
        except (TypeError, ValueError):
            return None
        if not (0 <= supply <= 10 and 0 <= extract <= 10) or (
            stage is not None and not 1 <= stage <= 10
        ):
            return None
        return cls(raw["mode"], supply=supply, extract=extract, stage=stage)
