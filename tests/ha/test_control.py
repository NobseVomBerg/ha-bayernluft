"""Tests for the fan, number and button entities and the frost risk warning."""

from __future__ import annotations

from unittest.mock import MagicMock, call

import pytest
from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN
from homeassistant.components.button import SERVICE_PRESS
from homeassistant.components.fan import (
    ATTR_PERCENTAGE,
    ATTR_PRESET_MODE,
    SERVICE_SET_PERCENTAGE,
    SERVICE_SET_PRESET_MODE,
)
from homeassistant.components.fan import (
    DOMAIN as FAN_DOMAIN,
)
from homeassistant.components.number import (
    ATTR_VALUE,
    SERVICE_SET_VALUE,
)
from homeassistant.components.number import (
    DOMAIN as NUMBER_DOMAIN,
)
from homeassistant.const import ATTR_ENTITY_ID, SERVICE_TURN_OFF, SERVICE_TURN_ON
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bayernluft.const import DOMAIN
from custom_components.bayernluft.pybayernluft import (
    BayernluftAuthError,
    BayernluftConnectionError,
)

from .conftest import MAC, FakeFeed, make_live


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _entity_id(registry: er.EntityRegistry, platform: str, key: str) -> str:
    entity_id = registry.async_get_entity_id(platform, DOMAIN, f"{MAC}_{key}")
    assert entity_id is not None, key
    return entity_id


async def _enable(
    hass: HomeAssistant, registry: er.EntityRegistry, entry: MockConfigEntry, entity_ids: list[str]
) -> None:
    for entity_id in entity_ids:
        registry.async_update_entity(entity_id, disabled_by=None)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()


def _push(_hass: HomeAssistant, feed: type[FakeFeed], **changes: str) -> None:
    feed.instances[-1].push(make_live(**changes))


# --- fan -----------------------------------------------------------------------------


async def test_fan_state(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    state = hass.states.get(_entity_id(entity_registry, FAN_DOMAIN, "ventilation"))
    assert state.state == "on"
    assert state.attributes[ATTR_PERCENTAGE] == 40
    assert state.attributes[ATTR_PRESET_MODE] == "auto"
    assert state.attributes["preset_modes"] == ["auto"]


async def test_fan_state_frozen_and_off(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    entity_id = _entity_id(entity_registry, FAN_DOMAIN, "ventilation")

    _push(hass, mock_feed, SpeedFrozen="1", Speed_In="06", Speed_Out="06")
    await hass.async_block_till_done()
    state = hass.states.get(entity_id)
    assert state.attributes[ATTR_PERCENTAGE] == 60
    assert state.attributes[ATTR_PRESET_MODE] is None

    _push(hass, mock_feed, SystemOn="0", Speed_In="00", Speed_Out="00")
    await hass.async_block_till_done()
    state = hass.states.get(entity_id)
    assert state.state == "off"
    assert state.attributes[ATTR_PERCENTAGE] == 0


async def test_fan_turn_off(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    reads_before = mock_client.async_get_live.await_count
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: _entity_id(entity_registry, FAN_DOMAIN, "ventilation")},
        blocking=True,
    )
    mock_client.async_set_power.assert_awaited_once_with(False)
    # the result is read back at once
    assert mock_client.async_get_live.await_count == reads_before + 1


async def test_fan_set_percentage_while_on(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PERCENTAGE,
        {
            ATTR_ENTITY_ID: _entity_id(entity_registry, FAN_DOMAIN, "ventilation"),
            ATTR_PERCENTAGE: 70,
        },
        blocking=True,
    )
    mock_client.async_set_power.assert_not_awaited()
    mock_client.async_set_stage.assert_awaited_once_with(7)


@pytest.mark.parametrize(("percentage", "stage"), [(1, 1), (10, 1), (11, 2), (35, 4), (100, 10)])
async def test_fan_percentage_to_stage(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
    percentage: int,
    stage: int,
) -> None:
    await _setup(hass, mock_config_entry)
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PERCENTAGE,
        {
            ATTR_ENTITY_ID: _entity_id(entity_registry, FAN_DOMAIN, "ventilation"),
            ATTR_PERCENTAGE: percentage,
        },
        blocking=True,
    )
    mock_client.async_set_stage.assert_awaited_once_with(stage)


async def test_fan_set_percentage_while_off_switches_on_first(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    _push(hass, mock_feed, SystemOn="0", Speed_In="00", Speed_Out="00")
    await hass.async_block_till_done()

    order = MagicMock()
    order.attach_mock(mock_client.async_set_power, "power")
    order.attach_mock(mock_client.async_set_stage, "stage")
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PERCENTAGE,
        {
            ATTR_ENTITY_ID: _entity_id(entity_registry, FAN_DOMAIN, "ventilation"),
            ATTR_PERCENTAGE: 30,
        },
        blocking=True,
    )
    assert order.mock_calls == [call.power(True), call.stage(3)]


async def test_fan_set_percentage_zero_turns_off(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PERCENTAGE,
        {
            ATTR_ENTITY_ID: _entity_id(entity_registry, FAN_DOMAIN, "ventilation"),
            ATTR_PERCENTAGE: 0,
        },
        blocking=True,
    )
    mock_client.async_set_power.assert_awaited_once_with(False)
    mock_client.async_set_stage.assert_not_awaited()


