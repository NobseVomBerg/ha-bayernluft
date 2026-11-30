"""Firmware version of the unit (opt-in: compares with the vendor's change list).

Display only: the unit installs updates itself (auto-update on restart or the
"check for update" button in its web interface). Nothing is installed from here.
"""

from __future__ import annotations

from homeassistant.components.update import UpdateEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import BayernluftConfigEntry, BayernluftFirmwareCoordinator
from .entity import BayernluftEntity
from .pybayernluft.firmware import CHANGELIST_URL, firmware_number

KEY = "firmware"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BayernluftConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the firmware entity if the check is enabled; else remove a leftover."""
    runtime = entry.runtime_data
    if runtime.firmware is None:
        registry = er.async_get(hass)
        if entity_id := registry.async_get_entity_id("update", DOMAIN, f"{entry.unique_id}_{KEY}"):
            registry.async_remove(entity_id)
        return
    async_add_entities([BayernluftFirmwareUpdate(runtime.firmware, entry)])


class BayernluftFirmwareUpdate(BayernluftEntity[BayernluftFirmwareCoordinator], UpdateEntity):
    """Installed vs. newest WLAN firmware."""

    _attr_translation_key = "firmware"
    _attr_release_url = CHANGELIST_URL

    def __init__(
        self, coordinator: BayernluftFirmwareCoordinator, entry: BayernluftConfigEntry
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator, entry, KEY)
        self._entry = entry

    async def async_added_to_hass(self) -> None:
        """Also follow the live data, which carries the installed version."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self._entry.runtime_data.live.async_add_listener(self.async_write_ha_state)
        )

    @property
    def installed_version(self) -> str | None:
        """Firmware running on the unit."""
        live = self._entry.runtime_data.live.data
        return live.fw_wifi if live else None

    @property
    def latest_version(self) -> str | None:
        """Newest firmware in the vendor's change list."""
        return self.coordinator.data or self.installed_version

    def version_is_newer(self, latest_version: str, installed_version: str) -> bool:
        """Compare the numeric parts of WSCR versions."""
        latest = firmware_number(latest_version)
        installed = firmware_number(installed_version)
        if latest is None or installed is None:
            return latest_version != installed_version
        return latest > installed
