"""Buttons of the Bayernluft integration: the timer and releasing the automatic."""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Any

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BayernluftConfigEntry, BayernluftLiveCoordinator
from .entity import BayernluftControlEntity
from .pybayernluft import BayernluftClient
from .pybayernluft.models import KEY_DATE, KEY_SPEED_FROZEN, KEY_TIMER_ACTIVE

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class BayernluftButtonDescription(ButtonEntityDescription):
    """A button of the unit."""

    raw_key: str
    press_fn: Callable[[BayernluftClient], Coroutine[Any, Any, None]]


BUTTONS: tuple[BayernluftButtonDescription, ...] = (
    BayernluftButtonDescription(
        key="timer",
        translation_key="timer",
        raw_key=KEY_TIMER_ACTIVE,
        press_fn=lambda client: client.async_press_timer(),
    ),
    BayernluftButtonDescription(
        key="release_automatic",
        translation_key="release_automatic",
        raw_key=KEY_SPEED_FROZEN,
        press_fn=lambda client: client.async_release_automatic(),
    ),
    BayernluftButtonDescription(
        key="sync_time",
        translation_key="sync_time",
        raw_key=KEY_DATE,
        press_fn=lambda client: client.async_sync_time(),
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BayernluftConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the buttons."""
    runtime = entry.runtime_data
    async_add_entities(
        BayernluftButton(runtime.live, entry, description)
        for description in BUTTONS
        if runtime.capabilities.has(description.raw_key)
    )


class BayernluftButton(BayernluftControlEntity, ButtonEntity):
    """A button of the unit."""

    entity_description: BayernluftButtonDescription

    def __init__(
        self,
        coordinator: BayernluftLiveCoordinator,
        entry: BayernluftConfigEntry,
        description: BayernluftButtonDescription,
    ) -> None:
        """Initialize the button."""
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        """Press the button."""
        await self.async_send(lambda: self.entity_description.press_fn(self.client))
