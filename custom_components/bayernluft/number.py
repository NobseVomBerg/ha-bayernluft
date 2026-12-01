"""Manual motor values, only effective while the unit's own control is off.

Disabled by default: with the control off, the unit's frost protection is off
as well. The guards of split operation apply (see split.py): no fans in the cold
while the frost guard is on, and no extract above supply with a fireplace in
the room. The dashboard card uses the action bayernluft.set_split_stages.
"""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Any

from homeassistant.components.number import NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import BayernluftConfigEntry, BayernluftLiveCoordinator
from .entity import BayernluftControlEntity
from .pybayernluft import BayernluftClient, LiveData
from .pybayernluft.client import ANTIFREEZE_STEP, MAX_ANTIFREEZE, MAX_STAGE
from .pybayernluft.models import KEY_SPEED_ANTIFREEZE, KEY_SPEED_IN, KEY_SPEED_OUT
from .split import validate_split

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class BayernluftNumberDescription(NumberEntityDescription):
    """A motor value that can be set by hand."""

    raw_key: str
    value_fn: Callable[[LiveData], int | None]
    set_fn: Callable[[BayernluftClient, int], Coroutine[Any, Any, None]]


NUMBERS: tuple[BayernluftNumberDescription, ...] = (
    BayernluftNumberDescription(
        key="supply_stage_manual",
        translation_key="supply_stage_manual",
        raw_key=KEY_SPEED_IN,
        value_fn=lambda d: d.speed_in,
        set_fn=lambda client, value: client.async_set_supply_stage(value),
        native_min_value=0,
        native_max_value=MAX_STAGE,
        native_step=1,
    ),
    BayernluftNumberDescription(
        key="extract_stage_manual",
        translation_key="extract_stage_manual",
        raw_key=KEY_SPEED_OUT,
        value_fn=lambda d: d.speed_out,
        set_fn=lambda client, value: client.async_set_extract_stage(value),
        native_min_value=0,
        native_max_value=MAX_STAGE,
        native_step=1,
    ),
    BayernluftNumberDescription(
        key="antifreeze_output_manual",
        translation_key="antifreeze_output_manual",
        raw_key=KEY_SPEED_ANTIFREEZE,
        value_fn=lambda d: d.speed_antifreeze,
        set_fn=lambda client, value: client.async_set_antifreeze_output(value),
        native_min_value=0,
        native_max_value=MAX_ANTIFREEZE,
        native_step=ANTIFREEZE_STEP,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BayernluftConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the manual motor values."""
    runtime = entry.runtime_data
    async_add_entities(
        BayernluftNumber(runtime.live, entry, description)
        for description in NUMBERS
        if runtime.capabilities.has(description.raw_key)
    )


class BayernluftNumber(BayernluftControlEntity, NumberEntity):
    """A motor value for manual operation."""

    entity_description: BayernluftNumberDescription
    _attr_entity_category = EntityCategory.CONFIG
    _attr_entity_registry_enabled_default = False
    _attr_mode = NumberMode.BOX

    def __init__(
        self,
        coordinator: BayernluftLiveCoordinator,
        entry: BayernluftConfigEntry,
        description: BayernluftNumberDescription,
    ) -> None:
        """Initialize the number entity."""
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        """Return the current motor value."""
        data = self.coordinator.data
        if data is None:
            return None
        value = self.entity_description.value_fn(data)
        return None if value is None else float(value)

    async def async_set_native_value(self, value: float) -> None:
        """Set the motor value; refused while the unit's control is on."""
        data = self.coordinator.latest
        if data is None or data.system_on is not False:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="manual_requires_off"
            )
        step = int(self.entity_description.native_step or 1)
        target = round(value / step) * step
        key = self.entity_description.key
        if key in ("supply_stage_manual", "extract_stage_manual"):
            supply = target if key == "supply_stage_manual" else (data.speed_in or 0)
            extract = target if key == "extract_stage_manual" else (data.speed_out or 0)
            validate_split(self.coordinator.config_entry, data, supply, extract)
        await self.async_send(lambda: self.entity_description.set_fn(self.client, target))
