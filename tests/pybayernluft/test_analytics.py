"""Tests for the running totals."""

from __future__ import annotations

import json

import pytest
from conftest import live_dict

from pybayernluft.analytics import (
    MAX_GAP,
    MIN_SAMPLES,
    SAMPLES_PER_STAGE,
    Analytics,
    FlowEstimator,
)
from pybayernluft.parser import parse_live_json


def live(**changes: str):
    data = live_dict()
    data.update(changes)
    return parse_live_json(json.dumps(data))


# Real values: abs 5,3 / 6,2 g/m³, transport -212 g/24h at stage 4
# -> flow = -212 / (24 * (5.3 - 6.2)) = 9.81 m³/h
REAL = {
    "abs_Humidity_In": "5,3",
    "abs_Humidity_Out": "6,2",
    "Humidity_Transport": "-212",
    "Temp_In": "13,0",
    "Temp_Fresh": "3,5",
}


def test_water_removed_integrates_negative_transport() -> None:
    analytics = Analytics()
    sample = live(Humidity_Transport="-240")
    for second in range(0, 3601):
        analytics.feed(float(second), sample)
    # -240 g per day for one hour = 10 g
    assert analytics.water_removed_g == pytest.approx(10.0, rel=1e-6)
    assert analytics.water_added_g == 0
    assert analytics.water_removed_l == pytest.approx(0.010)


def test_water_added_for_positive_transport() -> None:
    analytics = Analytics()
    for second in range(0, 61):
        analytics.feed(float(second), live(Humidity_Transport="1440"))
    assert analytics.water_added_g == pytest.approx(1.0)
    assert analytics.water_removed_g == 0


def test_gaps_are_not_integrated() -> None:
    analytics = Analytics()
    analytics.feed(0.0, live(Humidity_Transport="-8640"))
    analytics.feed(MAX_GAP + 1, live(Humidity_Transport="-8640"))
    assert analytics.water_removed_g == 0
    analytics.feed(MAX_GAP + 11, live(Humidity_Transport="-8640"))
    assert analytics.water_removed_g == pytest.approx(1.0)


def test_missing_transport_is_ignored() -> None:
    analytics = Analytics()
    data = live_dict()
    del data["Humidity_Transport"]
    sample = parse_live_json(json.dumps(data))
    analytics.feed(0.0, sample)
    analytics.feed(10.0, sample)
    assert analytics.water_removed_g == 0


def test_flow_learned_from_real_values() -> None:
    estimator = FlowEstimator()
    for _ in range(MIN_SAMPLES - 1):
        estimator.add(live(**REAL))
    assert estimator.flow(4) is None
    estimator.add(live(**REAL))
    assert estimator.flow(4) == pytest.approx(9.81, abs=0.01)
    assert estimator.known() == {4: pytest.approx(9.81, abs=0.01)}


@pytest.mark.parametrize(
    "changes",
    [
        {"abs_Humidity_In": "6,0", "abs_Humidity_Out": "6,1"},  # difference too small
        {"Humidity_Transport": "-5"},  # transport too small
        {"Speed_In": "03"},  # AutoAdapt: stages differ
        {"QuerlueftungAktiv": "1"},
        {"AbtauMode": "1"},
        {"Speed_In": "00", "Speed_Out": "00"},
    ],
)
def test_flow_ignores_imprecise_samples(changes: dict[str, str]) -> None:
    estimator = FlowEstimator()
    for _ in range(MIN_SAMPLES + 5):
        estimator.add(live(**{**REAL, **changes}))
    assert estimator.known() == {}


def test_flow_median_ignores_outliers() -> None:
    estimator = FlowEstimator()
    for _ in range(30):
        estimator.add(live(**REAL))
    for _ in range(5):
        estimator.add(live(**{**REAL, "Humidity_Transport": "-400"}))
    assert estimator.flow(4) == pytest.approx(9.81, abs=0.01)


def test_samples_per_stage_are_limited() -> None:
    estimator = FlowEstimator()
    for _ in range(SAMPLES_PER_STAGE + 50):
        estimator.add(live(**REAL))
    assert len(estimator.samples[4]) == SAMPLES_PER_STAGE


def test_heat_needs_a_learned_flow() -> None:
    analytics = Analytics()
    analytics.feed(0.0, live(**REAL))
    analytics.feed(3600.0 - 1, live(**REAL))
    assert analytics.heat_recovered_wh == 0


def test_heat_recovered() -> None:
    analytics = Analytics()
    for _ in range(MIN_SAMPLES):
        analytics.flow.add(live(**REAL))
    sample = live(**REAL)
    # 1.2 * 1005 * 9.81/3600 * (13.0 - 3.5) = 31.2 W
    assert analytics.heat_power(sample) == pytest.approx(31.2, abs=0.1)
    for second in range(0, 3601):
        analytics.feed(float(second), sample)
    assert analytics.heat_recovered_wh == pytest.approx(31.2, abs=0.1)
    assert analytics.heat_recovered_kwh == pytest.approx(0.0312, abs=0.0001)


def test_no_heat_while_defrosting_or_cross_ventilating() -> None:
    analytics = Analytics()
    for _ in range(MIN_SAMPLES):
        analytics.flow.add(live(**REAL))
    assert analytics.heat_power(live(**REAL, AbtauMode="1")) is None
    assert analytics.heat_power(live(**REAL, QuerlueftungAktiv="1")) is None


def test_round_trip() -> None:
    analytics = Analytics()
    for second in range(0, 600):
        analytics.feed(float(second), live(**REAL))
    restored = Analytics.from_dict(json.loads(json.dumps(analytics.to_dict())))
    assert restored.water_removed_g == pytest.approx(analytics.water_removed_g, abs=0.001)
    assert restored.flow.flow(4) == analytics.flow.flow(4)


@pytest.mark.parametrize(
    "data",
    [None, [], {"water_removed_g": -5, "flow_samples": {"x": [1], "4": "bad"}}],
)
def test_restore_tolerates_bad_data(data: object) -> None:
    restored = Analytics.from_dict(data)  # type: ignore[arg-type]
    assert restored.water_removed_g == 0
    assert restored.flow.known() == {}


# --- firmware change list -----------------------------------------------------------

from pybayernluft.firmware import firmware_number, parse_latest_firmware  # noqa: E402

CHANGELIST = """<html><body><h1>Changes</h1>
<p><b>WSCR264602<br></b>small changes</p>
<p><b>WSCR264501<br></b>more</p>
<p><b>WSCR263303<br></b>first WSCR</p>
<p><b>WS32253902EU<br></b>old</p>
</body></html>"""


def test_latest_firmware_is_highest_number() -> None:
    assert parse_latest_firmware(CHANGELIST) == "WSCR264602"
    reordered = CHANGELIST.replace("WSCR263303", "WSCR264700")
    assert parse_latest_firmware(reordered) == "WSCR264700"


def test_latest_firmware_missing() -> None:
    assert parse_latest_firmware("<html>nothing</html>") is None


def test_firmware_number() -> None:
    assert firmware_number("WSCR264602") == 264602
    assert firmware_number("WS32240427") is None
    assert firmware_number(None) is None
