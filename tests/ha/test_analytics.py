"""Tests for the analytics sensors, their storage and the firmware entity."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bayernluft.const import CONF_FIRMWARE_CHECK, DOMAIN

from .conftest import MAC, FakeFeed, entry_data, make_live

STORE_KEY = "bayernluft.{}.analytics"


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _state(hass: HomeAssistant, registry: er.EntityRegistry, platform: str, key: str) -> str:
    entity_id = registry.async_get_entity_id(platform, DOMAIN, f"{MAC}_{key}")
    assert entity_id is not None, key
    return hass.states.get(entity_id).state


async def test_analytics_sensors_exist(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    assert _state(hass, entity_registry, "sensor", "water_removed") == "0.0"
    assert _state(hass, entity_registry, "sensor", "water_added") == "0.0"
    assert _state(hass, entity_registry, "sensor", "heat_recovered") == "0.0"
    # No flow learned yet: power and flow are unknown.
    assert _state(hass, entity_registry, "sensor", "heat_recovery_power") == "unknown"
    assert _state(hass, entity_registry, "sensor", "air_flow") == "unknown"


async def test_no_analytics_without_humidity_sensors(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=MAC, data=entry_data(humidity=False))
    await _setup(hass, entry)
    for key in ("water_removed", "heat_recovered", "air_flow"):
        assert entity_registry.async_get_entity_id("sensor", DOMAIN, f"{MAC}_{key}") is None


async def test_water_integrated_and_stored(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    clock = [1000.0]
    with patch("custom_components.bayernluft.coordinator.monotonic", side_effect=lambda: clock[0]):
        await _setup(hass, mock_config_entry)
        feed = mock_feed.instances[-1]
        # -8640 g/24h = 0.1 g/s
        clock[0] += 1
        feed.push(make_live(Humidity_Transport="-8640"))
        clock[0] += 30
        feed.push(make_live(Humidity_Transport="-8640"))
        await hass.async_block_till_done()
    assert _state(hass, entity_registry, "sensor", "water_removed") == "0.003"

    await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    stored = hass_storage[STORE_KEY.format(mock_config_entry.entry_id)]["data"]
    assert stored["water_removed_g"] == 3.0

    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert _state(hass, entity_registry, "sensor", "water_removed") == "0.003"


async def test_storage_removed_with_entry(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)
    await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    key = STORE_KEY.format(mock_config_entry.entry_id)
    assert key in hass_storage
    await hass.config_entries.async_remove(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert key not in hass_storage


# --- firmware ------------------------------------------------------------------------


def _entry_with_firmware_check(enabled: bool) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Bayernluefter_Test",
        unique_id=MAC,
        data=entry_data(),
        options={CONF_FIRMWARE_CHECK: enabled},
    )


async def test_no_firmware_entity_by_default(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    with patch(
        "custom_components.bayernluft.coordinator.async_get_latest_firmware", AsyncMock()
    ) as fetch:
        await _setup(hass, mock_config_entry)
    fetch.assert_not_awaited()
    assert entity_registry.async_get_entity_id("update", DOMAIN, f"{MAC}_firmware") is None


async def test_firmware_update_available(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
) -> None:
    with patch(
        "custom_components.bayernluft.coordinator.async_get_latest_firmware",
        AsyncMock(return_value="WSCR264700"),
    ):
        await _setup(hass, _entry_with_firmware_check(True))
    entity_id = entity_registry.async_get_entity_id("update", DOMAIN, f"{MAC}_firmware")
    state = hass.states.get(entity_id)
    assert state.state == "on"
    assert state.attributes["installed_version"] == "WSCR264602"
    assert state.attributes["latest_version"] == "WSCR264700"


async def test_firmware_up_to_date(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
) -> None:
    with patch(
        "custom_components.bayernluft.coordinator.async_get_latest_firmware",
        AsyncMock(return_value="WSCR264602"),
    ):
        await _setup(hass, _entry_with_firmware_check(True))
    entity_id = entity_registry.async_get_entity_id("update", DOMAIN, f"{MAC}_firmware")
    assert hass.states.get(entity_id).state == "off"


async def test_firmware_entity_removed_when_check_turned_off(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_client: MagicMock,
) -> None:
    entry = _entry_with_firmware_check(True)
    with patch(
        "custom_components.bayernluft.coordinator.async_get_latest_firmware",
        AsyncMock(return_value="WSCR264602"),
    ):
        await _setup(hass, entry)
        assert entity_registry.async_get_entity_id("update", DOMAIN, f"{MAC}_firmware")
        hass.config_entries.async_update_entry(entry, options={CONF_FIRMWARE_CHECK: False})
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    assert entity_registry.async_get_entity_id("update", DOMAIN, f"{MAC}_firmware") is None
