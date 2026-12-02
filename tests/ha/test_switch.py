"""Tests for the switch "fireplace in the room"."""

from __future__ import annotations

from unittest.mock import MagicMock

from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, SERVICE_TURN_OFF, SERVICE_TURN_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bayernluft.const import CONF_FIREPLACE, DOMAIN

from .conftest import MAC, FakeFeed, make_live


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    entity_id = er.async_get(hass).async_get_entity_id(
        SWITCH_DOMAIN, DOMAIN, f"{MAC}_fireplace_in_room"
    )
    assert entity_id is not None
    return entity_id


async def _switch(hass: HomeAssistant, entity_id: str, service: str) -> None:
    await hass.services.async_call(
        SWITCH_DOMAIN, service, {ATTR_ENTITY_ID: entity_id}, blocking=True
    )


async def test_switch_stores_the_setting(
    hass: HomeAssistant, mock_client: MagicMock, mock_config_entry: MockConfigEntry
) -> None:
    entity_id = await _setup(hass, mock_config_entry)
    assert hass.states.get(entity_id).state == "off"

    await _switch(hass, entity_id, SERVICE_TURN_ON)
    assert mock_config_entry.options[CONF_FIREPLACE] is True
    assert hass.states.get(entity_id).state == "on"
    # the unit runs its own control: nothing to correct
    mock_client.async_set_extract_stage.assert_not_awaited()

    await _switch(hass, entity_id, SERVICE_TURN_OFF)
    assert mock_config_entry.options[CONF_FIREPLACE] is False
    assert hass.states.get(entity_id).state == "off"


async def test_switch_on_lowers_extract_above_supply(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    entity_id = await _setup(hass, mock_config_entry)
    mock_feed.instances[-1].push(make_live(SystemOn="0", Speed_In="07", Speed_Out="09"))
    await hass.async_block_till_done()

    await _switch(hass, entity_id, SERVICE_TURN_ON)
    mock_client.async_set_extract_stage.assert_awaited_once_with(7)


async def test_setting_survives_the_options_form(
    hass: HomeAssistant, mock_client: MagicMock, mock_config_entry: MockConfigEntry
) -> None:
    entity_id = await _setup(hass, mock_config_entry)
    await _switch(hass, entity_id, SERVICE_TURN_ON)

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    await hass.config_entries.options.async_configure(result["flow_id"], {})
    await hass.async_block_till_done()
    assert mock_config_entry.options[CONF_FIREPLACE] is True
