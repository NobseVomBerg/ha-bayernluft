"""Tests for the sidebar panel registration and its WebSocket command."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.components import frontend
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.bayernluft.const import CONF_SHOW_PANEL, DOMAIN
from custom_components.bayernluft.panel import PANEL_URL

from .conftest import MAC, FakeFeed, entry_data


async def test_ws_devices(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    assert await async_setup_component(hass, "websocket_api", {})
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "bayernluft/devices"})
    msg = await client.receive_json()
    assert msg["success"]
    [device] = msg["result"]["devices"]
    assert device["entry_id"] == mock_config_entry.entry_id
    assert device["name"] == "Bayernluefter_Test"
    assert device["firmware"] == "WSCR264602"
    assert device["capabilities"] == {"humidity": True}
    entities = device["entities"]
    # same unique-ID key on two platforms: both kept apart by domain
    assert entities["binary_sensor.timer"]["entity_id"].startswith("binary_sensor.")
    assert entities["button.timer"]["entity_id"].startswith("button.")
    assert entities["fan.ventilation"]["entity_id"].startswith("fan.")
    assert entities["sensor.temperature_supply"]["disabled"] is False
    assert entities["number.supply_stage_manual"]["disabled"] is True
    assert device["operating_minutes"]["4"] == 59
    assert device["flows"] == {}
    assert device["split"] == {
        "fireplace": False,
        "frost_takeover": True,
        "room_min_temperature": 10.0,
    }


async def test_panel_registered_and_removed(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    hass.config.components.add("frontend")
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    with (
        patch(
            "custom_components.bayernluft.panel.panel_custom.async_register_panel",
            AsyncMock(),
        ) as register,
        patch("custom_components.bayernluft.panel.frontend.async_remove_panel") as remove,
        patch("custom_components.bayernluft.panel.frontend.add_extra_js_url") as add_js,
        patch("custom_components.bayernluft.panel.frontend.remove_extra_js_url") as remove_js,
    ):
        mock_config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        register.assert_awaited_once()
        kwargs = register.await_args.kwargs
        assert kwargs["frontend_url_path"] == PANEL_URL
        assert kwargs["webcomponent_name"] == "bayernluft-panel"
        assert kwargs["module_url"].startswith("/bayernluft_static/bayernluft-panel.js?v=")
        hass.http.async_register_static_paths.assert_awaited_once()
        add_js.assert_called_once()
        assert add_js.call_args.args[1].startswith("/bayernluft_static/bayernluft-card.js?v=")

        # pretend the frontend holds the panel, then unload the only entry
        hass.data.setdefault(frontend.DATA_PANELS, {})[PANEL_URL] = object()
        await hass.config_entries.async_unload(mock_config_entry.entry_id)
        await hass.async_block_till_done()
        remove.assert_called_once()
        remove_js.assert_called_once()


async def test_no_panel_without_frontend(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    with patch(
        "custom_components.bayernluft.panel.panel_custom.async_register_panel", AsyncMock()
    ) as register:
        mock_config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()
    register.assert_not_awaited()


async def test_card_without_panel(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
) -> None:
    """With the panel switched off, the dashboard card is still loaded."""
    hass.config.components.add("frontend")
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=MAC, data=entry_data(), options={CONF_SHOW_PANEL: False}
    )
    with (
        patch(
            "custom_components.bayernluft.panel.panel_custom.async_register_panel",
            AsyncMock(),
        ) as register,
        patch("custom_components.bayernluft.panel.frontend.add_extra_js_url") as add_js,
    ):
        entry.add_to_hass(hass)
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    register.assert_not_awaited()
    add_js.assert_called_once()
