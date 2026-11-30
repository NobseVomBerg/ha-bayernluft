"""Tests for setting up and unloading a config entry."""

from __future__ import annotations

from unittest.mock import MagicMock

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bayernluft.const import DOMAIN
from custom_components.bayernluft.pybayernluft import (
    BayernluftAuthError,
    BayernluftConnectionError,
    BayernluftResponseError,
)

from .conftest import HOST, MAC, FakeFeed, make_live


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_setup_and_unload(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.LOADED
    feed = mock_feed.instances[0]
    assert feed.running
    assert feed.kwargs["use_websocket"] is True

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, MAC), mock_config_entry.entry_id
    )
    assert device is not None
    assert device.name == "Bayernluefter_Test"
    assert device.sw_version == "WSCR264602"
    assert device.hw_version == "Rev2.1"
    assert device.configuration_url == f"http://{HOST}"

    await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED
    assert feed.stopped


async def test_setup_retry_when_unreachable(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_client.async_get_live.side_effect = BayernluftConnectionError("down")
    await _setup(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_auth_failed_starts_reauth(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_client.async_get_live.side_effect = BayernluftAuthError("password")
    await _setup(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert any(flow["context"]["source"] == "reauth" for flow in flows)


async def test_setup_wrong_device(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_client.async_get_live.return_value = make_live(MAC="0242AC110002")
    await _setup(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_no_operating_hours_on_old_firmware(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_client.async_get_operating_hours.side_effect = BayernluftResponseError("404")
    await _setup(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert entity_registry.async_get_entity_id("sensor", DOMAIN, f"{MAC}_operating_hours") is None


async def test_operating_hours_unreachable_at_start(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_client.async_get_operating_hours.side_effect = BayernluftConnectionError("blip")
    await _setup(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.LOADED
    entity_id = entity_registry.async_get_entity_id("sensor", DOMAIN, f"{MAC}_operating_hours")
    assert entity_id is not None
    assert hass.states.get(entity_id).state == "unavailable"
