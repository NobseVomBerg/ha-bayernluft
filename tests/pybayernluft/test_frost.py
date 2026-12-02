"""Tests for the frost protection of split operation."""

from __future__ import annotations

import json

from conftest import live_dict

from pybayernluft.frost import FROST_EMERGENCY_AFTER, FROST_INTERVAL, FrostControl, FrostStep
from pybayernluft.parser import parse_live_json


def live(temp: str = "-2,0", frost: str = "00", **changes: str):
    data = live_dict()
    data.update(
        {
            "SystemOn": "0",
            "Speed_In": "09",
            "Speed_Out": "08",
            "Temp_Fresh": temp,
            "Speed_AntiFreeze": frost,
        }
    )
    data.update(changes)
    return parse_live_json(json.dumps(data))


def test_control_on_does_nothing() -> None:
    control = FrostControl()
    assert control.update(0, live(SystemOn="1")) is None


def test_ramps_up_one_step_per_interval() -> None:
    control = FrostControl()
    assert control.update(0, live("-2,0", "00")) == FrostStep(output=5)
    # within the interval: wait, even if still cold
    assert control.update(30, live("-2,0", "05")) is None
    assert control.update(FROST_INTERVAL, live("-1,5", "05")) == FrostStep(output=10)


def test_holds_between_thresholds_and_ramps_down_when_warm() -> None:
    control = FrostControl()
    assert control.update(0, live("-2,0", "00")) == FrostStep(output=5)
    assert control.update(FROST_INTERVAL, live("0,0", "05")) is None  # between -1 and +1: hold
    assert control.update(2 * FROST_INTERVAL, live("1,5", "05")) == FrostStep(output=0)


def test_never_above_maximum() -> None:
    control = FrostControl()
    assert control.update(0, live("-5,0", "50")) is None


def test_emergency_after_long_cold_at_full_output() -> None:
    control = FrostControl()
    assert control.update(0, live("-4,0", "50")) is None
    assert control.update(FROST_EMERGENCY_AFTER - 1, live("-4,0", "50")) is None
    assert control.update(FROST_EMERGENCY_AFTER, live("-4,0", "50")) == FrostStep(emergency=True)


def test_emergency_timer_resets_when_warmer() -> None:
    control = FrostControl()
    control.update(0, live("-4,0", "50"))
    control.update(100, live("-0,5", "50"))  # above "on": timer stops
    assert control.update(FROST_EMERGENCY_AFTER, live("-4,0", "50")) is None


def test_frost_fan_off_when_no_air_moves() -> None:
    control = FrostControl()
    assert control.update(0, live("-5,0", "15", Speed_In="00", Speed_Out="00")) == FrostStep(
        output=0
    )
    assert control.update(1, live("-5,0", "00", Speed_In="00", Speed_Out="00")) is None


def test_protecting_and_at_limit() -> None:
    control = FrostControl()
    assert control.protecting(live("-2,0", "10"))
    assert not control.protecting(live("-2,0", "00"))
    assert not control.protecting(live("-2,0", "10", SystemOn="1"))
    assert control.at_limit(live("-3,0", "50"))
    assert not control.at_limit(live("0,5", "50"))
