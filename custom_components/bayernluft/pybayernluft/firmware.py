"""Newest WLAN firmware version from the vendor's public change list.

Only used when the user enables the firmware check: it is the one request of
this integration that leaves the local network. Nothing is installed.
"""

from __future__ import annotations

import re

import aiohttp

from .exceptions import BayernluftConnectionError, BayernluftResponseError

CHANGELIST_URL = "https://www.bayernluft.de/de/wlan32_changelist.html"
_VERSION_RE = re.compile(r"\b(WSCR)(\d{6})\b")
_TIMEOUT = aiohttp.ClientTimeout(total=20)


def parse_latest_firmware(text: str) -> str | None:
    """Return the highest WSCR version named in the change list."""
    versions = {(int(number), prefix + number) for prefix, number in _VERSION_RE.findall(text)}
    return max(versions)[1] if versions else None


def firmware_number(version: str | None) -> int | None:
    """Numeric part of a WSCR version, e.g. 264602 for "WSCR264602"."""
    if not version:
        return None
    match = _VERSION_RE.search(version)
    return int(match.group(2)) if match else None


async def async_get_latest_firmware(session: aiohttp.ClientSession) -> str | None:
    """Fetch the change list and return the newest version."""
    try:
        async with session.get(CHANGELIST_URL, timeout=_TIMEOUT) as response:
            if response.status != 200:
                raise BayernluftResponseError(f"HTTP {response.status} from the change list")
            text = await response.text(errors="replace")
    except (TimeoutError, aiohttp.ClientError) as err:
        raise BayernluftConnectionError(f"Cannot read the change list: {err}") from err
    version = parse_latest_firmware(text)
    if version is None:
        raise BayernluftResponseError("No firmware version found in the change list")
    return version
