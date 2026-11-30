"""Tests for the live feed (WebSocket with HTTP fallback) against a simulated device."""

from __future__ import annotations

import asyncio
from collections.abc import Callable

import aiohttp
import pytest
from conftest import FakeDevice

from pybayernluft import BayernluftClient, BayernluftError, FeedState, LiveData, LiveFeed


class Recorder:
    """Collect what the feed reports."""

    def __init__(self) -> None:
        self.data: list[LiveData] = []
        self.states: list[FeedState] = []
        self.errors: list[BayernluftError | None] = []

    def on_data(self, data: LiveData) -> None:
        self.data.append(data)

    def on_state(self, state: FeedState, error: BayernluftError | None) -> None:
        self.states.append(state)
        self.errors.append(error)


async def _run_until(feed: LiveFeed, condition: Callable[[], bool], timeout: float = 5.0) -> None:
    task = asyncio.create_task(feed.run())
    try:
        async with asyncio.timeout(timeout):
            while not condition():
                await asyncio.sleep(0.01)
    finally:
        await feed.async_stop()
        async with asyncio.timeout(2):
            await task


async def test_websocket_frames(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    fake, host = device
    rec = Recorder()
    feed = LiveFeed(BayernluftClient(session, host), rec.on_data, rec.on_state)
    await _run_until(feed, lambda: len(rec.data) >= 3)
    assert rec.states[:2] == [FeedState.CONNECTING, FeedState.WEBSOCKET]
    assert rec.data[0].mac == "A0B1C2D3E4F5"
    assert fake.ws_connects == 1
    # No HTTP polling while the WebSocket works.
    assert all(path == "/ws" for path, _ in fake.requests)


async def test_websocket_refused_falls_back_to_polling(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    fake, host = device
    fake.ws_mode = "refuse"
    rec = Recorder()
    feed = LiveFeed(
        BayernluftClient(session, host),
        rec.on_data,
        rec.on_state,
        poll_interval=0.05,
        backoff_min=0.1,
    )
    await _run_until(feed, lambda: sum(p == "/ws" for p, _ in fake.requests) >= 2)
    assert FeedState.POLLING in rec.states
    assert rec.data
    assert ("/index.html", {"export": "live"}) in fake.requests


async def test_websocket_recovers_after_refusal(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    fake, host = device
    fake.ws_mode = "refuse"
    rec = Recorder()
    feed = LiveFeed(
        BayernluftClient(session, host),
        rec.on_data,
        rec.on_state,
        poll_interval=0.05,
        backoff_min=0.1,
    )

    def switch_and_check() -> bool:
        if FeedState.POLLING in rec.states:
            fake.ws_mode = "ok"
        return rec.states[-1:] == [FeedState.WEBSOCKET]

    await _run_until(feed, switch_and_check)
    assert fake.ws_connects == 1


async def test_stalled_websocket_triggers_fallback(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    fake, host = device
    fake.ws_mode = "stall"
    rec = Recorder()
    feed = LiveFeed(
        BayernluftClient(session, host),
        rec.on_data,
        rec.on_state,
        frame_timeout=0.2,
        poll_interval=0.05,
        backoff_min=0.5,
    )
    await _run_until(feed, lambda: FeedState.POLLING in rec.states)
    assert fake.ws_connects == 1
    assert rec.data


@pytest.mark.parametrize("code", [1000, 59395])
async def test_rotation_reconnects_without_polling(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession, code: int
) -> None:
    """The device closes every WebSocket after a few seconds; reconnect at once."""
    fake, host = device
    fake.ws_mode = "close_after"
    fake.ws_close_code = code
    rec = Recorder()
    feed = LiveFeed(
        BayernluftClient(session, host),
        rec.on_data,
        rec.on_state,
        poll_interval=0.05,
        backoff_min=10,
        reconnect_delay=0.01,
    )
    await _run_until(feed, lambda: fake.ws_connects >= 3)
    assert feed.rotations >= 2
    assert rec.states == [FeedState.CONNECTING, FeedState.WEBSOCKET]
    assert all(path == "/ws" for path, _ in fake.requests)
    assert len(rec.data) >= 6


async def test_abnormal_close_falls_back_to_polling(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    fake, host = device
    fake.ws_mode = "close_after"
    fake.ws_close_code = 1011
    rec = Recorder()
    feed = LiveFeed(
        BayernluftClient(session, host),
        rec.on_data,
        rec.on_state,
        poll_interval=0.05,
        backoff_min=0.1,
    )
    await _run_until(feed, lambda: FeedState.POLLING in rec.states)
    assert feed.rotations == 0
    assert "1011" in str(feed.last_websocket_error)


async def test_close_without_data_falls_back_to_polling(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    fake, host = device
    fake.ws_mode = "close_immediately"
    rec = Recorder()
    feed = LiveFeed(
        BayernluftClient(session, host),
        rec.on_data,
        rec.on_state,
        poll_interval=0.05,
        backoff_min=0.1,
    )
    await _run_until(feed, lambda: FeedState.POLLING in rec.states)
    assert feed.rotations == 0
    assert ("/index.html", {"export": "live"}) in fake.requests


async def test_invalid_frames_ignored(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    fake, host = device
    fake.ws_mode = "garbage"
    rec = Recorder()
    feed = LiveFeed(BayernluftClient(session, host), rec.on_data, rec.on_state)
    await _run_until(feed, lambda: feed.frames_rejected >= 3)
    assert feed.frames_received == 0
    assert rec.data == []


async def test_polling_only(device: tuple[FakeDevice, str], session: aiohttp.ClientSession) -> None:
    fake, host = device
    rec = Recorder()
    feed = LiveFeed(
        BayernluftClient(session, host),
        rec.on_data,
        rec.on_state,
        use_websocket=False,
        poll_interval=0.05,
    )
    await _run_until(feed, lambda: len(rec.data) >= 3)
    assert fake.ws_connects == 0
    assert rec.states == [FeedState.POLLING]


async def test_offline_reported(session: aiohttp.ClientSession) -> None:
    rec = Recorder()
    feed = LiveFeed(
        BayernluftClient(session, "127.0.0.1:1", timeout=1),
        rec.on_data,
        rec.on_state,
        poll_interval=0.05,
        backoff_min=0.05,
    )
    await _run_until(feed, lambda: FeedState.OFFLINE in rec.states)
    assert rec.data == []
    assert isinstance(feed.last_error, BayernluftError)


async def test_stop_is_prompt(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    fake, host = device
    fake.ws_mode = "stall"
    feed = LiveFeed(BayernluftClient(session, host), lambda _: None, frame_timeout=60)
    task = asyncio.create_task(feed.run())
    await asyncio.sleep(0.2)
    await feed.async_stop()
    async with asyncio.timeout(2):
        await task


async def test_stop_when_device_ignores_close(
    device: tuple[FakeDevice, str], session: aiohttp.ClientSession
) -> None:
    """A device that never confirms the close must not block stopping."""
    fake, host = device
    fake.ws_answers_close = False
    feed = LiveFeed(BayernluftClient(session, host), lambda _: None)
    task = asyncio.create_task(feed.run())
    await asyncio.sleep(0.2)
    await feed.async_stop()
    async with asyncio.timeout(3):
        await task
