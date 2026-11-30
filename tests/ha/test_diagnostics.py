"""Tests for the diagnostics."""

from __future__ import annotations

from unittest.mock import MagicMock

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.diagnostics import (
    get_diagnostics_for_config_entry,
)
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from .conftest import HOST, MAC, FakeFeed


async def test_diagnostics_are_redacted(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    result = await get_diagnostics_for_config_entry(hass, hass_client, mock_config_entry)
    text = str(result)
    assert HOST not in text
    assert MAC not in text
    assert "Bayernluefter_Test" not in text
    assert result["entry"]["data"]["host"] == "**REDACTED**"
    assert result["live_raw"]["MAC"] == "**REDACTED**"
    assert result["live_raw"]["Temp_In"] == "13,9"
    assert result["capabilities"]["humidity"] is True
    assert result["operating_hours"]["4"] == 59
