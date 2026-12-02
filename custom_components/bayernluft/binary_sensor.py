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
    KEY_SPEED_ANTIFREEZE,
    KEY_SPEED_FROZEN,
    KEY_SYSTEM_ON,
    KEY_TEMP_FRESH,
    KEY_TEMP_OUT,
    KEY_TIMER_ACTIVE,
)

PARALLEL_UPDATES = 0

# With the unit's own control off, its frost protection is off too. Without the
# integration's takeover (option), fans running in the cold are a frost risk.
FROST_RISK_BELOW = 2.0  # °C outdoor air


def frost_risk(coordinator: BayernluftLiveCoordinator, data: LiveData) -> bool | None:
    """True if nothing keeps the heat exchanger from freezing right now.

    With the takeover on: only when even the full frost output is not enough.
    Without it: whenever fans run with the unit's control off in the cold.
    """
    if data.system_on is None or data.temp_fresh is None:
        return None
    if coordinator.frost_takeover:
        return coordinator.frost.at_limit(data)
    running = max(data.speed_in or 0, data.speed_out or 0) > 0
    return not data.system_on and running and data.temp_fresh <= FROST_RISK_BELOW


def room_too_cold(coordinator: BayernluftLiveCoordinator, data: LiveData) -> bool | None:
    """True if the room (extract) air is colder than the warning threshold."""
    limit = coordinator.room_min_temperature
    if limit is None or data.temp_out is None:
        return None
    return data.temp_out < limit


@dataclass(frozen=True, kw_only=True)
class BayernluftBinarySensorDescription(BinarySensorEntityDescription):
    """A flag of the live data."""

    value_fn: Callable[[LiveData], bool | None] | None = None
    # for flags that also depend on the integration's options and state
    coordinator_fn: Callable[[BayernluftLiveCoordinator, LiveData], bool | None] | None = None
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
        coordinator_fn=frost_risk,
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
    BayernluftBinarySensorDescription(
        key="frost_takeover",
        translation_key="frost_takeover",
        raw_key=KEY_SPEED_ANTIFREEZE,
        coordinator_fn=lambda c, d: c.frost_takeover and c.frost.protecting(d),
        device_class=BinarySensorDeviceClass.RUNNING,
    ),
    BayernluftBinarySensorDescription(
        key="room_too_cold",
        translation_key="room_too_cold",
        raw_key=KEY_TEMP_OUT,
        coordinator_fn=room_too_cold,
        device_class=BinarySensorDeviceClass.COLD,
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
        and (description.key != "room_too_cold" or runtime.live.room_min_temperature is not None)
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
        data = self.coordinator.data
        if data is None:
            return None
        description = self.entity_description
        if description.coordinator_fn is not None:
            return description.coordinator_fn(self.coordinator, data)
        assert description.value_fn is not None
        return description.value_fn(data)
