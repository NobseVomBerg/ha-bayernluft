"""Sensors of the Bayernluft integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfDensity,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
    UnitOfVolumeFlowRate,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.util import dt as dt_util

from .coordinator import (
    BayernluftConfigEntry,
    BayernluftHoursCoordinator,
    BayernluftLiveCoordinator,
)
from .entity import BayernluftEntity
from .pybayernluft import FeedState, LiveData, OperatingHours
from .pybayernluft.analytics import Analytics
from .pybayernluft.models import (
    KEY_ABS_HUMIDITY_IN,
    KEY_ABS_HUMIDITY_OUT,
    KEY_DATE,
    KEY_EFFICIENCY,
    KEY_HUMIDITY_TRANSPORT,
    KEY_REL_HUMIDITY_IN,
    KEY_REL_HUMIDITY_OUT,
    KEY_RSSI,
    KEY_SPEED_ANTIFREEZE,
    KEY_SPEED_IN,
    KEY_SPEED_OUT,
    KEY_SYSTEM_MODE,
    KEY_TEMP_FRESH,
    KEY_TEMP_IN,
    KEY_TEMP_OUT,
)

PARALLEL_UPDATES = 0

UNIT_GRAMS_PER_DAY = "g/24h"


def clock_offset(data: LiveData) -> int | None:
    """Seconds the device clock is ahead (+) or behind (-) Home Assistant's clock."""
    if data.device_time is None:
        return None
    now = dt_util.now().replace(tzinfo=None)
    return round((data.device_time - now).total_seconds())


def fan_stage(data: LiveData) -> int | None:
    """Running fan stage (derived from both motors if the device does not send it)."""
    return data.speed


@dataclass(frozen=True, kw_only=True)
class BayernluftSensorDescription(SensorEntityDescription):
    """A sensor fed by the live data."""

    value_fn: Callable[[LiveData], StateType]
    raw_key: str | None
    """Only created if the unit reports this raw key (None: always)."""


