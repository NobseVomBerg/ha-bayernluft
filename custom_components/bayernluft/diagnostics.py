"""Diagnostics of the Bayernluft integration (MACs, IP, name and password redacted)."""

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
    "BSSID",  # MAC of the WLAN access point, sent since WSCR264900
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
            "analytics": {
                "water_removed_l": round(live.analytics.water_removed_l, 3),
                "water_added_l": round(live.analytics.water_added_l, 3),
                "heat_recovered_kwh": round(live.analytics.heat_recovered_kwh, 3),
                "flow_per_stage_m3h": live.analytics.flow.known(),
                "flow_samples_per_stage": {
                    stage: len(values) for stage, values in live.analytics.flow.samples.items()
                },
            },
            "firmware_latest": runtime.firmware.data if runtime.firmware else None,
            "run_state": live.run_state.to_dict() if live.run_state else None,
            "live_raw": dict(live.data.raw) if live.data else None,
            "operating_hours": (
                dict(hours.data.minutes_per_stage) if hours is not None and hours.data else None
            ),
        },
        TO_REDACT,
    )