async def test_fan_preset_auto(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {
            ATTR_ENTITY_ID: _entity_id(entity_registry, FAN_DOMAIN, "ventilation"),
            ATTR_PRESET_MODE: "auto",
        },
        blocking=True,
    )
    mock_client.async_release_automatic.assert_awaited_once()
    mock_client.async_set_power.assert_not_awaited()


async def test_fan_turn_on_while_off(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    _push(hass, mock_feed, SystemOn="0", Speed_In="00", Speed_Out="00")
    await hass.async_block_till_done()
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: _entity_id(entity_registry, FAN_DOMAIN, "ventilation")},
        blocking=True,
    )
    mock_client.async_set_power.assert_awaited_once_with(True)
    mock_client.async_set_stage.assert_not_awaited()


async def test_command_errors(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    entity_id = _entity_id(entity_registry, FAN_DOMAIN, "ventilation")

    mock_client.async_set_power.side_effect = BayernluftConnectionError("down")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            FAN_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: entity_id}, blocking=True
        )

    mock_client.async_set_power.side_effect = BayernluftAuthError("password")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            FAN_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: entity_id}, blocking=True
        )
    await hass.async_block_till_done()
    flows = hass.config_entries.flow.async_progress()
    assert any(flow["context"]["source"] == "reauth" for flow in flows)


# --- numbers ---------------------------------------------------------------------------


async def test_numbers_disabled_by_default(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    for key in ("supply_stage_manual", "extract_stage_manual", "antifreeze_output_manual"):
        entry = entity_registry.async_get(_entity_id(entity_registry, NUMBER_DOMAIN, key))
        assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION


async def test_number_refused_while_control_on(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    entity_id = _entity_id(entity_registry, NUMBER_DOMAIN, "supply_stage_manual")
    await _enable(hass, entity_registry, mock_config_entry, [entity_id])
    assert hass.states.get(entity_id).state == "4.0"

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            NUMBER_DOMAIN,
            SERVICE_SET_VALUE,
            {ATTR_ENTITY_ID: entity_id, ATTR_VALUE: 3},
            blocking=True,
        )
    mock_client.async_set_supply_stage.assert_not_awaited()


async def test_numbers_while_control_off(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    ids = {
        key: _entity_id(entity_registry, NUMBER_DOMAIN, key)
        for key in ("supply_stage_manual", "extract_stage_manual", "antifreeze_output_manual")
    }
    await _enable(hass, entity_registry, mock_config_entry, list(ids.values()))
    # after each command the integration reads the unit back: it stays off
    mock_client.async_get_live.return_value = make_live(SystemOn="0")
    _push(hass, mock_feed, SystemOn="0")
    await hass.async_block_till_done()

    for key, value in (
        ("supply_stage_manual", 3),
        ("extract_stage_manual", 5),
        ("antifreeze_output_manual", 15),
    ):
        await hass.services.async_call(
            NUMBER_DOMAIN,
            SERVICE_SET_VALUE,
            {ATTR_ENTITY_ID: ids[key], ATTR_VALUE: value},
            blocking=True,
        )
    mock_client.async_set_supply_stage.assert_awaited_once_with(3)
    mock_client.async_set_extract_stage.assert_awaited_once_with(5)
    mock_client.async_set_antifreeze_output.assert_awaited_once_with(15)


# --- buttons ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("key", "method"),
    [("timer", "async_press_timer"), ("release_automatic", "async_release_automatic")],
)
async def test_buttons(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
    key: str,
    method: str,
) -> None:
    await _setup(hass, mock_config_entry)
    await hass.services.async_call(
        BUTTON_DOMAIN,
        SERVICE_PRESS,
        {ATTR_ENTITY_ID: _entity_id(entity_registry, BUTTON_DOMAIN, key)},
        blocking=True,
    )
    getattr(mock_client, method).assert_awaited_once()


async def test_sync_time_button_disabled_by_default(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    entry = entity_registry.async_get(_entity_id(entity_registry, BUTTON_DOMAIN, "sync_time"))
    assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION


# --- frost risk ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({}, "off"),
        ({"SystemOn": "0", "Speed_In": "00", "Speed_Out": "00", "Temp_Fresh": "-5,0"}, "off"),
        ({"SystemOn": "0", "Speed_In": "03", "Speed_Out": "03", "Temp_Fresh": "8,0"}, "off"),
        # the integration takes over the frost protection (default): no risk yet
        ({"SystemOn": "0", "Speed_In": "03", "Speed_Out": "03", "Temp_Fresh": "1,5"}, "off"),
        # ... unless even the full frost output is not enough
        (
            {
                "SystemOn": "0",
                "Speed_In": "03",
                "Speed_Out": "03",
                "Temp_Fresh": "-3,0",
                "Speed_AntiFreeze": "50",
            },
            "on",
        ),
        ({"SystemOn": "1", "Speed_In": "03", "Speed_Out": "03", "Temp_Fresh": "-5,0"}, "off"),
    ],
)
async def test_frost_risk(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
    changes: dict[str, str],
    expected: str,
) -> None:
    await _setup(hass, mock_config_entry)
    if changes:
        _push(hass, mock_feed, **changes)
        await hass.async_block_till_done()
    entity_id = _entity_id(entity_registry, "binary_sensor", "frost_risk")
    assert hass.states.get(entity_id).state == expected
