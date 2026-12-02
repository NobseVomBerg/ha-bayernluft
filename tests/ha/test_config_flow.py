"""Tests for the config flow."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bayernluft.const import (
    CAPABILITY_HUMIDITY,
    CONF_CAPABILITIES,
    CONF_FIREPLACE,
    CONF_FIRMWARE_CHECK,
    CONF_FROST_GUARD,
    CONF_MEASUREMENT_INTERVAL,
    CONF_POLL_INTERVAL,
    CONF_REDETECT,
    CONF_ROOM_MIN_TEMP,
    CONF_SHOW_PANEL,
    CONF_USE_HTTPS,
    CONF_USE_WEBSOCKET,
    DOMAIN,
)
from custom_components.bayernluft.pybayernluft import (
    BayernluftAuthError,
    BayernluftConnectionError,
    BayernluftResponseError,
)

from .conftest import HOST, MAC, FakeFeed, make_live


async def test_user_flow(hass: HomeAssistant, mock_client: MagicMock) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: f" {HOST} "}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Bayernluefter_Test"
    assert result["result"].unique_id == MAC
    data = result["data"]
    assert data[CONF_HOST] == HOST
    assert data[CONF_USE_HTTPS] is False
    assert CONF_PASSWORD not in data
    assert data[CONF_CAPABILITIES][CAPABILITY_HUMIDITY] is True


async def test_user_flow_https_url(hass: HomeAssistant, mock_client: MagicMock) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: f"https://{HOST}/", CONF_PASSWORD: "secret"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_USE_HTTPS] is True
    assert result["data"][CONF_PASSWORD] == "secret"


@pytest.mark.parametrize(
    ("error", "reason"),
    [
        (BayernluftConnectionError("down"), "cannot_connect"),
        (BayernluftAuthError("password"), "invalid_auth"),
        (BayernluftResponseError("html"), "not_bayernluft"),
        (RuntimeError("boom"), "unknown"),
    ],
)
async def test_user_flow_errors_and_recovery(
    hass: HomeAssistant, mock_client: MagicMock, error: Exception, reason: str
) -> None:
    good = mock_client.async_get_live.return_value
    mock_client.async_get_live.side_effect = error
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: HOST})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": reason}

    mock_client.async_get_live.side_effect = None
    mock_client.async_get_live.return_value = good
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: HOST})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_invalid_host(hass: HomeAssistant, mock_client: MagicMock) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: "a b"})
    assert result["errors"] == {"base": "cannot_connect"}


async def test_user_flow_without_mac(hass: HomeAssistant, mock_client: MagicMock) -> None:
    mock_client.async_get_live.return_value = make_live(MAC="")
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: HOST})
    assert result["errors"] == {"base": "not_bayernluft"}


async def test_user_flow_without_humidity_sensors(
    hass: HomeAssistant, mock_client: MagicMock
) -> None:
    mock_client.async_get_live.return_value = make_live(
        rel_Humidity_In="0,0",
        rel_Humidity_Out="0,0",
        abs_Humidity_In="0,0",
        abs_Humidity_Out="0,0",
    )
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: HOST})
    assert result["data"][CONF_CAPABILITIES][CAPABILITY_HUMIDITY] is False


async def test_already_configured_updates_host(
    hass: HomeAssistant, mock_client: MagicMock, mock_config_entry: MockConfigEntry
) -> None:
    mock_config_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.0.2.99"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert mock_config_entry.data[CONF_HOST] == "192.0.2.99"


async def test_reconfigure(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_config_entry.add_to_hass(hass)
    result = await mock_config_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.0.2.20", CONF_USE_HTTPS: True}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert mock_config_entry.data[CONF_HOST] == "192.0.2.20"
    assert mock_config_entry.data[CONF_USE_HTTPS] is True
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.LOADED


async def test_reconfigure_other_device(
    hass: HomeAssistant, mock_client: MagicMock, mock_config_entry: MockConfigEntry
) -> None:
    mock_config_entry.add_to_hass(hass)
    mock_client.async_get_live.return_value = make_live(MAC="0242AC110002")
    result = await mock_config_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.0.2.20"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "wrong_device"
    assert mock_config_entry.data[CONF_HOST] == HOST


async def test_reauth(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_config_entry.add_to_hass(hass)
    result = await mock_config_entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"

    mock_client.async_get_live.side_effect = BayernluftAuthError("wrong")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PASSWORD: "wrong"}
    )
    assert result["errors"] == {"base": "invalid_auth"}

    mock_client.async_get_live.side_effect = None
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PASSWORD: "right"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert mock_config_entry.data[CONF_PASSWORD] == "right"
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.LOADED


async def test_options(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_USE_WEBSOCKET: False,
            CONF_MEASUREMENT_INTERVAL: 60,
            CONF_POLL_INTERVAL: 20,
            CONF_REDETECT: False,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert mock_config_entry.options == {
        CONF_USE_WEBSOCKET: False,
        CONF_MEASUREMENT_INTERVAL: 60,
        CONF_POLL_INTERVAL: 20,
        CONF_FIRMWARE_CHECK: False,
        CONF_SHOW_PANEL: True,
        CONF_FROST_GUARD: True,
        CONF_FIREPLACE: False,
        CONF_ROOM_MIN_TEMP: 10.0,
    }
    await hass.async_block_till_done()
    # The entry was reloaded with the new options.
    assert mock_feed.instances[-1].kwargs["use_websocket"] is False
    assert mock_feed.instances[-1].kwargs["poll_interval"] == 20


async def test_options_redetect(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_feed: type[FakeFeed],
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    mock_client.async_get_live.return_value = make_live(
        rel_Humidity_In="0,0",
        rel_Humidity_Out="0,0",
        abs_Humidity_In="0,0",
        abs_Humidity_Out="0,0",
    )
    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_USE_WEBSOCKET: True,
            CONF_MEASUREMENT_INTERVAL: 30,
            CONF_POLL_INTERVAL: 30,
            CONF_REDETECT: True,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert mock_config_entry.data[CONF_CAPABILITIES][CAPABILITY_HUMIDITY] is False
    assert CONF_REDETECT not in mock_config_entry.options
