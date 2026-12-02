"""Fixtures for the Home Assistant tests: a mocked client and a controllable feed."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable, Generator
from pathlib import Path
from typing import Any, ClassVar
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.const import CONF_HOST
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bayernluft.const import (
    CAPABILITY_HUMIDITY,
    CAPABILITY_KEYS,
    CONF_CAPABILITIES,
    CONF_USE_HTTPS,
    CONF_VERIFY_SSL,
    DOMAIN,
)
from custom_components.bayernluft.pybayernluft import (
    BayernluftError,
    FeedState,
    LiveData,
    OperatingHours,
)
from custom_components.bayernluft.pybayernluft.parser import (
    parse_live_json,
    parse_operating_hours,
)

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
COMMANDS = (
    "async_set_power",
    "async_set_stage",
    "async_release_automatic",
    "async_set_supply_stage",
    "async_set_extract_stage",
    "async_set_antifreeze_output",
    "async_press_timer",
    "async_sync_time",
    "async_set_system_mode",
)
MAC = "A0B1C2D3E4F5"
HOST = "192.0.2.10"


def load_fixture(name: str) -> str:
    """Return a fixture file as text."""
    return (FIXTURES / name).read_text(encoding="utf-8")


def make_live(**changes: str) -> LiveData:
    """Live data of the real device, with raw values replaced."""
    data = json.loads(load_fixture("export_live.json"))
    data.update(changes)
    return parse_live_json(json.dumps(data))


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load integrations from custom_components."""


@pytest.fixture
def live_data() -> LiveData:
    """Live data of the real device (anonymized)."""
    return make_live()


@pytest.fixture
def operating_hours() -> OperatingHours:
    """Operating hours of the real device."""
    return parse_operating_hours(load_fixture("stunden.html"))


@pytest.fixture
def mock_client(live_data: LiveData, operating_hours: OperatingHours) -> Generator[MagicMock]:
    """Replace the HTTP client in setup and config flow."""
    client = MagicMock()
    client.host = HOST
    client.base_url = f"http://{HOST}"
    client.async_get_live = AsyncMock(return_value=live_data)
    client.async_get_operating_hours = AsyncMock(return_value=operating_hours)
    for command in COMMANDS:
        setattr(client, command, AsyncMock(return_value=None))
    client_class = MagicMock(return_value=client)
    with (
        patch("custom_components.bayernluft.BayernluftClient", client_class),
        patch("custom_components.bayernluft.config_flow.BayernluftClient", client_class),
    ):
        yield client


class FakeFeed:
    """Stands in for LiveFeed; tests push data and states by hand."""

    instances: ClassVar[list[FakeFeed]] = []

    def __init__(
        self,
        client: Any,
        on_data: Callable[[LiveData], None],
        on_state: Callable[[FeedState, BayernluftError | None], None] | None = None,
        **kwargs: Any,
    ) -> None:
        self.client = client
        self.on_data = on_data
        self.on_state = on_state
        self.kwargs = kwargs
        self.state: FeedState | None = None
        self.last_error: BayernluftError | None = None
        self.last_websocket_error: BayernluftError | None = None
        self.frames_received = 0
        self.frames_rejected = 0
        self.rotations = 0
        self.running = False
        self.stopped = False
        self._stop = asyncio.Event()
        FakeFeed.instances.append(self)

    async def run(self) -> None:
        self.running = True
        await self._stop.wait()
        self.running = False

    async def async_stop(self) -> None:
        self.stopped = True
        self._stop.set()

    def push(self, data: LiveData) -> None:
        self.frames_received += 1
        if self.state is not FeedState.WEBSOCKET:
            self.set_state(FeedState.WEBSOCKET)
        self.on_data(data)

    def set_state(self, state: FeedState, error: BayernluftError | None = None) -> None:
        self.state = state
        self.last_error = error
        assert self.on_state is not None
        self.on_state(state, error)


@pytest.fixture(autouse=True)
def mock_feed() -> Generator[type[FakeFeed]]:
    """Replace the live feed in every test (no real network in HA tests)."""
    FakeFeed.instances = []
    with patch("custom_components.bayernluft.coordinator.LiveFeed", FakeFeed):
        yield FakeFeed


def entry_data(*, humidity: bool = True) -> dict[str, Any]:
    """Config entry data as the config flow stores it."""
    keys = sorted(make_live().raw)
    if not humidity:
        keys = [k for k in keys if "Humidity" not in k]
    return {
        CONF_HOST: HOST,
        CONF_USE_HTTPS: False,
        CONF_VERIFY_SSL: False,
        CONF_CAPABILITIES: {CAPABILITY_HUMIDITY: humidity, CAPABILITY_KEYS: keys},
    }


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """A config entry of the test unit."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Bayernluefter_Test",
        unique_id=MAC,
        data=entry_data(),
    )
