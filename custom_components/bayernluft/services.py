"""Actions of the Bayernluft integration."""

from __future__ import annotations

import probatio
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_CONFIG_ENTRY_ID
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import ATTR_EXTRACT, ATTR_SUPPLY, DOMAIN, SERVICE_SET_SPLIT_STAGES
from .coordinator import BayernluftConfigEntry
from .entity import async_send_commands
from .pybayernluft.client import MAX_STAGE
from .split import split_commands, validate_split

STAGE = probatio.All(probatio.Coerce(int), probatio.Range(min=0, max=MAX_STAGE))

SET_SPLIT_STAGES_SCHEMA = probatio.Schema(
    {
        probatio.Required(ATTR_CONFIG_ENTRY_ID): cv.string,
        probatio.Required(ATTR_SUPPLY): STAGE,
        probatio.Required(ATTR_EXTRACT): STAGE,
    }
)


def _loaded_entry(hass: HomeAssistant, entry_id: str) -> BayernluftConfigEntry:
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None or entry.domain != DOMAIN or entry.state is not ConfigEntryState.LOADED:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="entry_not_loaded",
            translation_placeholders={"entry_id": entry_id},
        )
    return entry


async def _async_set_split_stages(call: ServiceCall) -> None:
    """Run supply and extract at their own stages (switches the unit control off)."""
    entry = _loaded_entry(call.hass, call.data[ATTR_CONFIG_ENTRY_ID])
    supply: int = call.data[ATTR_SUPPLY]
    extract: int = call.data[ATTR_EXTRACT]
    live = entry.runtime_data.live
    validate_split(entry, live.latest, supply, extract)
    await async_send_commands(live, *split_commands(live.client, live.latest, supply, extract))


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the integration's actions."""
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_SPLIT_STAGES,
        _async_set_split_stages,
        schema=SET_SPLIT_STAGES_SCHEMA,
    )
