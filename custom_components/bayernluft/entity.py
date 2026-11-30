"""Base entities of the Bayernluft integration."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo, format_mac
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .const import DOMAIN, MANUFACTURER, MODEL
from .coordinator import BayernluftConfigEntry


def device_info(entry: BayernluftConfigEntry) -> DeviceInfo:
    """Describe the ventilation unit for the device registry."""
    runtime = entry.runtime_data
    live = runtime.live.data
    mac = entry.unique_id or ""
    return DeviceInfo(
        identifiers={(DOMAIN, mac)},
        connections={(CONNECTION_NETWORK_MAC, format_mac(mac))} if mac else set(),
        manufacturer=MANUFACTURER,
        model=MODEL,
        name=(live.device_name if live else None) or entry.title,
        sw_version=live.fw_wifi if live else None,
        hw_version=live.fw_main if live else None,
        configuration_url=runtime.client.base_url,
    )


class BayernluftEntity[CoordinatorT: DataUpdateCoordinator[Any]](CoordinatorEntity[CoordinatorT]):
    """An entity of one ventilation unit."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: CoordinatorT, entry: BayernluftConfigEntry, key: str) -> None:
        """Initialize the entity; `key` makes the unique ID."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = device_info(entry)
