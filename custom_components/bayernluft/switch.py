"""Switch "fireplace in the room": extract never above supply.

For an open-flue heater or stove in the same room: underpressure could draw flue
gas into the room. The switch is a setting of the integration (stored in the
config entry, no command to the unit), so automations can follow the heater,
e.g. off in summer when the gas boiler does not run.

Switching it on while supply and extract already run apart with extract above
supply lowers the extract stage to the supply stage at once (safety guard).
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_FIREPLACE, LOGGER
from .coordinator import BayernluftConfigEntry, BayernluftLiveCoordinator
from .entity import BayernluftControlEntity
from .pybayernluft.frost import split_running
from .split import fireplace_in_room

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BayernluftConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the switch."""
    async_add_entities([BayernluftFireplaceSwitch(entry.runtime_data.live, entry)])


class BayernluftFireplaceSwitch(BayernluftControlEntity, SwitchEntity):
    """Fireplace in the room: never extract above supply."""

    _attr_translation_key = "fireplace_in_room"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self, coordinator: BayernluftLiveCoordinator, entry: BayernluftConfigEntry
    ) -> None:
        """Initialize the switch."""
        super().__init__(coordinator, entry, "fireplace_in_room")
        self._entry = entry

    @property
    def available(self) -> bool:
        """A setting of the integration: always available."""
        return True

    @property
    def is_on(self) -> bool:
        """Return True while the fireplace guard is on."""
        return fireplace_in_room(self._entry)

    def _store(self, value: bool) -> None:
        self.hass.config_entries.async_update_entry(
            self._entry, options={**self._entry.options, CONF_FIREPLACE: value}
        )
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Switch the guard on; correct a running extract-above-supply at once."""
        self._store(True)
        data = self.coordinator.latest
        if data is not None and split_running(data):
            supply = data.speed_in or 0
            if (data.speed_out or 0) > supply:
                LOGGER.warning(
                    "Fireplace in the room: extract %s was above supply %s, lowered to %s",
                    data.speed_out,
                    supply,
                    supply,
                )
                await self.async_send(lambda: self.client.async_set_extract_stage(supply))

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Switch the guard off."""
        self._store(False)