LIVE_SENSORS: tuple[BayernluftSensorDescription, ...] = (
    BayernluftSensorDescription(
        key="temperature_outdoor",
        translation_key="temperature_outdoor",
        raw_key=KEY_TEMP_FRESH,
        value_fn=lambda d: d.temp_fresh,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    BayernluftSensorDescription(
        key="temperature_supply",
        translation_key="temperature_supply",
        raw_key=KEY_TEMP_IN,
        value_fn=lambda d: d.temp_in,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    BayernluftSensorDescription(
        key="temperature_extract",
        translation_key="temperature_extract",
        raw_key=KEY_TEMP_OUT,
        value_fn=lambda d: d.temp_out,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    BayernluftSensorDescription(
        key="humidity_supply",
        translation_key="humidity_supply",
        raw_key=KEY_REL_HUMIDITY_IN,
        value_fn=lambda d: d.rel_humidity_in,
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    BayernluftSensorDescription(
        key="humidity_extract",
        translation_key="humidity_extract",
        raw_key=KEY_REL_HUMIDITY_OUT,
        value_fn=lambda d: d.rel_humidity_out,
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    BayernluftSensorDescription(
        key="absolute_humidity_supply",
        translation_key="absolute_humidity_supply",
        raw_key=KEY_ABS_HUMIDITY_IN,
        value_fn=lambda d: d.abs_humidity_in,
        device_class=SensorDeviceClass.ABSOLUTE_HUMIDITY,
        native_unit_of_measurement=UnitOfDensity.GRAMS_PER_CUBIC_METER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    BayernluftSensorDescription(
        key="absolute_humidity_extract",
        translation_key="absolute_humidity_extract",
        raw_key=KEY_ABS_HUMIDITY_OUT,
        value_fn=lambda d: d.abs_humidity_out,
        device_class=SensorDeviceClass.ABSOLUTE_HUMIDITY,
        native_unit_of_measurement=UnitOfDensity.GRAMS_PER_CUBIC_METER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    BayernluftSensorDescription(
        key="humidity_transport",
        translation_key="humidity_transport",
        raw_key=KEY_HUMIDITY_TRANSPORT,
        value_fn=lambda d: d.humidity_transport,
        native_unit_of_measurement=UNIT_GRAMS_PER_DAY,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    BayernluftSensorDescription(
        key="heat_recovery",
        translation_key="heat_recovery",
        raw_key=KEY_EFFICIENCY,
        value_fn=lambda d: d.efficiency,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    BayernluftSensorDescription(
        key="fan_stage",
        translation_key="fan_stage",
        raw_key=KEY_SPEED_OUT,
        value_fn=fan_stage,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    BayernluftSensorDescription(
        key="fan_stage_supply",
        translation_key="fan_stage_supply",
        raw_key=KEY_SPEED_IN,
        value_fn=lambda d: d.speed_in,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    BayernluftSensorDescription(
        key="fan_stage_extract",
        translation_key="fan_stage_extract",
        raw_key=KEY_SPEED_OUT,
        value_fn=lambda d: d.speed_out,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    BayernluftSensorDescription(
        key="antifreeze_output",
        translation_key="antifreeze_output",
        raw_key=KEY_SPEED_ANTIFREEZE,
        value_fn=lambda d: d.speed_antifreeze,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
    ),
    BayernluftSensorDescription(
        key="operating_mode",
        translation_key="operating_mode",
        raw_key=KEY_SYSTEM_MODE,
        value_fn=lambda d: d.system_mode,
    ),
    BayernluftSensorDescription(
        key="signal_strength",
        translation_key="signal_strength",
        raw_key=KEY_RSSI,
        value_fn=lambda d: d.rssi,
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    BayernluftSensorDescription(
        key="clock_offset",
        translation_key="clock_offset",
        raw_key=KEY_DATE,
        value_fn=clock_offset,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


@dataclass(frozen=True, kw_only=True)
class BayernluftAnalyticsDescription(SensorEntityDescription):
    """A value computed from the live data over time."""

    value_fn: Callable[[Analytics, LiveData], float | None]


def _rounded(value: float | None, digits: int) -> float | None:
    return None if value is None else round(value, digits)


ANALYTICS_SENSORS: tuple[BayernluftAnalyticsDescription, ...] = (
    BayernluftAnalyticsDescription(
        key="water_removed",
        translation_key="water_removed",
        value_fn=lambda a, _: round(a.water_removed_l, 3),
        native_unit_of_measurement=UnitOfVolume.LITERS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
    ),
    BayernluftAnalyticsDescription(
        key="water_added",
        translation_key="water_added",
        value_fn=lambda a, _: round(a.water_added_l, 3),
        native_unit_of_measurement=UnitOfVolume.LITERS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
    ),
    BayernluftAnalyticsDescription(
        key="heat_recovered",
        translation_key="heat_recovered",
        value_fn=lambda a, _: round(a.heat_recovered_kwh, 4),
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
    ),
    BayernluftAnalyticsDescription(
        key="heat_recovery_power",
        translation_key="heat_recovery_power",
        value_fn=lambda a, d: _rounded(a.heat_power(d), 1),
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    BayernluftAnalyticsDescription(
        key="air_flow",
        translation_key="air_flow",
        value_fn=lambda a, d: _rounded(a.flow.flow(d.speed_in), 1),
        device_class=SensorDeviceClass.VOLUME_FLOW_RATE,
        native_unit_of_measurement=UnitOfVolumeFlowRate.CUBIC_METERS_PER_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


@dataclass(frozen=True, kw_only=True)
class BayernluftHoursDescription(SensorEntityDescription):
    """A sensor fed by the operating hours."""

    value_fn: Callable[[OperatingHours], float | None]


def _stage_hours(stage: int) -> Callable[[OperatingHours], float | None]:
    def value(hours: OperatingHours) -> float | None:
        minutes = hours.minutes_per_stage.get(stage)
        return None if minutes is None else round(minutes / 60, 2)

    return value


HOURS_SENSORS: tuple[BayernluftHoursDescription, ...] = (
    BayernluftHoursDescription(
        key="operating_hours",
        translation_key="operating_hours",
        value_fn=lambda h: round(h.total_minutes / 60, 2),
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=1,
    ),
    *(
        BayernluftHoursDescription(
            key=f"operating_hours_stage_{stage}",
            translation_key="operating_hours_stage",
            translation_placeholders={"stage": str(stage)},
            value_fn=_stage_hours(stage),
            device_class=SensorDeviceClass.DURATION,
            native_unit_of_measurement=UnitOfTime.HOURS,
            state_class=SensorStateClass.TOTAL_INCREASING,
            suggested_display_precision=1,
            entity_registry_enabled_default=False,
        )
        for stage in range(1, 11)
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BayernluftConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the sensors the unit supports."""
    runtime = entry.runtime_data
    entities: list[SensorEntity] = [
        BayernluftLiveSensor(runtime.live, entry, description)
        for description in LIVE_SENSORS
        if description.raw_key is None or runtime.capabilities.has(description.raw_key)
    ]
    entities.append(BayernluftConnectionSensor(runtime.live, entry))
    if runtime.capabilities.has(KEY_HUMIDITY_TRANSPORT):
        # Totals and the flow estimate need the moisture transport (humidity sensors).
        entities.extend(
            BayernluftAnalyticsSensor(runtime.live, entry, description)
            for description in ANALYTICS_SENSORS
        )
    if runtime.hours is not None:
        entities.extend(
            BayernluftHoursSensor(runtime.hours, entry, description)
            for description in HOURS_SENSORS
        )
    async_add_entities(entities)


class BayernluftLiveSensor(BayernluftEntity[BayernluftLiveCoordinator], SensorEntity):
    """A measured or reported value of the unit."""

    entity_description: BayernluftSensorDescription

    def __init__(
        self,
        coordinator: BayernluftLiveCoordinator,
        entry: BayernluftConfigEntry,
        description: BayernluftSensorDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> StateType:
        """Return the current value."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)


class BayernluftAnalyticsSensor(BayernluftEntity[BayernluftLiveCoordinator], SensorEntity):
    """A running total or estimate computed by the integration."""

    entity_description: BayernluftAnalyticsDescription

    def __init__(
        self,
        coordinator: BayernluftLiveCoordinator,
        entry: BayernluftConfigEntry,
        description: BayernluftAnalyticsDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        """Return the computed value."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.analytics, self.coordinator.data)


class BayernluftConnectionSensor(BayernluftEntity[BayernluftLiveCoordinator], SensorEntity):
    """How the integration currently gets its data (WebSocket, polling, offline)."""

    _attr_translation_key = "connection"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: BayernluftLiveCoordinator, entry: BayernluftConfigEntry
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, entry, "connection")
        self._attr_options = [state.value for state in FeedState]

    @property
    def available(self) -> bool:
        """Always available: it reports the connection itself."""
        return True

    @property
    def native_value(self) -> str | None:
        """Return the state of the live feed."""
        state = self.coordinator.feed_state
        return state.value if state is not None else FeedState.CONNECTING.value


class BayernluftHoursSensor(BayernluftEntity[BayernluftHoursCoordinator], SensorEntity):
    """Run time of the fans."""

    entity_description: BayernluftHoursDescription

    def __init__(
        self,
        coordinator: BayernluftHoursCoordinator,
        entry: BayernluftConfigEntry,
        description: BayernluftHoursDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        """Return the run time in hours."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
