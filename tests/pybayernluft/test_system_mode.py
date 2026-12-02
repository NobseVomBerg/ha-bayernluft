"""Tests for switching the operating mode through the parameter block."""

from __future__ import annotations

import aiohttp
import pytest
from conftest import FakeDevice

from pybayernluft import BayernluftClient
from pybayernluft.client import SYSTEM_MODE_BASEMENT, SYSTEM_MODE_BYTE, SYSTEM_MODE_COMFORT
from pybayernluft.exceptions import BayernluftResponseError
from pybayernluft.parser import parse_config_block


def test_parse_config_block() -> None:
    hexdata = "AB" * 128
    html = f'<textarea name="BinData" id="BinData" style="display:none">{hexdata}\n</textarea>'
    assert parse_config_block(html) == bytes.fromhex(hexdata)
    with pytest.raises(BayernluftResponseError):
        parse_config_block('<textarea id="BinData">ABCD</textarea>')
    with pytest.raises(BayernluftResponseError):
        parse_config_block("<html>no block</html>")


async def test_set_system_mode_changes_only_the_mode(device: tuple[FakeDevice, str]) -> None:
    fake, host = device
    before = fake.config_block
    async with aiohttp.ClientSession() as session:
        client = BayernluftClient(session, host)
        await client.async_set_system_mode(SYSTEM_MODE_BASEMENT)
    [post] = fake.config_posts
    assert post["Zusatz"] == "Daten auf Controller laden"
    assert fake.config_block[SYSTEM_MODE_BYTE] == SYSTEM_MODE_BASEMENT
    assert fake.config_block[:SYSTEM_MODE_BYTE] == before[:SYSTEM_MODE_BYTE]
    assert fake.config_block[SYSTEM_MODE_BYTE + 1 :] == before[SYSTEM_MODE_BYTE + 1 :]


async def test_set_system_mode_same_mode_writes_nothing(device: tuple[FakeDevice, str]) -> None:
    fake, host = device
    async with aiohttp.ClientSession() as session:
        await BayernluftClient(session, host).async_set_system_mode(SYSTEM_MODE_COMFORT)
    assert fake.config_posts == []


async def test_set_system_mode_not_taken(device: tuple[FakeDevice, str]) -> None:
    fake, host = device
    fake.config_ignores_mode = True
    async with aiohttp.ClientSession() as session:
        with pytest.raises(BayernluftResponseError):
            await BayernluftClient(session, host).async_set_system_mode(SYSTEM_MODE_BASEMENT)


async def test_set_system_mode_rejects_unknown(device: tuple[FakeDevice, str]) -> None:
    _, host = device
    async with aiohttp.ClientSession() as session:
        with pytest.raises(ValueError):
            await BayernluftClient(session, host).async_set_system_mode(7)
