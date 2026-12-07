"""Tests for restoring the operation after an interruption (power cut, restart)."""

from __future__ import annotations

from datetime import timedelta
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from homeassistant.const import ATTR_CONFIG_ENTRY_ID
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.bayernluft.const import (
    ATTR_EXTRACT,
    ATTR_SUPPLY,
    CONF_FIREPLACE,
    CONF_RESTORE,
    DOMAIN,
    RESTORE_DELAY,
    SERVICE_SET_SPLIT_STAGES,
)
from custom_components.bayernluft.pybayernluft import BayernluftConnectionError, FeedState

from .conftest import MAC, FakeFeed, entry_data, make_live

SPLIT = {"SystemOn": "0", "Speed_In": "10", "Speed_Out": "08"}
STOPPED = {"SystemOn": "0", "Speed_In": "00", "Speed_Out": "00", "Speed_AntiFreeze": "00"}
AUTOMATIC = {"SystemOn": "1", "SpeedFrozen": "0", "Speed_In": "04", "Speed_Out": "04"}
NOTIFY = "custom_components.bayernluft.coordinator.persistent_notification.async_create"


def _entry(**options: Any) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN, title="Bayernluefter_Test", unique_id=MAC, data=entry_data(), options=options
    )


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _record(client: MagicMock) -> list[tuple[str, object]]:
    """Record the order of the commands sent to the client."""
    sent: list[tuple[str, object]] = []
    for name in (
        "async_set_power",
        "async_set_stage",
        "async_set_supply_stage",
        "async_set_extract_stage",
    ):

        async def _command(value: object, _name: str = name) -> None:
            sent.append((_name, value))

        getattr(client, name).side_effect = _command
    return sent


def _interrupt(feed: FakeFeed) -> None:
    feed.set_state(FeedState.OFFLINE, BayernluftConnectionError("Timeout talking to the unit"))


async def _wait(hass: HomeAssistant) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=RESTORE_DELAY + 1))
    await hass.async_block_till_done()


