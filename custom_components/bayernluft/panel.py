"""Sidebar panel and the WebSocket command it reads.

The panel is one ES module without a build step (frontend/bayernluft-panel.js),
served from this integration's folder. It reads live values from the entity
states, history from the recorder's own WebSocket API and everything else
(entity map, learned air flow, operating hours, firmware) from
`bayernluft/devices`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import probatio
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration

from .const import DOMAIN, LOGGER
from .coordinator import BayernluftConfigEntry

PANEL_URL = "bayernluft"
PANEL_ELEMENT = "bayernluft-panel"
PANEL_TITLE = "Bayernluft"
PANEL_ICON = "mdi:hvac"
STATIC_URL = "/bayernluft_static"
FRONTEND_DIR = Path(__file__).parent / "frontend"
DATA_PANEL = f"{DOMAIN}_panel"


async def async_setup_panel(hass: HomeAssistant, entry: BayernluftConfigEntry) -> None:
    """Register the panel with the first loaded entry."""
    data: dict[str, Any] = hass.data.setdefault(
        DATA_PANEL, {"static": False, "ws": False, "entries": set()}
    )
    if not data["ws"]:
        websocket_api.async_register_command(hass, ws_devices)
        data["ws"] = True
    data["entries"].add(entry.entry_id)

    if hass.http is None or "frontend" not in hass.config.components:
        LOGGER.debug("Frontend not loaded, no sidebar panel")
        return
    if not data["static"]:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(url_path=STATIC_URL, path=str(FRONTEND_DIR), cache_headers=False)]
        )
        data["static"] = True
    if PANEL_URL in hass.data.get(frontend.DATA_PANELS, {}):
        return
    version = (await async_get_integration(hass, DOMAIN)).version
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name=PANEL_ELEMENT,
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        module_url=f"{STATIC_URL}/bayernluft-panel.js?v={version}",
        require_admin=False,
        config={},
    )


@callback
def async_unload_panel(hass: HomeAssistant, entry: BayernluftConfigEntry) -> None:
    """Remove the panel when the last entry is unloaded."""
    data: dict[str, Any] | None = hass.data.get(DATA_PANEL)
    if data is None:
        return
    data["entries"].discard(entry.entry_id)
    if not data["entries"] and PANEL_URL in hass.data.get(frontend.DATA_PANELS, {}):
        frontend.async_remove_panel(hass, PANEL_URL, warn_if_unknown=False)


def _device_payload(hass: HomeAssistant, entry: BayernluftConfigEntry) -> dict[str, Any]:
    runtime = entry.runtime_data
    live = runtime.live
    data = live.data
    prefix = f"{entry.unique_id}_"

    entities: dict[str, dict[str, Any]] = {}
    for reg_entry in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id):
        if reg_entry.unique_id.startswith(prefix):
            # unique IDs repeat across platforms ("timer" is a button and a binary sensor)
            entities[f"{reg_entry.domain}.{reg_entry.unique_id.removeprefix(prefix)}"] = {
                "entity_id": reg_entry.entity_id,
                "disabled": reg_entry.disabled_by is not None,
            }

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.unique_id or ""), entry.entry_id
    )
    hours = runtime.hours.data if runtime.hours is not None else None
    feed = live.feed
    return {
        "entry_id": entry.entry_id,
        "device_id": device.id if device else None,
        "name": (device.name_by_user or device.name) if device else entry.title,
        "model": device.model if device else None,
        "firmware": data.fw_wifi if data else None,
        "hardware": data.fw_main if data else None,
        "firmware_latest": runtime.firmware.data if runtime.firmware else None,
        "configuration_url": runtime.client.base_url,
        "capabilities": {"humidity": runtime.capabilities.humidity},
        "entities": entities,
        "connection": feed.state.value if feed.state else None,
        "feed": {
            "frames": feed.frames_received,
            "rotations": feed.rotations,
            "rejected": feed.frames_rejected,
        },
        "flows": {
            str(stage): round(flow, 1) for stage, flow in live.analytics.flow.known().items()
        },
        "flow_samples": {
            str(stage): len(values) for stage, values in live.analytics.flow.samples.items()
        },
        "operating_minutes": (
            {str(stage): minutes for stage, minutes in hours.minutes_per_stage.items()}
            if hours
            else None
        ),
        "measurement_interval": live.measurement_interval,
    }


@websocket_api.websocket_command({probatio.Required("type"): "bayernluft/devices"})
@callback
def ws_devices(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return all loaded units for the panel."""
    entries: list[BayernluftConfigEntry] = hass.config_entries.async_loaded_entries(DOMAIN)
    connection.send_result(
        msg["id"], {"devices": [_device_payload(hass, entry) for entry in entries]}
    )
