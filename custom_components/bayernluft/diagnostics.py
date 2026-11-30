"""Diagnostics of the Bayernluft integration (MAC, IP, name and password redacted)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.core import HomeAssistant

from .coordinator import BayernluftConfigEntry
from .pybayernluft.models import KEY_DEVICE_NAME, KEY_LOCAL_IP, KEY_MAC

TO_REDACT = {
    CONF_HOST,
    CONF_PASSWORD,
    KEY_DEVICE_NAME,
    KEY_LOCAL_IP,
    KEY_MAC,
    "title",
    "unique_id",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: BayernluftConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    runtime = entry.runtime_data
    live = runtime.live
    feed = live.feed
    hours = runtime.hours
    return async_redact_data(
        {
            "entry": {
                "title": entry.title,
                "unique_id": entry.unique_id,
                "data": dict(entry.data),
                "options": dict(entry.options),
            },
            "capabilities": {
                "humidity": runtime.capabilities.humidity,
                "keys": sorted(runtime.capabilities.keys),
            },
            "feed": {
                "state": feed.state.value if feed.state else None,
                "frames_received": feed.frames_received,
                "frames_rejected": feed.frames_rejected,
                "rotations": feed.rotations,
                "last_error": repr(feed.last_error) if feed.last_error else None,
                "last_websocket_error": (
                    repr(feed.last_websocket_error) if feed.last_websocket_error else None
                ),
                "measurement_interval": live.measurement_interval,
            },
            "live_raw": dict(live.data.raw) if live.data else None,
            "operating_hours": (
                dict(hours.data.minutes_per_stage) if hours is not None and hours.data else None
            ),
        },
        TO_REDACT,
    )