async def test_split_restored_after_power_cut(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    entry = _entry()
    await _setup(hass, entry)
    feed = mock_feed.instances[-1]
    feed.push(make_live(**SPLIT))
    sent = _record(mock_client)

    _interrupt(feed)
    feed.push(make_live(**STOPPED))
    await hass.async_block_till_done()
    assert sent == []  # the unit gets time to start up first

    with patch(NOTIFY) as notify:
        await _wait(hass)
    assert sent == [("async_set_supply_stage", 10), ("async_set_extract_stage", 8)]
    notify.assert_called_once()
    assert "separate, supply 10 / extract 8" in notify.call_args.args[1]


async def test_split_restored_when_back_in_automatic(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    entry = _entry()
    await _setup(hass, entry)
    feed = mock_feed.instances[-1]
    feed.push(make_live(**SPLIT))
    sent = _record(mock_client)

    _interrupt(feed)
    feed.push(make_live(**AUTOMATIC))
    await _wait(hass)
    assert sent == [
        ("async_set_power", False),
        ("async_set_supply_stage", 10),
        ("async_set_extract_stage", 8),
    ]


async def test_nothing_when_back_unchanged(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    entry = _entry()
    await _setup(hass, entry)
    feed = mock_feed.instances[-1]
    feed.push(make_live(**SPLIT))
    sent = _record(mock_client)

    _interrupt(feed)  # e.g. the router restarted, the fans kept running
    feed.push(make_live(**SPLIT, Speed_AntiFreeze="15"))
    await _wait(hass)
    assert sent == []


async def test_nothing_when_switched_off_before(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    entry = _entry()
    await _setup(hass, entry)
    feed = mock_feed.instances[-1]
    feed.push(make_live(**SPLIT))
    feed.push(make_live(**STOPPED))  # switched off on purpose, the connection was up
    sent = _record(mock_client)

    _interrupt(feed)
    feed.push(make_live(**STOPPED))
    await _wait(hass)
    assert sent == []


async def test_command_while_waiting_wins(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    entry = _entry()
    await _setup(hass, entry)
    feed = mock_feed.instances[-1]
    feed.push(make_live(**SPLIT))
    sent = _record(mock_client)

    _interrupt(feed)
    feed.push(make_live(**STOPPED))
    await hass.services.async_call(
        DOMAIN,
        SERVICE_SET_SPLIT_STAGES,
        {ATTR_CONFIG_ENTRY_ID: entry.entry_id, ATTR_SUPPLY: 6, ATTR_EXTRACT: 5},
        blocking=True,
    )
    await _wait(hass)
    assert sent == [("async_set_supply_stage", 6), ("async_set_extract_stage", 5)]


async def test_option_off(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    entry = _entry(**{CONF_RESTORE: False})
    await _setup(hass, entry)
    feed = mock_feed.instances[-1]
    feed.push(make_live(**SPLIT))
    sent = _record(mock_client)

    _interrupt(feed)
    feed.push(make_live(**STOPPED))
    await _wait(hass)
    assert sent == []


async def test_restored_after_home_assistant_start(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
) -> None:
    entry = _entry()
    hass_storage[f"{DOMAIN}.{entry.entry_id}.run_state"] = {
        "version": 1,
        "minor_version": 1,
        "key": f"{DOMAIN}.{entry.entry_id}.run_state",
        "data": {"mode": "split", "supply": 10, "extract": 8, "stage": None},
    }
    await _setup(hass, entry)
    sent = _record(mock_client)
    mock_feed.instances[-1].push(make_live(**STOPPED))  # power cut while HA was down
    await _wait(hass)
    assert sent == [("async_set_supply_stage", 10), ("async_set_extract_stage", 8)]


async def test_fixed_stage_restored(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    entry = _entry()
    await _setup(hass, entry)
    feed = mock_feed.instances[-1]
    feed.push(make_live(SystemOn="1", SpeedFrozen="1", Speed_In="07", Speed_Out="07"))
    sent = _record(mock_client)

    _interrupt(feed)
    feed.push(make_live(**STOPPED))
    await _wait(hass)
    assert sent == [("async_set_power", True), ("async_set_stage", 7)]


async def test_fireplace_keeps_extract_at_supply(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
) -> None:
    entry = _entry(**{CONF_FIREPLACE: True})
    hass_storage[f"{DOMAIN}.{entry.entry_id}.run_state"] = {
        "version": 1,
        "minor_version": 1,
        "key": f"{DOMAIN}.{entry.entry_id}.run_state",
        "data": {"mode": "split", "supply": 6, "extract": 9, "stage": None},
    }
    await _setup(hass, entry)
    sent = _record(mock_client)
    mock_feed.instances[-1].push(make_live(**STOPPED))
    await _wait(hass)
    assert sent == [("async_set_supply_stage", 6), ("async_set_extract_stage", 6)]


async def test_interrupted_again_while_waiting(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    entry = _entry()
    await _setup(hass, entry)
    feed = mock_feed.instances[-1]
    feed.push(make_live(**SPLIT))
    sent = _record(mock_client)

    _interrupt(feed)
    feed.push(make_live(**STOPPED))
    _interrupt(feed)  # e.g. the firmware update restarts the unit
    await _wait(hass)
    assert sent == []  # nothing while it is away

    feed.push(make_live(**STOPPED))
    await _wait(hass)
    assert sent == [("async_set_supply_stage", 10), ("async_set_extract_stage", 8)]


@pytest.mark.parametrize("language", ["de", "en"])
async def test_restore_failed_notifies(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed], language: str
) -> None:
    hass.config.language = language
    entry = _entry()
    await _setup(hass, entry)
    feed = mock_feed.instances[-1]
    feed.push(make_live(**SPLIT))
    mock_client.async_set_supply_stage.side_effect = BayernluftConnectionError("Timeout")

    _interrupt(feed)
    feed.push(make_live(**STOPPED))
    with patch(NOTIFY) as notify:
        await _wait(hass)
    notify.assert_called_once()
    assert notify.call_args.kwargs["notification_id"].startswith(f"{DOMAIN}_restore_failed_")
    assert "Timeout" in notify.call_args.args[1]
