"""Coordinators of the Bayernluft integration.

The live coordinator does not poll on its own: a LiveFeed (WebSocket push with
HTTP fallback) delivers data, and the coordinator passes it on to the entities.
Changes of states (on/off, mode, stages, flags) are passed on at once; measured
values at most every `measurement_interval` seconds, to keep the recorder small.
"""

from __future__ import annotations

from dataclasses import dataclass
from time import monotonic
from typing import override

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    ANALYTICS_SAVE_DELAY,
    CONF_MEASUREMENT_INTERVAL,
    CONF_POLL_INTERVAL,
    CONF_USE_WEBSOCKET,
    DEFAULT_MEASUREMENT_INTERVAL,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_USE_WEBSOCKET,
    DOMAIN,
    FIRMWARE_UPDATE_INTERVAL,
    HOURS_UPDATE_INTERVAL,
    LOGGER,
    STORAGE_VERSION,
)
from .pybayernluft import (
    BayernluftAuthError,
    BayernluftClient,
    BayernluftError,
    Capabilities,
    FeedState,
    LiveData,
    LiveFeed,
    OperatingHours,
)
from .pybayernluft.analytics import Analytics
from .pybayernluft.firmware import async_get_latest_firmware

type BayernluftConfigEntry = ConfigEntry[BayernluftRuntimeData]

# Values whose change is passed on immediately.
DISCRETE_FIELDS: tuple[str, ...] = (
    "system_on",
    "system_mode",
    "speed",
    "speed_in",
    "speed_out",
    "speed_antifreeze",
    "frost_protection",
    "defrost",
    "speed_frozen",
    "timer_active",
    "cross_ventilation",
    "landlord_mode",
)


@dataclass
class BayernluftRuntimeData:
    """Everything a loaded config entry needs."""

    client: BayernluftClient
    live: BayernluftLiveCoordinator
    hours: BayernluftHoursCoordinator | None
    capabilities: Capabilities
    firmware: BayernluftFirmwareCoordinator | None = None


def discrete_changed(old: LiveData, new: LiveData) -> bool:
    """Return True if any state value differs between two data sets."""
    return any(getattr(old, name) != getattr(new, name) for name in DISCRETE_FIELDS)


class BayernluftLiveCoordinator(DataUpdateCoordinator[LiveData]):
    """Hand live data from the device's feed to the entities."""

    config_entry: BayernluftConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: BayernluftConfigEntry,
        client: BayernluftClient,
        initial: LiveData,
    ) -> None:
        """Initialize the coordinator with the data read during setup."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN} {client.host}",
            update_interval=None,
        )
        options = config_entry.options
        self.client = client
        self.measurement_interval = float(
            options.get(CONF_MEASUREMENT_INTERVAL, DEFAULT_MEASUREMENT_INTERVAL)
        )
        self.feed = LiveFeed(
            client,
            self._handle_data,
            self._handle_state,
            use_websocket=options.get(CONF_USE_WEBSOCKET, DEFAULT_USE_WEBSOCKET),
            poll_interval=float(options.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL)),
        )
        self.feed_state: FeedState | None = None
        self.data = initial
        self._last_publish = monotonic()
        self._firmware = initial.fw_wifi
        self.analytics = Analytics()
        self._store: Store[dict] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{config_entry.entry_id}.analytics"
        )
        self._save_scheduled = False

    async def async_load_analytics(self) -> None:
        """Restore the running totals from the last run."""
        self.analytics = Analytics.from_dict(await self._store.async_load())

    async def async_save_analytics(self) -> None:
        """Write the running totals now."""
        await self._store.async_save(self.analytics.to_dict())

    def _analytics_to_save(self) -> dict:
        self._save_scheduled = False
        return self.analytics.to_dict()

    @callback
    def _schedule_save(self) -> None:
        # Store.async_delay_save postpones a pending write on every call, so
        # only one write is scheduled at a time.
        if not self._save_scheduled:
            self._save_scheduled = True
            self._store.async_delay_save(self._analytics_to_save, ANALYTICS_SAVE_DELAY)

    @override
    async def _async_update_data(self) -> LiveData:
        """Read over HTTP; only used for a manual refresh (update_entity)."""
        try:
            return await self.client.async_get_live()
        except BayernluftAuthError as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="invalid_auth"
            ) from err
        except BayernluftError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err

    @callback
    def _handle_data(self, data: LiveData) -> None:
        """Take data from the feed; pass it on when it matters."""
        now = monotonic()
        self.analytics.feed(now, data)
        self._schedule_save()
        if (
            self.last_update_success
            and self.data is not None
            and not discrete_changed(self.data, data)
            and now - self._last_publish < self.measurement_interval
        ):
            return
        self._last_publish = now
        self._async_check_firmware(data)
        self.async_set_updated_data(data)

    @callback
    def _handle_state(self, state: FeedState, error: BayernluftError | None) -> None:
        """React to the feed's connection state."""
        self.feed_state = state
        if state is FeedState.OFFLINE and error is not None:
            if isinstance(error, BayernluftAuthError):
                self.config_entry.async_start_reauth(self.hass)
            self.async_set_update_error(error)
            return
        self.async_update_listeners()

    @callback
    def _async_check_firmware(self, data: LiveData) -> None:
        """Keep the firmware version in the device registry up to date."""
        if not data.fw_wifi or data.fw_wifi == self._firmware:
            return
        self._firmware = data.fw_wifi
        registry = dr.async_get(self.hass)
        device = registry.async_get_device_by_identifier(
            (DOMAIN, self.config_entry.unique_id), self.config_entry.entry_id
        )
        if device is not None:
            registry.async_update_device(device.id, sw_version=data.fw_wifi)


class BayernluftHoursCoordinator(DataUpdateCoordinator[OperatingHours | None]):
    """Read the operating hours every few minutes."""

    config_entry: BayernluftConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: BayernluftConfigEntry,
        client: BayernluftClient,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN} {client.host} operating hours",
            update_interval=HOURS_UPDATE_INTERVAL,
        )
        self.client = client

    @override
    async def _async_update_data(self) -> OperatingHours | None:
        try:
            return await self.client.async_get_operating_hours()
        except BayernluftAuthError as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="invalid_auth"
            ) from err
        except BayernluftError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err


class BayernluftFirmwareCoordinator(DataUpdateCoordinator[str | None]):
    """Read the newest firmware version from the vendor's change list (opt-in)."""

    config_entry: BayernluftConfigEntry

    def __init__(self, hass: HomeAssistant, config_entry: BayernluftConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN} firmware",
            update_interval=FIRMWARE_UPDATE_INTERVAL,
        )

    @override
    async def _async_update_data(self) -> str | None:
        try:
            return await async_get_latest_firmware(async_get_clientsession(self.hass))
        except BayernluftError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err
