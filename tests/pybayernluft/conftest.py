"""Fixtures for the client tests: fixture files and a simulated device."""

from __future__ import annotations

import asyncio
import json
import sys
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from pathlib import Path

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures"
sys.path.insert(0, str(ROOT / "custom_components" / "bayernluft"))


def load_fixture(name: str) -> str:
    """Return a fixture file as text."""
    data = (FIXTURES / name).read_bytes()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def live_dict() -> dict[str, str]:
    """The real live export as a dict, to build variants from."""
    return json.loads(load_fixture("export_live.json"))


LOGIN_PAGE = """<!DOCTYPE html><html><head><title>Anmeldung</title></head><body>
<form method="post" action="index.html"><h1>Benutzer-Passwort</h1>
<input type="password" name="pw"><button>Anmelden</button></form></body></html>"""


@dataclass
class FakeDevice:
    """Behaviour of the simulated device, changeable by each test."""

    live: dict[str, str] = field(default_factory=live_dict)
    live_mode: str = "json"  # json | login | html | error | slow
    ws_mode: str = "ok"  # ok | refuse | stall | garbage | close_after | close_immediately
    ws_interval: float = 0.02
    ws_frames_before_close: int = 3
    ws_close_code: int = 1000
    ws_answers_close: bool = True
    command_status: int = 200
    command_location: str = "/index.html"
    requests: list[tuple[str, dict[str, str]]] = field(default_factory=list)
    ws_connects: int = 0
    config_block: bytes = bytes.fromhex("5422040300000003030A090002FF013C" + "00" * 112)
    config_posts: list[dict[str, str]] = field(default_factory=list)
    config_ignores_mode: bool = False

    async def handle_lcconfig(self, request: web.Request) -> web.Response:
        self.requests.append((request.path, dict(request.query)))
        if request.method == "POST":
            fields: dict[str, str] = {}
            reader = await request.multipart()
            async for part in reader:
                fields[part.name] = (await part.read()).decode()
            self.config_posts.append(fields)
            block = bytearray(bytes.fromhex(fields["BinData"]))
            if self.config_ignores_mode:
                block[12] = self.config_block[12]
            self.config_block = bytes(block)
        html = (
            '<html><form id="Binaer"><textarea name="BinData" id="BinData" style="display:none">'
            f"{self.config_block.hex().upper()}</textarea></form></html>"
        )
        return web.Response(text=html, content_type="text/html")

    async def handle_index(self, request: web.Request) -> web.Response:
        self.requests.append((request.path, dict(request.query)))
        export = request.query.get("export")
        if self.live_mode == "error":
            return web.Response(status=500, text="error")
        if self.live_mode == "login":
            return web.Response(text=LOGIN_PAGE, content_type="text/html")
        if self.live_mode == "slow":
            await asyncio.sleep(5)
        if export == "live":
            if self.live_mode == "html":
                return web.Response(text="<html>unknown</html>", content_type="text/html")
            return web.Response(text=json.dumps(self.live, indent="\t"))
        if export is None and request.query:
            # a control command
            if self.command_status in (301, 302, 303):
                raise web.HTTPFound(self.command_location)
            if self.command_status != 200:
                return web.Response(status=self.command_status, text="error")
            return web.Response(text="<html>index</html>", content_type="text/html")
        if export == "1":
            text = "# comment\n" + "".join(f"{k}: {v}\n" for k, v in self.live.items())
            return web.Response(body=text.encode("latin-1"), content_type="text/plain")
        return web.Response(text="<html>index</html>", content_type="text/html")

    async def handle_hours(self, request: web.Request) -> web.Response:
        self.requests.append((request.path, dict(request.query)))
        return web.Response(text=load_fixture("stunden.html"), content_type="text/html")

    async def handle_logdata(self, request: web.Request) -> web.Response:
        self.requests.append((request.path, dict(request.query)))
        return web.Response(text=load_fixture("logdata_sample.txt"))

    async def handle_browser(self, request: web.Request) -> web.Response:
        self.requests.append((request.path, dict(request.query)))
        return web.Response(text=load_fixture("sd_list_no_card.json"))

    async def handle_ws(self, request: web.Request) -> web.StreamResponse:
        self.requests.append((request.path, dict(request.query)))
        if self.ws_mode == "refuse":
            return web.Response(status=404, text="no websocket")
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        self.ws_connects += 1
        sent = 0

        async def read() -> None:
            # Reading lets aiohttp answer the client's close frame.
            async for _ in ws:
                pass

        reader = asyncio.create_task(read() if self.ws_answers_close else asyncio.sleep(3600))
        try:
            if self.ws_mode == "close_immediately":
                await ws.close(code=self.ws_close_code)
            while not ws.closed:
                if self.ws_mode == "stall":
                    await asyncio.sleep(0.05)
                    continue
                if self.ws_mode == "garbage":
                    await ws.send_str("not json")
                else:
                    await ws.send_str(json.dumps(self.live, indent="\t"))
                sent += 1
                if self.ws_mode == "close_after" and sent >= self.ws_frames_before_close:
                    await ws.close(code=self.ws_close_code)
                    break
                await asyncio.sleep(self.ws_interval)
        except (ConnectionResetError, aiohttp.ClientConnectionResetError):
            pass
        finally:
            reader.cancel()
        return ws


@pytest.fixture
async def device() -> AsyncIterator[tuple[FakeDevice, str]]:
    """Start a simulated device; yields (behaviour, host:port)."""
    fake = FakeDevice()
    app = web.Application()
    app.router.add_get("/index.html", fake.handle_index)
    app.router.add_get("/stunden.html", fake.handle_hours)
    app.router.add_get("/logdata", fake.handle_logdata)
    app.router.add_get("/browser.html", fake.handle_browser)
    app.router.add_get("/lcconfig.html", fake.handle_lcconfig)
    app.router.add_post("/lcconfig.html", fake.handle_lcconfig)
    app.router.add_get("/ws", fake.handle_ws)
    server = TestServer(app, host="127.0.0.1")
    await server.start_server()
    try:
        yield fake, f"127.0.0.1:{server.port}"
    finally:
        await server.close()


@pytest.fixture
async def session() -> AsyncIterator[aiohttp.ClientSession]:
    """A client session for the tests."""
    async with aiohttp.ClientSession() as client_session:
        yield client_session
