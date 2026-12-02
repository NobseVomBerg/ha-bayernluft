"""Sidebar panel, dashboard card and the WebSocket command both read.

Both are ES modules without a build step, served from this integration's
folder: frontend/bayernluft-panel.js (sidebar panel, can be switched off per
entry) and frontend/bayernluft-card.js (dashboard card "custom:bayernluft-card",
loaded on every page so it needs no manual resource). They read live values
from the entity states, history from the recorder's own WebSocket API and the
rest (entity map, learned air flow, operating hours, firmware) from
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

from .const import CONF_SHOW_PANEL, DEFAULT_SHOW_PANEL, DOMAIN, LOGGER
from .coordinator import BayernluftConfigEntry
from .split import fireplace_in_room, frost_takeover_enabled, room_min_temperature

PANEL_URL = "bayernluft"
PANEL_ELEMENT = "bayernluft-panel"
PANEL_TITLE = "Bayernluft"
PANEL_ICON = "mdi:hvac"
STATIC_URL = "/bayernluft_static"
FRONTEND_DIR = Path(__file__).parent / "frontend"
DATA_PANEL = f"{DOMAIN}_panel"


async def async_setup_panel(hass: HomeAssistant, entry: BayernluftConfigEntry) -> None:
    """Register the WebSocket command, the card and (if enabled) the panel."""
    data: dict[str, Any] = hass.data.setdefault(
        DATA_PANEL,
        {"static": False, "ws": False, "card_url": None, "card": set(), "panel": set()},
    )
    if not data["ws"]:
        websocket_api.async_register_command(hass, ws_devices)
        data["ws"] = True

    if hass.http is None or "frontend" not in hass.config.components:
        LOGGER.debug("Frontend not loaded, no panel and no card")
        return
    if not data["static"]:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(url_path=STATIC_URL, path=str(FRONTEND_DIR), cache_headers=False)]
        )
        data["static"] = True
    version = (await async_get_integration(hass, DOMAIN)).version

    data["card"].add(entry.entry_id)
    if data["card_url"] is None:
        data["card_url"] = f"{STATIC_URL}/bayernluft-card.js?v={version}"
        frontend.add_extra_js_url(hass, data["card_url"])

    if not entry.options.get(CONF_SHOW_PANEL, DEFAULT_SHOW_PANEL):
        return
    data["panel"].add(entry.entry_id)
    if PANEL_URL in hass.data.get(frontend.DATA_PANELS, {}):
        return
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
    """Remove the panel and the card when no entry needs them any more."""
    data: dict[str, Any] | None = hass.data.get(DATA_PANEL)
    if data is None:
        return
    data["panel"].discard(entry.entry_id)
    data["card"].discard(entry.entry_id)
    if not data["panel"] and PANEL_URL in hass.data.get(frontend.DATA_PANELS, {}):
        frontend.async_remove_panel(hass, PANEL_URL, warn_if_unknown=False)
    if not data["card"] and data["card_url"] is not None:
        frontend.remove_extra_js_url(hass, data["card_url"])
        data["card_url"] = None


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
        "split": {
            "fireplace": fireplace_in_room(entry),
            "frost_takeover": frost_takeover_enabled(entry),
            "room_min_temperature": room_min_temperature(entry),
        },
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
