"""Tests for the run state that is restored after an interruption."""

from __future__ import annotations

import json

import pytest
from conftest import live_dict

from pybayernluft.parser import parse_live_json
from pybayernluft.restore import RunState


def live(**changes: str):
    data = live_dict()
    data.update(changes)
    return parse_live_json(json.dumps(data))


SPLIT = {"SystemOn": "0", "Speed_In": "10", "Speed_Out": "08"}
STOPPED = {"SystemOn": "0", "Speed_In": "00", "Speed_Out": "00", "Speed_AntiFreeze": "00"}


def test_split() -> None:
    assert RunState.from_data(live(**SPLIT)) == RunState("split", supply=10, extract=8)


def test_split_with_frost_fan_matches() -> None:
    state = RunState("split", supply=10, extract=8)
    assert state.matches(live(**SPLIT, Speed_AntiFreeze="25"))


def test_stopped_after_power_cut() -> None:
    assert RunState.from_data(live(**STOPPED)) == RunState("off")
    assert not RunState("split", supply=10, extract=8).matches(live(**STOPPED))


def test_automatic() -> None:
    data = live(SystemOn="1", SpeedFrozen="0", Speed_In="04", Speed_Out="04")
    assert RunState.from_data(data) == RunState("control")
    # back in the automatic by itself: the split setting is still lost
    assert not RunState("split", supply=10, extract=8).matches(data)


def test_fixed_stage() -> None:
    data = live(SystemOn="1", SpeedFrozen="1", Speed_In="07", Speed_Out="07")
    assert RunState.from_data(data) == RunState("control", stage=7)


def test_timer_is_not_a_fixed_stage() -> None:
    data = live(SystemOn="1", SpeedFrozen="1", TimerActiv="1", Speed_In="03", Speed_Out="03")
    assert RunState.from_data(data) == RunState("control")


def test_unknown_power_state() -> None:
    raw = live_dict()
    raw.pop("SystemOn")
    assert RunState.from_data(parse_live_json(json.dumps(raw))) is None


@pytest.mark.parametrize(
    "state",
    [RunState("off"), RunState("control"), RunState("control", stage=6), RunState("split", 10, 8)],
)
def test_round_trip(state: RunState) -> None:
    assert RunState.from_dict(state.to_dict()) == state


@pytest.mark.parametrize(
    "raw",
    [
        None,
        {},
        {"mode": "turbo"},
        {"mode": "split", "supply": "x"},
        {"mode": "split", "supply": 11, "extract": 8},
        {"mode": "control", "stage": 0},
    ],
)
def test_bad_stored_state(raw: object) -> None:
    assert RunState.from_dict(raw) is None
