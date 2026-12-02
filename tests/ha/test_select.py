"""Tests for the operating mode select."""

from __future__ import annotations

from unittest.mock import MagicMock

from homeassistant.components.select import ATTR_OPTION, SERVICE_SELECT_OPTION
from homeassistant.components.select import DOMAIN as SELECT_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bayernluft.const import DOMAIN
from custom_components.bayernluft.select import option_from_text

from .conftest import MAC, FakeFeed, entry_data, make_live


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def test_option_from_text() -> None:
    assert option_from_text("Behaglichkeitsmode") == "comfort"
    assert option_from_text("Kellermode") == "basement"
    assert option_from_text("Zeitgesteuert") == "timed"
    assert option_from_text("???") is None
    assert option_from_text(None) is None


async def test_select_shows_and_switches_the_mode(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    entity_id = entity_registry.async_get_entity_id(SELECT_DOMAIN, DOMAIN, f"{MAC}_system_mode")
    assert entity_id is not None
    state = hass.states.get(entity_id)
    assert state.state == "comfort"
    assert state.attributes["options"] == ["comfort", "basement", "timed"]

    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {ATTR_ENTITY_ID: entity_id, ATTR_OPTION: "basement"},
        blocking=True,
    )
    mock_client.async_set_system_mode.assert_awaited_once_with(1)

    mock_feed.instances[-1].push(make_live(SystemMode="Kellermode"))
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == "basement"


async def test_no_select_without_humidity_sensors(
    hass: HomeAssistant, entity_registry: er.EntityRegistry, mock_client: MagicMock
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN, title="Bayernluefter_Test", unique_id=MAC, data=entry_data(humidity=False)
    )
    await _setup(hass, entry)
    assert entity_registry.async_get_entity_id(SELECT_DOMAIN, DOMAIN, f"{MAC}_system_mode") is None
