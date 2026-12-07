"""The Bayernluft integration: local push for BAYERNLÜFTER ventilation units."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, CONF_PASSWORD, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType

from .const import (
    CAPABILITY_HUMIDITY,
    CAPABILITY_KEYS,
    CONF_CAPABILITIES,
    CONF_FIRMWARE_CHECK,
    CONF_USE_HTTPS,
    CONF_VERIFY_SSL,
    DEFAULT_FIRMWARE_CHECK,
    DOMAIN,
    LOGGER,
    STORAGE_VERSION,
)
from .coordinator import (
    BayernluftConfigEntry,
    BayernluftFirmwareCoordinator,
    BayernluftHoursCoordinator,
    BayernluftLiveCoordinator,
    BayernluftRuntimeData,
)
from .panel import async_setup_panel, async_unload_panel
from .pybayernluft import (
    BayernluftAuthError,
    BayernluftClient,
    BayernluftConnectionError,
    BayernluftError,
    Capabilities,
    LiveData,
    detect_capabilities,
)
from .services import async_setup_services

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.FAN,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.UPDATE,
]


def capabilities_from_entry(entry: BayernluftConfigEntry, live: LiveData) -> Capabilities:
    """Use the capabilities detected when the entry was set up, else detect now."""
    stored = entry.data.get(CONF_CAPABILITIES)
    if isinstance(stored, dict) and CAPABILITY_KEYS in stored:
        return Capabilities(
            keys=frozenset(stored[CAPABILITY_KEYS]),
            humidity=bool(stored.get(CAPABILITY_HUMIDITY)),
        )
    return detect_capabilities(live)


def capabilities_to_data(capabilities: Capabilities) -> dict[str, object]:
    """Serialize capabilities for the config entry."""
    return {
        CAPABILITY_HUMIDITY: capabilities.humidity,
        CAPABILITY_KEYS: sorted(capabilities.keys),
    }


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the integration's actions (once, for all units)."""
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: BayernluftConfigEntry) -> bool:
    """Set up one ventilation unit."""
    client = BayernluftClient(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        use_https=entry.data.get(CONF_USE_HTTPS, False),
        verify_ssl=entry.data.get(CONF_VERIFY_SSL, False),
        password=entry.data.get(CONF_PASSWORD),
    )

    try:
        live = await client.async_get_live()
    except BayernluftAuthError as err:
        raise ConfigEntryAuthFailed(
            translation_domain=DOMAIN, translation_key="invalid_auth"
        ) from err
    except BayernluftError as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="cannot_connect",
            translation_placeholders={"host": client.host, "error": str(err)},
        ) from err

    if live.mac and entry.unique_id and live.mac != entry.unique_id:
        # Another unit answers at this address (e.g. the router gave it a new IP).
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="wrong_device",
            translation_placeholders={"host": client.host},
        )

    capabilities = capabilities_from_entry(entry, live)
    if CONF_CAPABILITIES not in entry.data:
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, CONF_CAPABILITIES: capabilities_to_data(capabilities)}
        )

    live_coordinator = BayernluftLiveCoordinator(hass, entry, client, live)
    await live_coordinator.async_load_analytics()
    await live_coordinator.async_load_run_state()
    entry.async_on_unload(live_coordinator.async_save_analytics)
    entry.async_on_unload(live_coordinator.async_cancel_restore)
    hours_coordinator = await _async_setup_hours(hass, entry, client)

    firmware_coordinator: BayernluftFirmwareCoordinator | None = None
    if entry.options.get(CONF_FIRMWARE_CHECK, DEFAULT_FIRMWARE_CHECK):
        firmware_coordinator = BayernluftFirmwareCoordinator(hass, entry)
        await firmware_coordinator.async_refresh()

    entry.runtime_data = BayernluftRuntimeData(
        client=client,
        live=live_coordinator,
        hours=hours_coordinator,
        capabilities=capabilities,
        firmware=firmware_coordinator,
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_create_background_task(
        hass, live_coordinator.feed.run(), f"{DOMAIN} live feed {client.host}"
    )
    entry.async_on_unload(live_coordinator.feed.async_stop)
    await async_setup_panel(hass, entry)
    return True


async def _async_setup_hours(
    hass: HomeAssistant, entry: BayernluftConfigEntry, client: BayernluftClient
) -> BayernluftHoursCoordinator | None:
    """Set up the operating hours, if the firmware has them."""
    coordinator = BayernluftHoursCoordinator(hass, entry, client)
    try:
        hours = await client.async_get_operating_hours()
    except BayernluftAuthError as err:
        raise ConfigEntryAuthFailed(
            translation_domain=DOMAIN, translation_key="invalid_auth"
        ) from err
    except BayernluftConnectionError as err:
        LOGGER.debug("Operating hours not readable yet: %s", err)
        coordinator.async_set_update_error(err)
        return coordinator
    except BayernluftError as err:
        LOGGER.debug("No operating hours on %s: %s", client.host, err)
        return None
    coordinator.async_set_updated_data(hours)
    return coordinator


async def async_unload_entry(hass: HomeAssistant, entry: BayernluftConfigEntry) -> bool:
    """Unload a config entry; the live feed stops via async_on_unload."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        async_unload_panel(hass, entry)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: BayernluftConfigEntry) -> None:
    """Delete the stored running totals and the last operation when the entry is removed."""
    for name in ("analytics", "run_state"):
        await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.{name}").async_remove()
