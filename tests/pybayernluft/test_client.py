"""Tests for the HTTP client against a simulated device."""

from __future__ import annotations

from datetime import datetime

import aiohttp
import pytest
from conftest import FakeDevice

from pybayernluft import (
    BayernluftAuthError,
    BayernluftClient,
    BayernluftConnectionError,
    BayernluftResponseError,
)


async def test_get_live(device: tuple[FakeDevice, str], session: aiohttp.ClientSession) -> None:
    fake, host = device
    client = BayernluftClient(session, host)
    live = await client.async_get_live()
    assert live.mac == "A0B1C2D3E4F5"
    assert live.temp_in == 13.9
    assert fake.requests == [("/index.html", {"export": "live"})]


async def test_get_live_falls_back_to_default_export(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    fake, host = device
    fake.live_mode = "html"
    live = await BayernluftClient(session, host).async_get_live()
    assert live.temp_in == 13.9
    assert [query for _, query in fake.requests] == [{"export": "live"}, {"export": "1"}]


async def test_login_page_raises_auth_error(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    fake, host = device
    fake.live_mode = "login"
    with pytest.raises(BayernluftAuthError):
        await BayernluftClient(session, host).async_get_live()


async def test_http_error(device: tuple[FakeDevice, str], session: aiohttp.ClientSession) -> None:
    fake, host = device
    fake.live_mode = "error"
    with pytest.raises(BayernluftResponseError):
        await BayernluftClient(session, host).async_get_live()


async def test_timeout(device: tuple[FakeDevice, str], session: aiohttp.ClientSession) -> None:
    fake, host = device
    fake.live_mode = "slow"
    with pytest.raises(BayernluftConnectionError):
        await BayernluftClient(session, host, timeout=0.2).async_get_live()


async def test_unreachable(session: aiohttp.ClientSession) -> None:
    client = BayernluftClient(session, "127.0.0.1:1", timeout=2)
    with pytest.raises(BayernluftConnectionError):
        await client.async_get_live()


async def test_password_sent_as_parameter(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    fake, host = device
    await BayernluftClient(session, host, password="geheim").async_get_live()
    assert fake.requests[0][1] == {"export": "live", "password": "geheim"}


async def test_operating_hours(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    _, host = device
    hours = await BayernluftClient(session, host).async_get_operating_hours()
    assert hours.total_minutes == 60


async def test_sd_status(device: tuple[FakeDevice, str], session: aiohttp.ClientSession) -> None:
    fake, host = device
    status = await BayernluftClient(session, host).async_get_sd_status()
    assert status.card_present is False
    assert fake.requests[0] == ("/browser.html", {"list": "1", "fs": "sd", "dir": "/log"})


async def test_logdata_window(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    fake, host = device
    data = await BayernluftClient(session, host).async_get_logdata(
        100, start=datetime(2026, 11, 29, 0, 0), end=datetime(2026, 11, 29, 23, 59)
    )
    assert len(data.records) == 3
    assert fake.requests[0] == (
        "/logdata",
        {"n": "100", "ab": "202611290000", "bis": "202611292359"},
    )


async def test_logdata_count_checked(session: aiohttp.ClientSession) -> None:
    client = BayernluftClient(session, "192.0.2.10")
    with pytest.raises(ValueError):
        await client.async_get_logdata(0)


@pytest.mark.parametrize(
    ("path", "params"),
    [
        ("index.html", {"export": "1", "testversion": "x"}),
        ("index.html", {"export": "xml"}),
        ("index.html", {"updatecheck": "1"}),
        ("index.html", {"template": "08"}),
        ("browser.html", {"list": "1", "fs": "sd", "dir": "/"}),
        ("browser.html", {"fs": "sd", "delete": "x", "dir": "/log"}),
        ("ipconfig.html", {}),
    ],
)
async def test_allowlist_blocks_dangerous_requests(
    session: aiohttp.ClientSession, path: str, params: dict[str, str]
) -> None:
    client = BayernluftClient(session, "192.0.2.10")
    with pytest.raises(ValueError):
        await client._get_text(path, params)


def test_urls(session: aiohttp.ClientSession) -> None:
    http = BayernluftClient(session, "http://192.0.2.10/")
    assert http.base_url == "http://192.0.2.10"
    assert http.websocket_url == "ws://192.0.2.10/ws"
    assert http.ssl is True
    https = BayernluftClient(session, "192.0.2.10", use_https=True)
    assert https.base_url == "https://192.0.2.10"
    assert https.websocket_url == "wss://192.0.2.10/ws"
    assert https.ssl is False
    assert BayernluftClient(session, "192.0.2.10", use_https=True, verify_ssl=True).ssl is True
