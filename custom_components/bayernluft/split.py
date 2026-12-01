"""Split operation: supply and extract fan at different stages.

The unit only takes separate stages while its own control is off. Then the
humidity automatic and the frost protection are off as well, so two guards
apply here (both named, both switchable in the options):

- frost guard: no split operation at or below FROST_GUARD_BELOW outdoor air,
  and the coordinator switches the control back on when it gets that cold;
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
    DEFAULT_FIREPLACE,
    DEFAULT_FROST_GUARD,
    DOMAIN,
    FROST_GUARD_BELOW,
)
from .pybayernluft import LiveData

if TYPE_CHECKING:
    from .pybayernluft import BayernluftClient

type Command = Callable[[], Awaitable[None]]


def fireplace_in_room(entry: ConfigEntry) -> bool:
    """Return True if the owner set "fireplace in the room"."""
    return bool(entry.options.get(CONF_FIREPLACE, DEFAULT_FIREPLACE))


def frost_guard_enabled(entry: ConfigEntry) -> bool:
    """Return True if the frost guard is on (the default)."""
    return bool(entry.options.get(CONF_FROST_GUARD, DEFAULT_FROST_GUARD))


def needs_frost_guard(data: LiveData) -> bool:
    """True if fans run with the control (and frost protection) off in the cold."""
    if data.system_on is not False or data.temp_fresh is None:
        return False
    running = max(data.speed_in or 0, data.speed_out or 0) > 0
    return running and data.temp_fresh <= FROST_GUARD_BELOW


def validate_split(entry: ConfigEntry, data: LiveData | None, supply: int, extract: int) -> None:
    """Refuse a split setting the guards do not allow."""
    if fireplace_in_room(entry) and extract > supply:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="extract_above_supply"
        )
    if (
        frost_guard_enabled(entry)
        and max(supply, extract) > 0
        and data is not None
        and data.temp_fresh is not None
        and data.temp_fresh <= FROST_GUARD_BELOW
    ):
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="split_too_cold",
            translation_placeholders={
                "temperature": f"{data.temp_fresh:.1f}",
                "limit": f"{FROST_GUARD_BELOW:.0f}",
            },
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
