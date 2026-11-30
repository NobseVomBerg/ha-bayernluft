"""Live feed: WebSocket push with HTTP polling as fallback.

The device sends its complete live JSON about once per second on /ws (the same
data as index.html?export=live); the client sends nothing. Firmware WSCR264602
closes every WebSocket after a few seconds (about 5 s with one client, sooner
with several) with close code 1000 - sent byte-swapped, so it arrives as 59395.
Its own web page simply reconnects. The feed treats such a normal close after
valid data as a rotation and reconnects at once.

When the WebSocket cannot be opened, goes quiet or closes without data, the feed
polls the HTTP export and retries the WebSocket with an exponential backoff.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Callable
from enum import StrEnum

import aiohttp

from .client import BayernluftClient
from .exceptions import (
    BayernluftAuthError,
    BayernluftConnectionError,
    BayernluftError,
    BayernluftResponseError,
)
from .models import LiveData
from .parser import parse_live_json

_LOGGER = logging.getLogger(__name__)

CLOSE_TIMEOUT = 1.0
# 1000 = normal closure; 59395 = 0xE803, the same code with its bytes swapped
# (sent by firmware WSCR264602); 1001 = going away.
NORMAL_CLOSE_CODES = frozenset({1000, 1001, 59395})


class FeedState(StrEnum):
    """How the feed currently gets its data."""

    CONNECTING = "connecting"
    WEBSOCKET = "websocket"
    POLLING = "polling"
    OFFLINE = "offline"


class LiveFeed:
    """Deliver live data from one device until stopped."""

    def __init__(
        self,
        client: BayernluftClient,
        on_data: Callable[[LiveData], None],
        on_state: Callable[[FeedState, BayernluftError | None], None] | None = None,
        *,
        use_websocket: bool = True,
        frame_timeout: float = 15.0,
        poll_interval: float = 30.0,
        backoff_min: float = 5.0,
        backoff_max: float = 300.0,
        stable_after: float = 60.0,
        reconnect_delay: float = 0.5,
    ) -> None:
        self._client = client
        self._on_data = on_data
        self._on_state = on_state
        self._use_websocket = use_websocket
        self._frame_timeout = frame_timeout
        self._poll_interval = poll_interval
        self._backoff_min = backoff_min
        self._backoff_max = backoff_max
        self._stable_after = stable_after
        self._reconnect_delay = reconnect_delay
        self._stop = asyncio.Event()
        self._ws: aiohttp.ClientWebSocketResponse | None = None
        self._state: FeedState | None = None
        self.last_error: BayernluftError | None = None
        self.last_websocket_error: BayernluftError | None = None
        self.frames_received = 0
        self.frames_rejected = 0
        self.rotations = 0

    @property
    def state(self) -> FeedState | None:
        """Current state, None before the first connection attempt."""
        return self._state

    def _set_state(self, state: FeedState, error: BayernluftError | None = None) -> None:
        self.last_error = error
        if state is self._state and error is None:
            return
        self._state = state
        if self._on_state is not None:
            self._on_state(state, error)

    async def async_stop(self) -> None:
        """Stop the feed; run() returns soon after."""
        self._stop.set()
        if self._ws is not None:
            await self._close_ws(self._ws)

    @staticmethod
    async def _close_ws(ws: aiohttp.ClientWebSocketResponse) -> None:
        """Close a WebSocket without hanging.

        aiohttp waits for the peer's close frame and restarts that wait for every
        data frame that still arrives; the device keeps sending once per second.
        Cancelling the close after CLOSE_TIMEOUT makes aiohttp drop the connection.
        """
        if ws.closed:
            return
        try:
            async with asyncio.timeout(CLOSE_TIMEOUT):
                await ws.close()
        except TimeoutError:
            _LOGGER.debug("Device did not confirm the WebSocket close; connection dropped")
        except (aiohttp.ClientError, OSError) as err:
            _LOGGER.debug("Error while closing the WebSocket: %s", err)

    async def _sleep(self, seconds: float) -> bool:
        """Sleep unless stopped. Return True if the feed was stopped."""
        if seconds <= 0:
            return self._stop.is_set()
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(self._stop.wait(), timeout=seconds)
        return self._stop.is_set()

    async def run(self) -> None:
        """Run until async_stop() is called."""
        loop = asyncio.get_running_loop()
        backoff = self._backoff_min
        rotating = False
        while not self._stop.is_set():
            if self._use_websocket:
                if not rotating:
                    self._set_state(FeedState.CONNECTING)
                started = loop.time()
                try:
                    rotating = await self._run_websocket()
                except BayernluftError as err:
                    _LOGGER.debug("WebSocket to %s ended: %s", self._client.host, err)
                    self.last_error = err
                    self.last_websocket_error = err
                    rotating = False
                if self._stop.is_set():
                    break
                if rotating:
                    # The device ended a healthy connection (it does so every few
                    # seconds): reconnect right away, no fallback, no backoff.
                    self.rotations += 1
                    backoff = self._backoff_min
                    if await self._sleep(self._reconnect_delay):
                        break
                    continue
                if loop.time() - started >= self._stable_after:
                    backoff = self._backoff_min
            retry_at = loop.time() + (backoff if self._use_websocket else float("inf"))
            backoff = min(backoff * 2, self._backoff_max)
            if await self._poll_until(retry_at):
                break
        self._ws = None

    async def _run_websocket(self) -> bool:
        """Receive frames until the connection ends.

        Return True if the device closed the connection normally after sending
        valid data (a rotation); raise BayernluftError for every other ending.
        """
        params = self._client.auth_params()
        try:
            async with asyncio.timeout(self._client.timeout):
                ws = await self._client.session.ws_connect(
                    self._client.websocket_url,
                    params=params or None,
                    ssl=self._client.ssl,
                    autoping=True,
                    heartbeat=None,
                    # Do not wait long for the device to confirm a close.
                    timeout=aiohttp.ClientWSTimeout(ws_receive=None, ws_close=CLOSE_TIMEOUT),
                )
        except aiohttp.WSServerHandshakeError as err:
            if err.status in (401, 403):
                raise BayernluftAuthError(f"WebSocket refused: HTTP {err.status}") from err
            raise BayernluftConnectionError(f"WebSocket handshake failed: {err.status}") from err
        except (aiohttp.ClientError, TimeoutError) as err:
            raise BayernluftConnectionError(f"Cannot open WebSocket: {err}") from err

        self._ws = ws
        valid_frames = 0
        try:
            while not self._stop.is_set():
                try:
                    msg = await ws.receive(timeout=self._frame_timeout)
                except TimeoutError as err:
                    raise BayernluftConnectionError(
                        f"No live data for {self._frame_timeout:.0f} s"
                    ) from err
                if msg.type is aiohttp.WSMsgType.TEXT:
                    valid_frames += self._handle_frame(msg.data)
                elif msg.type is aiohttp.WSMsgType.BINARY:
                    text = msg.data.decode("utf-8", errors="replace")
                    valid_frames += self._handle_frame(text)
                elif msg.type is aiohttp.WSMsgType.CLOSE:
                    if valid_frames and msg.data in NORMAL_CLOSE_CODES:
                        return True
                    raise BayernluftConnectionError(
                        f"WebSocket closed by the device (code {msg.data}, "
                        f"{valid_frames} valid frames)"
                    )
                elif msg.type in (aiohttp.WSMsgType.CLOSING, aiohttp.WSMsgType.CLOSED):
                    raise BayernluftConnectionError("WebSocket closed")
                elif msg.type is aiohttp.WSMsgType.ERROR:
                    raise BayernluftConnectionError(f"WebSocket error: {ws.exception()}")
            return False
        finally:
            self._ws = None
            await self._close_ws(ws)

    def _handle_frame(self, text: str) -> int:
        """Deliver one frame; return 1 if it was valid live data, else 0."""
        try:
            data = parse_live_json(text)
        except BayernluftResponseError as err:
            self.frames_rejected += 1
            _LOGGER.debug("Ignoring invalid frame from %s: %s", self._client.host, err)
            return 0
        self.frames_received += 1
        self._set_state(FeedState.WEBSOCKET)
        self._on_data(data)
        return 1

    async def _poll_until(self, retry_at: float) -> bool:
        """Poll the HTTP export until retry_at. Return True if stopped."""
        loop = asyncio.get_running_loop()
        while not self._stop.is_set():
            try:
                data = await self._client.async_get_live()
            except BayernluftError as err:
                self._set_state(FeedState.OFFLINE, err)
            else:
                self._set_state(FeedState.POLLING)
                self._on_data(data)
            remaining = retry_at - loop.time()
            if remaining <= 0:
                return False
            if await self._sleep(min(self._poll_interval, remaining)):
                return True
        return True
