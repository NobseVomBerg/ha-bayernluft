"""Tests for the fireplace guard: the extract fan never runs above the supply fan."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bayernluft.const import CONF_FIREPLACE, DOMAIN, FIREPLACE_RETRY
from custom_components.bayernluft.pybayernluft import BayernluftConnectionError

from .conftest import MAC, FakeFeed, entry_data, make_live

NOTIFY = "custom_components.bayernluft.coordinator.persistent_notification.async_create"
MONOTONIC = "custom_components.bayernluft.coordinator.monotonic"
SUPPLY_STOPPED = {"SystemOn": "0", "Speed_In": "00", "Speed_Out": "08"}
EXTRACT_HIGHER = {"SystemOn": "0", "Speed_In": "06", "Speed_Out": "09"}
CONTROL_ON_UNEVEN = {"SystemOn": "1", "Speed_In": "02", "Speed_Out": "05"}
COMMANDS = ("async_set_power", "async_set_supply_stage", "async_set_extract_stage")


async def _setup(hass: HomeAssistant, **options: Any) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, title="Bayernluefter_Test", unique_id=MAC, data=entry_data(), options=options
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _sent(client: MagicMock) -> list[tuple[str, object]]:
    return [
        (name, call.args[0]) for name in COMMANDS for call in getattr(client, name).await_args_list
    ]


async def _push(hass: HomeAssistant, feed: FakeFeed, **changes: str) -> None:
    feed.push(make_live(**changes))
    await hass.async_block_till_done()


async def test_supply_stopped_switches_extract_off(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    await _setup(hass, **{CONF_FIREPLACE: True})
    with patch(NOTIFY) as notify:
        await _push(hass, mock_feed.instances[-1], **SUPPLY_STOPPED)
    assert _sent(mock_client) == [("async_set_extract_stage", 0)]
    notify.assert_called_once()
    assert "supply fan stood still" in notify.call_args.args[1]
    assert notify.call_args.kwargs["title"] == "Bayernlüfter: fireplace guard"


async def test_extract_above_supply_is_lowered(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    await _setup(hass, **{CONF_FIREPLACE: True})
    with patch(NOTIFY) as notify:
        await _push(hass, mock_feed.instances[-1], **EXTRACT_HIGHER)
    assert _sent(mock_client) == [("async_set_extract_stage", 6)]
    assert "lowered the extract fan to stage 6" in notify.call_args.args[1]


async def test_control_on_switches_unit_off(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    """With the control on the extract fan cannot be set alone, so the unit stops."""
    await _setup(hass, **{CONF_FIREPLACE: True})
    with patch(NOTIFY) as notify:
        await _push(hass, mock_feed.instances[-1], **CONTROL_ON_UNEVEN)
    assert _sent(mock_client) == [("async_set_power", False)]
    assert "switched the unit off" in notify.call_args.args[1]


async def test_nothing_without_fireplace(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    await _setup(hass)
    with patch(NOTIFY) as notify:
        await _push(hass, mock_feed.instances[-1], **SUPPLY_STOPPED)
    assert _sent(mock_client) == []
    notify.assert_not_called()


async def test_nothing_while_extract_not_above_supply(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    await _setup(hass, **{CONF_FIREPLACE: True})
    feed = mock_feed.instances[-1]
    with patch(NOTIFY) as notify:
        await _push(hass, feed, SystemOn="0", Speed_In="10", Speed_Out="08")
        await _push(hass, feed, SystemOn="0", Speed_In="05", Speed_Out="05")
        await _push(hass, feed, SystemOn="0", Speed_In="00", Speed_Out="00")
        await _push(hass, feed, SystemOn="1", Speed_In="04", Speed_Out="04")
    assert _sent(mock_client) == []
    notify.assert_not_called()


async def test_command_not_repeated_on_every_frame(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    """The unit needs a moment; the command goes out again only after the retry time."""
    await _setup(hass, **{CONF_FIREPLACE: True})
    feed = mock_feed.instances[-1]
    with patch(MONOTONIC, return_value=1000.0):
        await _push(hass, feed, **SUPPLY_STOPPED)
        await _push(hass, feed, **SUPPLY_STOPPED)
    assert _sent(mock_client) == [("async_set_extract_stage", 0)]
    with patch(MONOTONIC, return_value=1000.0 + FIREPLACE_RETRY + 1):
        await _push(hass, feed, **SUPPLY_STOPPED)
    assert _sent(mock_client) == [("async_set_extract_stage", 0)] * 2


async def test_failed_command_warns_once_and_retries(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    await _setup(hass, **{CONF_FIREPLACE: True})
    feed = mock_feed.instances[-1]
    mock_client.async_set_extract_stage.side_effect = BayernluftConnectionError("no answer")
    with patch(NOTIFY) as notify:
        with patch(MONOTONIC, return_value=2000.0):
            await _push(hass, feed, **SUPPLY_STOPPED)
        with patch(MONOTONIC, return_value=2000.0 + FIREPLACE_RETRY + 1):
            await _push(hass, feed, **SUPPLY_STOPPED)
        assert mock_client.async_set_extract_stage.await_count == 2
        notify.assert_called_once()
        assert notify.call_args.kwargs["title"] == "Bayernlüfter: fireplace guard failed"
        assert "no answer" in notify.call_args.args[1]

        mock_client.async_set_extract_stage.side_effect = None
        with patch(MONOTONIC, return_value=2000.0 + 2 * FIREPLACE_RETRY + 2):
            await _push(hass, feed, **SUPPLY_STOPPED)
    assert notify.call_count == 2
    assert notify.call_args.kwargs["title"] == "Bayernlüfter: fireplace guard"


async def test_german_text(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    hass.config.language = "de"
    await _setup(hass, **{CONF_FIREPLACE: True})
    with patch(NOTIFY) as notify:
        await _push(hass, mock_feed.instances[-1], **SUPPLY_STOPPED)
    assert notify.call_args.kwargs["title"] == "Bayernlüfter: Feuerstätten-Schutz"
    assert "sofort abgeschaltet" in notify.call_args.args[1]
