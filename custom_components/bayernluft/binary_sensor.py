"""Binary sensors of the Bayernluft integration: the state flags of the unit."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BayernluftConfigEntry, BayernluftLiveCoordinator
from .entity import BayernluftEntity
from .pybayernluft import LiveData
from .pybayernluft.models import (
    KEY_CROSS_VENTILATION,
    KEY_DEFROST,
    KEY_FROST_PROTECTION,
    KEY_LANDLORD_MODE,
    KEY_SPEED_FROZEN,
    KEY_SYSTEM_ON,
    KEY_TEMP_FRESH,
    KEY_TIMER_ACTIVE,
)

PARALLEL_UPDATES = 0

# Safety guard: with the unit's own control off, its frost protection is off too.
FROST_RISK_BELOW = 2.0  # °C outdoor air


def frost_risk(data: LiveData) -> bool | None:
    """True if fans run with the unit's control (and frost protection) off in the cold."""
    if data.system_on is None or data.temp_fresh is None:
        return None
    running = max(data.speed_in or 0, data.speed_out or 0) > 0
    return not data.system_on and running and data.temp_fresh <= FROST_RISK_BELOW


@dataclass(frozen=True, kw_only=True)
class BayernluftBinarySensorDescription(BinarySensorEntityDescription):
    """A flag of the live data."""

    value_fn: Callable[[LiveData], bool | None]
    raw_key: str


BINARY_SENSORS: tuple[BayernluftBinarySensorDescription, ...] = (
    BayernluftBinarySensorDescription(
        key="regulation",
        translation_key="regulation",
        raw_key=KEY_SYSTEM_ON,
        value_fn=lambda d: d.system_on,
        device_class=BinarySensorDeviceClass.RUNNING,
    ),
    BayernluftBinarySensorDescription(
        key="frost_protection",
        translation_key="frost_protection",
        raw_key=KEY_FROST_PROTECTION,
        value_fn=lambda d: d.frost_protection,
    ),
    BayernluftBinarySensorDescription(
        key="defrost",
        translation_key="defrost",
        raw_key=KEY_DEFROST,
        value_fn=lambda d: d.defrost,
    ),
    BayernluftBinarySensorDescription(
        key="stage_frozen",
        translation_key="stage_frozen",
        raw_key=KEY_SPEED_FROZEN,
        value_fn=lambda d: d.speed_frozen,
    ),
    BayernluftBinarySensorDescription(
        key="timer",
        translation_key="timer",
        raw_key=KEY_TIMER_ACTIVE,
        value_fn=lambda d: d.timer_active,
        device_class=BinarySensorDeviceClass.RUNNING,
    ),
    BayernluftBinarySensorDescription(
        key="cross_ventilation",
        translation_key="cross_ventilation",
        raw_key=KEY_CROSS_VENTILATION,
        value_fn=lambda d: d.cross_ventilation,
    ),
    BayernluftBinarySensorDescription(
        key="frost_risk",
        translation_key="frost_risk",
        raw_key=KEY_TEMP_FRESH,
        value_fn=frost_risk,
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
    BayernluftBinarySensorDescription(
        key="landlord_mode",
        translation_key="landlord_mode",
        raw_key=KEY_LANDLORD_MODE,
        value_fn=lambda d: d.landlord_mode,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BayernluftConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the flags the unit reports."""
    runtime = entry.runtime_data
    async_add_entities(
        BayernluftBinarySensor(runtime.live, entry, description)
        for description in BINARY_SENSORS
        if runtime.capabilities.has(description.raw_key)
    )


class BayernluftBinarySensor(BayernluftEntity[BayernluftLiveCoordinator], BinarySensorEntity):
    """A state flag of the unit."""

    entity_description: BayernluftBinarySensorDescription

    def __init__(
        self,
        coordinator: BayernluftLiveCoordinator,
        entry: BayernluftConfigEntry,
        description: BayernluftBinarySensorDescription,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return the flag."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
