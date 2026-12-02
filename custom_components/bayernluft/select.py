"""The unit's operating mode (comfort, basement, timed) as a select entity.

The unit has no command for it: switching rewrites its parameter block, with
only the mode byte changed and a check afterwards (see the client).
"""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BayernluftConfigEntry, BayernluftLiveCoordinator
from .entity import BayernluftControlEntity
from .pybayernluft.client import SYSTEM_MODE_BASEMENT, SYSTEM_MODE_COMFORT, SYSTEM_MODE_TIMED
from .pybayernluft.models import KEY_SYSTEM_MODE

PARALLEL_UPDATES = 1

OPTIONS: dict[str, int] = {
    "comfort": SYSTEM_MODE_COMFORT,
    "basement": SYSTEM_MODE_BASEMENT,
    "timed": SYSTEM_MODE_TIMED,
}


def option_from_text(text: str | None) -> str | None:
    """Map the unit's own name ("Behaglichkeitsmode", "Kellermode", ...) to an option."""
    value = (text or "").lower()
    if "behag" in value:
        return "comfort"
    if "keller" in value:
        return "basement"
    if "zeit" in value:
        return "timed"
    return None


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BayernluftConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the operating mode select (only units with humidity sensors have a choice)."""
    runtime = entry.runtime_data
    if runtime.capabilities.has(KEY_SYSTEM_MODE) and runtime.capabilities.humidity:
        async_add_entities([BayernluftSystemModeSelect(runtime.live, entry)])


class BayernluftSystemModeSelect(BayernluftControlEntity, SelectEntity):
    """Operating mode of the unit's automatic."""

    _attr_translation_key = "system_mode"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self, coordinator: BayernluftLiveCoordinator, entry: BayernluftConfigEntry
    ) -> None:
        """Initialize the select."""
        super().__init__(coordinator, entry, "system_mode")
        self._attr_options = list(OPTIONS)

    @property
    def current_option(self) -> str | None:
        """Return the mode the unit reports."""
        data = self.coordinator.data
        return None if data is None else option_from_text(data.system_mode)

    async def async_select_option(self, option: str) -> None:
        """Switch the operating mode."""
        mode = OPTIONS[option]
        await self.async_send(lambda: self.client.async_set_system_mode(mode))
