"""Base entities of the Bayernluft integration."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo, format_mac
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .const import DOMAIN, MANUFACTURER, MODEL
from .coordinator import BayernluftConfigEntry, BayernluftLiveCoordinator
from .pybayernluft import BayernluftAuthError, BayernluftClient, BayernluftError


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


async def async_send_commands(
    coordinator: BayernluftLiveCoordinator, *commands: Callable[[], Awaitable[None]]
) -> None:
    """Send commands in order, then read the result back at once."""
    # the owner's choice wins over a pending restore after an interruption
    coordinator.async_user_command()
    try:
        for command in commands:
            await command()
    except BayernluftAuthError as err:
        coordinator.config_entry.async_start_reauth(coordinator.hass)
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="invalid_auth") from err
    except BayernluftError as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="command_failed",
            translation_placeholders={"error": str(err)},
        ) from err
    await coordinator.async_request_refresh()


class BayernluftControlEntity(BayernluftEntity[BayernluftLiveCoordinator]):
    """An entity that sends commands to the unit."""

    @property
    def client(self) -> BayernluftClient:
        """The client of the unit."""
        return self.coordinator.client

    async def async_send(self, *commands: Callable[[], Awaitable[None]]) -> None:
        """Send commands in order, then read the result back at once."""
        await async_send_commands(self.coordinator, *commands)
