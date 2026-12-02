"""Tests for split operation: the action, its guards and the frost guard."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from homeassistant.components.number import ATTR_VALUE, SERVICE_SET_VALUE
from homeassistant.components.number import DOMAIN as NUMBER_DOMAIN
from homeassistant.const import ATTR_CONFIG_ENTRY_ID, ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bayernluft.const import (
    ATTR_EXTRACT,
    ATTR_SUPPLY,
    CONF_FIREPLACE,
    CONF_FROST_GUARD,
    CONF_ROOM_MIN_TEMP,
    DOMAIN,
    SERVICE_SET_SPLIT_STAGES,
)

from .conftest import MAC, FakeFeed, entry_data, make_live

SPLIT_OFF = {"SystemOn": "0", "Speed_In": "09", "Speed_Out": "08"}


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _entry(**options: float) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN, title="Bayernluefter_Test", unique_id=MAC, data=entry_data(), options=options
    )


def _record(client: MagicMock) -> list[tuple[str, object]]:
    """Record the order of the commands sent to the client."""
    sent: list[tuple[str, object]] = []
    for name in ("async_set_power", "async_set_supply_stage", "async_set_extract_stage"):

        async def _command(value: object, _name: str = name) -> None:
            sent.append((_name, value))

        getattr(client, name).side_effect = _command
    return sent


async def _split(hass: HomeAssistant, entry: MockConfigEntry, supply: int, extract: int) -> None:
    await hass.services.async_call(
        DOMAIN,
        SERVICE_SET_SPLIT_STAGES,
        {ATTR_CONFIG_ENTRY_ID: entry.entry_id, ATTR_SUPPLY: supply, ATTR_EXTRACT: extract},
        blocking=True,
    )


async def test_split_from_control_on(
    hass: HomeAssistant, mock_client: MagicMock, mock_config_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_config_entry)
    sent = _record(mock_client)
    await _split(hass, mock_config_entry, 9, 8)
    assert sent == [
        ("async_set_power", False),
        ("async_set_supply_stage", 9),
        ("async_set_extract_stage", 8),
    ]


async def test_split_lowering_sets_extract_first(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    mock_feed.instances[-1].push(make_live(**SPLIT_OFF))
    await hass.async_block_till_done()
    sent = _record(mock_client)
    # running 9/8; supply first would pass 5/8 (extract above supply) on the way
    await _split(hass, mock_config_entry, 5, 4)
    assert sent == [("async_set_extract_stage", 4), ("async_set_supply_stage", 5)]


async def test_fireplace_refuses_extract_above_supply(
    hass: HomeAssistant, mock_client: MagicMock
) -> None:
    entry = _entry(**{CONF_FIREPLACE: True})
    await _setup(hass, entry)
    with pytest.raises(ServiceValidationError) as err:
        await _split(hass, entry, 5, 6)
    assert err.value.translation_key == "extract_above_supply"
    mock_client.async_set_power.assert_not_awaited()
    mock_client.async_set_extract_stage.assert_not_awaited()
    await _split(hass, entry, 6, 6)
    mock_client.async_set_extract_stage.assert_awaited_once_with(6)


async def test_split_allowed_in_the_cold(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    """The integration takes over the frost protection, so the cold is no reason to refuse."""
    await _setup(hass, mock_config_entry)
    mock_feed.instances[-1].push(make_live(Temp_Fresh="-8,0"))
    await hass.async_block_till_done()
    await _split(hass, mock_config_entry, 9, 8)
    mock_client.async_set_supply_stage.assert_awaited_once_with(9)


async def test_split_unknown_entry(
    hass: HomeAssistant, mock_client: MagicMock, mock_config_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_config_entry)
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            DOMAIN,
            SERVICE_SET_SPLIT_STAGES,
            {ATTR_CONFIG_ENTRY_ID: "nope", ATTR_SUPPLY: 5, ATTR_EXTRACT: 4},
            blocking=True,
        )
    assert err.value.translation_key == "entry_not_loaded"


async def test_frost_takeover_runs_the_frost_fan(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    mock_feed.instances[-1].push(make_live(**SPLIT_OFF, Temp_Fresh="-2,0"))
    await hass.async_block_till_done()
    mock_client.async_set_antifreeze_output.assert_awaited_once_with(5)
    mock_client.async_set_power.assert_not_awaited()

    # the frost fan runs: the flag says who protects the exchanger
    mock_feed.instances[-1].push(make_live(**SPLIT_OFF, Temp_Fresh="-0,5", Speed_AntiFreeze="05"))
    await hass.async_block_till_done()
    entity_id = entity_registry.async_get_entity_id(
        "binary_sensor", DOMAIN, f"{MAC}_frost_takeover"
    )
    assert entity_id is not None
    assert hass.states.get(entity_id).state == "on"


async def test_frost_takeover_emergency(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    mock_config_entry.runtime_data.live.frost.emergency_after = 0
    cold_at_max = make_live(**SPLIT_OFF, Temp_Fresh="-4,0", Speed_AntiFreeze="50")
    with patch(
        "custom_components.bayernluft.coordinator.persistent_notification.async_create"
    ) as notify:
        mock_feed.instances[-1].push(cold_at_max)  # starts the timer
        mock_feed.instances[-1].push(cold_at_max)  # timer over: control back on
        await hass.async_block_till_done()
    mock_client.async_set_power.assert_awaited_once_with(True)
    notify.assert_called_once()


@pytest.mark.parametrize(
    "changes",
    [
        {**SPLIT_OFF, "Temp_Fresh": "3,0"},  # warm enough
        {"SystemOn": "1", "Temp_Fresh": "-5,0"},  # control on: the unit protects itself
        {"SystemOn": "0", "Speed_In": "00", "Speed_Out": "00", "Temp_Fresh": "-5,0"},  # all off
    ],
)
async def test_frost_takeover_stays_quiet(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
    changes: dict[str, str],
) -> None:
    await _setup(hass, mock_config_entry)
    mock_feed.instances[-1].push(make_live(**changes))
    await hass.async_block_till_done()
    mock_client.async_set_antifreeze_output.assert_not_awaited()
    mock_client.async_set_power.assert_not_awaited()


async def test_frost_takeover_switched_off(
    hass: HomeAssistant, mock_client: MagicMock, mock_feed: type[FakeFeed]
) -> None:
    entry = _entry(**{CONF_FROST_GUARD: False})
    await _setup(hass, entry)
    mock_feed.instances[-1].push(make_live(**SPLIT_OFF, Temp_Fresh="-5,0"))
    await hass.async_block_till_done()
    mock_client.async_set_antifreeze_output.assert_not_awaited()
    mock_client.async_set_power.assert_not_awaited()


async def test_room_too_cold(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    entity_id = entity_registry.async_get_entity_id("binary_sensor", DOMAIN, f"{MAC}_room_too_cold")
    assert entity_id is not None
    assert hass.states.get(entity_id).state == "off"
    # measured values reach the entities at most every 30 s; the warning itself is immediate
    mock_config_entry.runtime_data.live.measurement_interval = 0
    with patch(
        "custom_components.bayernluft.coordinator.persistent_notification.async_create"
    ) as notify:
        mock_feed.instances[-1].push(make_live(Temp_Out="9,5"))
        mock_feed.instances[-1].push(make_live(Temp_Out="9,4"))  # warned once only
        await hass.async_block_till_done()
    notify.assert_called_once()
    assert hass.states.get(entity_id).state == "on"


async def test_room_warning_off(
    hass: HomeAssistant, entity_registry: er.EntityRegistry, mock_client: MagicMock
) -> None:
    entry = _entry(**{CONF_ROOM_MIN_TEMP: 0})
    await _setup(hass, entry)
    assert (
        entity_registry.async_get_entity_id("binary_sensor", DOMAIN, f"{MAC}_room_too_cold") is None
    )


async def test_number_fireplace_guard(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
) -> None:
    entry = _entry(**{CONF_FIREPLACE: True})
    await _setup(hass, entry)
    entity_id = entity_registry.async_get_entity_id(
        NUMBER_DOMAIN, DOMAIN, f"{MAC}_extract_stage_manual"
    )
    assert entity_id is not None
    entity_registry.async_update_entity(entity_id, disabled_by=None)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    mock_client.async_get_live.return_value = make_live(**SPLIT_OFF)
    mock_feed.instances[-1].push(make_live(**SPLIT_OFF))
    await hass.async_block_till_done()

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            NUMBER_DOMAIN,
            SERVICE_SET_VALUE,
            {ATTR_ENTITY_ID: entity_id, ATTR_VALUE: 10},
            blocking=True,
        )
    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: entity_id, ATTR_VALUE: 9},
        blocking=True,
    )
    mock_client.async_set_extract_stage.assert_awaited_once_with(9)
