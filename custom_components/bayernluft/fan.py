"""The ventilation unit as a fan entity.

On/off is the unit's own control (SystemOn). Setting a stage while the control
is off switches it on first: running the fans with the control off would also
leave the frost protection off. Manual operation with the control off stays
possible with the (disabled by default) number entities.
"""

from __future__ import annotations

import math
from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util.percentage import (
    percentage_to_ranged_value,
    ranged_value_to_percentage,
)

from .coordinator import BayernluftConfigEntry, BayernluftLiveCoordinator
from .entity import BayernluftControlEntity
from .pybayernluft.models import KEY_SYSTEM_ON

PARALLEL_UPDATES = 1

PRESET_AUTO = "auto"
STAGE_RANGE = (1, 10)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BayernluftConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the fan entity."""
    runtime = entry.runtime_data
    if runtime.capabilities.has(KEY_SYSTEM_ON):
        async_add_entities([BayernluftFan(runtime.live, entry)])


class BayernluftFan(BayernluftControlEntity, FanEntity):
    """The ventilation unit."""

    _attr_name = None
    _attr_translation_key = "ventilation"
    _attr_speed_count = STAGE_RANGE[1]
    _attr_supported_features = (
        FanEntityFeature.SET_SPEED
        | FanEntityFeature.PRESET_MODE
        | FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
    )

    def __init__(
        self, coordinator: BayernluftLiveCoordinator, entry: BayernluftConfigEntry
    ) -> None:
        """Initialize the fan."""
        super().__init__(coordinator, entry, "ventilation")
        self._attr_preset_modes = [PRESET_AUTO]

    @property
    def is_on(self) -> bool | None:
        """Return True while the unit's own control is on."""
        data = self.coordinator.data
        return None if data is None else data.system_on

    @property
    def percentage(self) -> int | None:
        """Return the running stage as a percentage (10 % per stage)."""
        data = self.coordinator.data
        if data is None or data.speed is None:
            return None
        if data.speed <= 0:
            return 0
        return ranged_value_to_percentage(STAGE_RANGE, data.speed)

    @property
    def preset_mode(self) -> str | None:
        """Return "auto" while the automatic chooses the stage."""
        data = self.coordinator.data
        if data is None or not data.system_on or data.speed_frozen is None:
            return None
        return None if data.speed_frozen else PRESET_AUTO

    @staticmethod
    def _stage(percentage: int) -> int:
        return max(1, math.ceil(percentage_to_ranged_value(STAGE_RANGE, percentage)))

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Switch the unit's control on, optionally with a stage or the automatic."""
        if percentage == 0:
            await self.async_turn_off()
            return
        commands = []
        if not self.is_on:
            commands.append(lambda: self.client.async_set_power(True))
        if preset_mode == PRESET_AUTO:
            commands.append(self.client.async_release_automatic)
        elif percentage is not None:
            stage = self._stage(percentage)
            commands.append(lambda: self.client.async_set_stage(stage))
        await self.async_send(*commands)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Switch the unit's control off (the fans stop)."""
        await self.async_send(lambda: self.client.async_set_power(False))

    async def async_set_percentage(self, percentage: int) -> None:
        """Set a fixed stage; 0 % switches off."""
        await self.async_turn_on(percentage=percentage)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Let the automatic choose the stage again."""
        await self.async_turn_on(preset_mode=preset_mode)
