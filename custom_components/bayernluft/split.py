"""Split operation: supply and extract fan at different stages.

The unit only takes separate stages while its own control is off. Then the
humidity automatic and the frost protection are off as well. Two safeguards
(both named, both switchable in the options):

- frost protection takeover: the coordinator runs the frost fan like the unit
  would (pybayernluft/frost.py) and switches the control back on only if even
  the full frost output is not enough;
- fireplace in the room: the extract fan never runs above the supply fan, since
  underpressure could draw flue gas from an open-flue heater into the room.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import ServiceValidationError

from .const import (
    CONF_FIREPLACE,
    CONF_FROST_GUARD,
    CONF_RESTORE,
    CONF_ROOM_MIN_TEMP,
    DEFAULT_FIREPLACE,
    DEFAULT_FROST_GUARD,
    DEFAULT_RESTORE,
    DEFAULT_ROOM_MIN_TEMP,
    DOMAIN,
)
from .pybayernluft import LiveData

if TYPE_CHECKING:
    from .pybayernluft import BayernluftClient

type Command = Callable[[], Awaitable[None]]


def fireplace_in_room(entry: ConfigEntry) -> bool:
    """Return True if the owner set "fireplace in the room"."""
    return bool(entry.options.get(CONF_FIREPLACE, DEFAULT_FIREPLACE))


def frost_takeover_enabled(entry: ConfigEntry) -> bool:
    """Return True if the integration takes over the frost protection (the default)."""
    return bool(entry.options.get(CONF_FROST_GUARD, DEFAULT_FROST_GUARD))


def restore_enabled(entry: ConfigEntry) -> bool:
    """Return True if the last operation is restored after an interruption (the default)."""
    return bool(entry.options.get(CONF_RESTORE, DEFAULT_RESTORE))


def room_min_temperature(entry: ConfigEntry) -> float | None:
    """The room (extract air) temperature that triggers the warning, or None if off."""
    value = float(entry.options.get(CONF_ROOM_MIN_TEMP, DEFAULT_ROOM_MIN_TEMP))
    return value if value > 0 else None


def validate_split(entry: ConfigEntry, data: LiveData | None, supply: int, extract: int) -> None:
    """Refuse a split setting the guards do not allow."""
    if fireplace_in_room(entry) and extract > supply:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="extract_above_supply"
        )


def split_commands(
    client: BayernluftClient, data: LiveData | None, supply: int, extract: int
) -> list[Command]:
    """Commands that reach the split setting without extract > supply on the way.

    With the control on, it is switched off first (both fans stop). Then the
    stage that keeps extract <= supply in between is set first: supply first
    unless the running extract stage is above the new supply stage.
    """
    commands: list[Command] = []
    extract_now = 0
    if data is None or data.system_on is not False:
        commands.append(lambda: client.async_set_power(False))
    else:
        extract_now = data.speed_out or 0
    set_supply: Command = lambda: client.async_set_supply_stage(supply)  # noqa: E731
    set_extract: Command = lambda: client.async_set_extract_stage(extract)  # noqa: E731
    if extract_now <= supply:
        commands += [set_supply, set_extract]
    else:
        commands += [set_extract, set_supply]
    return commands
