"""Tests for the sensors and binary sensors."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bayernluft.const import DOMAIN
from custom_components.bayernluft.pybayernluft import (
    BayernluftAuthError,
    BayernluftConnectionError,
    FeedState,
)

from .conftest import MAC, FakeFeed, entry_data, make_live


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _state(hass: HomeAssistant, registry: er.EntityRegistry, platform: str, key: str) -> str:
    entity_id = registry.async_get_entity_id(platform, DOMAIN, f"{MAC}_{key}")
    assert entity_id is not None, key
    state = hass.states.get(entity_id)
    assert state is not None, key
    return state.state


@pytest.mark.parametrize(
    ("platform", "key", "expected"),
    [
        ("sensor", "temperature_outdoor", "5.0"),
        ("sensor", "temperature_supply", "13.9"),
        ("sensor", "temperature_extract", "16.9"),
        ("sensor", "humidity_supply", "49.6"),
        ("sensor", "humidity_extract", "42.3"),
        ("sensor", "absolute_humidity_supply", "6.0"),
        ("sensor", "absolute_humidity_extract", "6.1"),
        ("sensor", "humidity_transport", "-26.0"),
        ("sensor", "heat_recovery", "75.3"),
        ("sensor", "fan_stage", "4"),
        ("sensor", "fan_stage_supply", "4"),
        ("sensor", "fan_stage_extract", "4"),
        ("sensor", "operating_mode", "Behaglichkeitsmode"),
        ("sensor", "operating_hours", "1.0"),
        ("sensor", "connection", "connecting"),
        ("binary_sensor", "regulation", "on"),
        ("binary_sensor", "frost_protection", "off"),
        ("binary_sensor", "defrost", "off"),
        ("binary_sensor", "stage_frozen", "off"),
        ("binary_sensor", "timer", "off"),
        ("binary_sensor", "cross_ventilation", "off"),
        ("binary_sensor", "landlord_mode", "off"),
    ],
)
async def test_states_of_full_unit(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
    platform: str,
    key: str,
    expected: str,
) -> None:
    await _setup(hass, mock_config_entry)
    assert _state(hass, entity_registry, platform, key) == expected


async def test_disabled_by_default(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    for key in ("signal_strength", "antifreeze_output", "operating_hours_stage_4"):
        entity_id = entity_registry.async_get_entity_id("sensor", DOMAIN, f"{MAC}_{key}")
        assert entity_id is not None, key
        assert (
            entity_registry.async_get(entity_id).disabled_by is er.RegistryEntryDisabler.INTEGRATION
        )


async def test_unit_without_humidity_sensors(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=MAC, data=entry_data(humidity=False))
    await _setup(hass, entry)
    for key in (
        "humidity_supply",
        "humidity_extract",
        "absolute_humidity_supply",
        "absolute_humidity_extract",
        "humidity_transport",
    ):
        assert entity_registry.async_get_entity_id("sensor", DOMAIN, f"{MAC}_{key}") is None
    assert entity_registry.async_get_entity_id("sensor", DOMAIN, f"{MAC}_temperature_supply")


async def test_state_change_passed_on_at_once(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    feed = mock_feed.instances[0]
    feed.push(make_live(SystemOn="0", Temp_In="20,0"))
    await hass.async_block_till_done()
    assert _state(hass, entity_registry, "binary_sensor", "regulation") == "off"
    assert _state(hass, entity_registry, "sensor", "temperature_supply") == "20.0"
    assert _state(hass, entity_registry, "sensor", "connection") == "websocket"


async def test_measurements_throttled(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    clock = [1000.0]
    with patch("custom_components.bayernluft.coordinator.monotonic", side_effect=lambda: clock[0]):
        await _setup(hass, mock_config_entry)
        feed = mock_feed.instances[0]

        clock[0] += 5
        feed.push(make_live(Temp_In="14,5"))
        await hass.async_block_till_done()
        assert _state(hass, entity_registry, "sensor", "temperature_supply") == "13.9"

        clock[0] += 30
        feed.push(make_live(Temp_In="14,7"))
        await hass.async_block_till_done()
        assert _state(hass, entity_registry, "sensor", "temperature_supply") == "14.7"


async def test_offline_makes_entities_unavailable(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    feed = mock_feed.instances[0]
    feed.set_state(FeedState.OFFLINE, BayernluftConnectionError("down"))
    await hass.async_block_till_done()
    assert _state(hass, entity_registry, "sensor", "temperature_supply") == "unavailable"
    assert _state(hass, entity_registry, "sensor", "connection") == "offline"

    feed.set_state(FeedState.POLLING)
    feed.push(make_live())
    await hass.async_block_till_done()
    assert _state(hass, entity_registry, "sensor", "temperature_supply") == "13.9"


async def test_auth_error_starts_reauth(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    mock_feed.instances[0].set_state(FeedState.OFFLINE, BayernluftAuthError("password"))
    await hass.async_block_till_done()
    flows = hass.config_entries.flow.async_progress()
    assert any(flow["context"]["source"] == "reauth" for flow in flows)


async def test_firmware_update_reaches_device_registry(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    from homeassistant.helpers import device_registry as dr  # noqa: PLC0415

    await _setup(hass, mock_config_entry)
    mock_feed.instances[0].push(make_live(FW_WiFi="WSCR264700", SystemOn="0"))
    await hass.async_block_till_done()
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, MAC), mock_config_entry.entry_id
    )
    assert device.sw_version == "WSCR264700"
