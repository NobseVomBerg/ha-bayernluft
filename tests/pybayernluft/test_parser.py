"""Tests for the parsers (no network)."""

from __future__ import annotations

import json
from datetime import datetime

import pytest
from conftest import LOGIN_PAGE, live_dict, load_fixture

from pybayernluft import (
    BayernluftAuthError,
    BayernluftResponseError,
    detect_capabilities,
    normalize_host,
    normalize_mac,
)
from pybayernluft.models import KEY_HUMIDITY_TRANSPORT, KEY_REL_HUMIDITY_IN, KEY_TEMP_IN
from pybayernluft.parser import (
    looks_like_login_page,
    parse_bool,
    parse_key_value_export,
    parse_live_json,
    parse_logdata,
    parse_number,
    parse_operating_hours,
    parse_sd_status,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("13,6", 13.6),
        ("-212", -212.0),
        (" 04 ", 4.0),
        ("5.3", 5.3),
        ("N/A", None),
        ("", None),
        ("nan", None),
        ("abc", None),
        (None, None),
        (7, 7.0),
    ],
)
def test_parse_number(raw: object, expected: float | None) -> None:
    assert parse_number(raw) == expected


def test_parse_number_with_point_separator() -> None:
    assert parse_number("1,5", decimal_separator=".") is None
    assert parse_number("1.5", decimal_separator=".") == 1.5


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("1", True), ("0", False), ("true", True), ("x", None), (None, None)],
)
def test_parse_bool(raw: object, expected: bool | None) -> None:
    assert parse_bool(raw) is expected


def test_live_export_real_device() -> None:
    live = parse_live_json(load_fixture("export_live.json"))
    assert live.device_name == "Bayernluefter_Test"
    assert live.mac == "A0B1C2D3E4F5"
    assert live.rssi == -79
    assert live.fw_wifi == "WSCR264602"
    assert live.fw_main == "Rev2.1"
    assert live.device_time == datetime(2026, 11, 30, 19, 25, 53)
    assert live.system_mode == "Behaglichkeitsmode"
    assert live.system_on is True
    assert (live.speed_in, live.speed_out, live.speed_antifreeze) == (4, 4, 0)
    assert live.speed == 4
    assert live.speed_derived is True
    assert (live.temp_in, live.temp_out, live.temp_fresh) == (13.9, 16.9, 5.0)
    assert (live.rel_humidity_in, live.rel_humidity_out) == (49.6, 42.3)
    assert (live.abs_humidity_in, live.abs_humidity_out) == (6.0, 6.1)
    assert live.efficiency == 75.3
    assert live.humidity_transport == -26.0
    assert live.frost_protection is False
    assert live.defrost is False
    assert live.speed_frozen is False
    assert live.timer_active is False
    assert live.cross_ventilation is False
    assert live.landlord_mode is False


def test_efficiency_matches_temperatures() -> None:
    """The device's efficiency is (supply - fresh) / (extract - fresh)."""
    live = parse_live_json(load_fixture("export_live.json"))
    computed = (live.temp_in - live.temp_fresh) / (live.temp_out - live.temp_fresh) * 100
    assert computed == pytest.approx(live.efficiency, abs=1.0)


def test_live_with_bom_and_not_available_efficiency() -> None:
    data = live_dict() | {"Efficiency": "N/A"}
    live = parse_live_json("\ufeff" + json.dumps(data))
    assert live.efficiency is None
    assert live.has("Efficiency")


def test_running_stage_preferred_when_sent() -> None:
    data = live_dict() | {"Stufe": "06", "Speed_In": "04", "Speed_Out": "06"}
    live = parse_live_json(json.dumps(data))
    assert live.speed == 6
    assert live.speed_derived is False


def test_stage_zero_with_running_fans_uses_higher_motor() -> None:
    """WSCR264900 reports stage 0 while the control is off and the fans run separately."""
    data = live_dict() | {
        "SystemOn": "0",
        "Stufe": "0",
        "SollStufe": "0",
        "Speed_In": "10",
        "Speed_Out": "08",
    }
    live = parse_live_json(json.dumps(data))
    assert live.speed == 10
    assert live.speed_derived is True


def test_stage_zero_with_stopped_fans_stays_zero() -> None:
    data = live_dict() | {"SystemOn": "0", "Stufe": "0", "Speed_In": "00", "Speed_Out": "00"}
    live = parse_live_json(json.dumps(data))
    assert live.speed == 0
    assert live.speed_derived is False


def test_derived_stage_uses_higher_motor() -> None:
    data = live_dict() | {"Speed_In": "03", "Speed_Out": "05"}
    assert parse_live_json(json.dumps(data)).speed == 5


def test_missing_keys_are_none() -> None:
    data = {"MAC": "A0B1C2D3E4F5", "Temp_In": "12,0"}
    live = parse_live_json(json.dumps(data))
    assert live.temp_in == 12.0
    assert live.temp_out is None
    assert live.speed is None
    assert not live.has("Temp_Out")


def test_unknown_answer_rejected() -> None:
    with pytest.raises(BayernluftResponseError):
        parse_live_json(json.dumps({"foo": "bar"}))
    with pytest.raises(BayernluftResponseError):
        parse_live_json("<html>nothing</html>")
    with pytest.raises(BayernluftResponseError):
        parse_live_json("[1, 2]")


def test_login_page_detected() -> None:
    assert looks_like_login_page(LOGIN_PAGE)
    assert not looks_like_login_page(load_fixture("stunden.html"))
    with pytest.raises(BayernluftAuthError):
        parse_live_json(LOGIN_PAGE)
    with pytest.raises(BayernluftAuthError):
        parse_operating_hours(LOGIN_PAGE)


def test_key_value_export_real_device() -> None:
    live = parse_key_value_export(load_fixture("export_1.txt"))
    assert live.mac == "A0B1C2D3E4F5"
    assert (live.temp_in, live.temp_out, live.temp_fresh) == (13.0, 15.7, 3.5)
    assert live.humidity_transport == -141.0
    assert live.system_on is True
    # The YAML template has no state flags.
    assert live.frost_protection is None


def test_capabilities_full_unit() -> None:
    caps = detect_capabilities(parse_live_json(load_fixture("export_live.json")))
    assert caps.humidity is True
    assert caps.has(KEY_REL_HUMIDITY_IN)
    assert caps.has(KEY_HUMIDITY_TRANSPORT)
    assert caps.has(KEY_TEMP_IN)
    assert not caps.has("Stufe")


def test_capabilities_without_humidity_sensors() -> None:
    data = live_dict() | {
        "rel_Humidity_In": "0,0",
        "rel_Humidity_Out": "0,0",
        "abs_Humidity_In": "0,0",
        "abs_Humidity_Out": "0,0",
        "Humidity_Transport": "0",
    }
    caps = detect_capabilities(parse_live_json(json.dumps(data)))
    assert caps.humidity is False
    assert not caps.has(KEY_REL_HUMIDITY_IN)
    assert not caps.has(KEY_HUMIDITY_TRANSPORT)
    assert caps.has(KEY_TEMP_IN)


def test_capabilities_humidity_keys_missing() -> None:
    data = {k: v for k, v in live_dict().items() if "Humidity" not in k}
    caps = detect_capabilities(parse_live_json(json.dumps(data)))
    assert caps.humidity is False


def test_operating_hours_real_device() -> None:
    hours = parse_operating_hours(load_fixture("stunden.html"))
    assert set(hours.minutes_per_stage) == set(range(1, 11))
    assert hours.minutes_per_stage[4] == 59
    assert hours.minutes_per_stage[5] == 1
    assert hours.total_minutes == 60
    assert hours.total_hours == 0


def test_operating_hours_with_hours() -> None:
    page = (
        "<table><tr><th>Stufe</th><th>Stunden</th><th>angefangen</th></tr>"
        "<tr><td>1</td><td>12</td><td>5&nbsp;min</td></tr>"
        "<tr><td>2</td><td>1234</td><td>59&nbsp;min</td></tr>"
        "<tr><td><b>Gesamt</b></td><td><b>1246</b></td><td></td></tr></table>"
    )
    hours = parse_operating_hours(page)
    assert hours.minutes_per_stage == {1: 725, 2: 74099}
    assert hours.total_hours == 1246


def test_operating_hours_missing() -> None:
    with pytest.raises(BayernluftResponseError):
        parse_operating_hours("<html><body>Not found</body></html>")


def test_logdata_no_card() -> None:
    data = parse_logdata(load_fixture("logdata_no_card.txt"))
    assert data.records == ()
    assert data.error == "keine Daten"


def test_logdata_sample() -> None:
    data = parse_logdata(load_fixture("logdata_sample.txt"))
    assert data.interval_minutes == 15
    assert data.error is None
    assert data.header["von"] == "29.11.2026;00:00"
    # The last line has no line break: an aborted transfer, dropped.
    assert len(data.records) == 3
    first = data.records[0]
    assert first.timestamp == datetime(2026, 11, 29, 0, 0)
    assert first.values["temp_fresh"] == 3.5
    assert first.values["temp_out"] == 20.1
    assert first.values["temp_in"] == 15.2
    assert first.values["rel_humidity_in"] == 52.3
    assert first.values["abs_humidity_out"] == 8.4
    assert first.values["efficiency"] == 76.5
    assert first.values["humidity_transport"] == -180.0
    assert first.values["speed_out"] == 4.0
    assert data.records[1].values["efficiency"] is None
    assert data.records[2].values["rel_humidity_in"] is None


def test_sd_status_no_card() -> None:
    status = parse_sd_status(load_fixture("sd_list_no_card.json"))
    assert status.card_present is False
    assert status.files == ()


def test_sd_status_with_files() -> None:
    text = json.dumps(
        {
            "card": 1,
            "total": 1000,
            "used": 10,
            "items": [{"n": "2026.csv", "s": 5, "d": 0}, {"n": "old", "s": 0, "d": 1}],
        }
    )
    status = parse_sd_status(text)
    assert status.card_present is True
    assert status.files == ("2026.csv",)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("A0B1C2D3E4F5", "A0B1C2D3E4F5"),
        ("a0:b1:c2:d3:e4:f5", "A0B1C2D3E4F5"),
        ("A0-B1-C2-D3-E4-F5", "A0B1C2D3E4F5"),
        ("123", None),
        (None, None),
    ],
)
def test_normalize_mac(raw: str | None, expected: str | None) -> None:
    assert normalize_mac(raw) == expected


@pytest.mark.parametrize(
    ("raw", "host", "https"),
    [
        ("192.0.2.10", "192.0.2.10", None),
        (" 192.0.2.10:8080 ", "192.0.2.10:8080", None),
        ("http://192.0.2.10/", "192.0.2.10", False),
        ("https://A0B1C2D3E4F5.local/index.html", "A0B1C2D3E4F5.local", True),
    ],
)
def test_normalize_host(raw: str, host: str, https: bool | None) -> None:
    address = normalize_host(raw)
    assert (address.host, address.use_https) == (host, https)


@pytest.mark.parametrize("raw", ["", "  ", "ftp://x", "user@host", "a b"])
def test_normalize_host_invalid(raw: str) -> None:
    with pytest.raises(ValueError):
        normalize_host(raw)
