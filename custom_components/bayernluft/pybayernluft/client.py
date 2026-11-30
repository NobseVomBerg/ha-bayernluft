"""HTTP client for the local web server of a BAYERNLÜFTER (firmware WSCR).

Only endpoints on an explicit allowlist can be requested. Endpoints that change
the device (firmware, templates, file browser actions, settings) are not reachable
through this client at all; control commands get their own allowlist.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit

import aiohttp

from .exceptions import BayernluftAuthError, BayernluftConnectionError, BayernluftResponseError
from .models import LiveData, LoggerData, OperatingHours, SdCardStatus
from .parser import (
    looks_like_login_page,
    parse_key_value_export,
    parse_live_json,
    parse_logdata,
    parse_operating_hours,
    parse_sd_status,
)

_LOGGER = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 10.0
PASSWORD_PARAM = "password"

# path -> allowed sets of query parameter names (the password parameter is added
# separately), plus allowed values for parameters with a fixed set of values.
_READ_ALLOWLIST: Mapping[str, tuple[frozenset[str], ...]] = {
    "index.html": (frozenset({"export"}),),
    "stunden.html": (frozenset(),),
    "logdata": (
        frozenset({"n"}),
        frozenset({"n", "ab"}),
        frozenset({"n", "bis"}),
        frozenset({"n", "ab", "bis"}),
    ),
    "browser.html": (frozenset({"list", "fs", "dir"}),),
}
_FIXED_VALUES: Mapping[tuple[str, str], frozenset[str]] = {
    ("index.html", "export"): frozenset({"live", "1"}),
    ("browser.html", "list"): frozenset({"1"}),
    ("browser.html", "fs"): frozenset({"sd"}),
    ("browser.html", "dir"): frozenset({"/log"}),
}


# Control commands: exactly one parameter per request on index.html, each with
# its allowed values. Nothing else can be sent (no firmware, template, time,
# number format or settings changes).
_STAGES = frozenset(str(n) for n in range(11))
_COMMAND_ALLOWLIST: Mapping[str, frozenset[str]] = {
    "power": frozenset({"on", "off"}),
    "speed": frozenset({*(str(n) for n in range(1, 11)), "auto"}),
    "speedIn": _STAGES,
    "speedOut": _STAGES,
    "speedFrM": frozenset(str(n) for n in range(0, 51, 5)),
    "button": frozenset({"timer"}),
    "TimeSync": frozenset({"1"}),
}

MAX_STAGE = 10
MAX_ANTIFREEZE = 50
ANTIFREEZE_STEP = 5


@dataclass(frozen=True, slots=True)
class HostAddress:
    """Normalized address of a device."""

    host: str
    use_https: bool | None  # None: not given by the user


def normalize_host(text: str) -> HostAddress:
    """Accept "10.0.0.5", "10.0.0.5:8080", "http://name.local/" and similar."""
    value = text.strip()
    if not value:
        raise ValueError("empty host")
    use_https: bool | None = None
    if "://" in value:
        parts = urlsplit(value)
        if parts.scheme not in ("http", "https") or not parts.netloc:
            raise ValueError(f"unsupported address: {text}")
        use_https = parts.scheme == "https"
        value = parts.netloc
    value = value.split("/", 1)[0].strip()
    if not value or any(ch.isspace() for ch in value) or "@" in value:
        raise ValueError(f"invalid host: {text}")
    return HostAddress(host=value, use_https=use_https)


def format_timestamp(moment: datetime) -> str:
    """Format a time for the logdata endpoint (YYYYMMDDHHMM, device local time)."""
    return moment.strftime("%Y%m%d%H%M")


class BayernluftClient:
    """Read access to one device. The aiohttp session is owned by the caller."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        *,
        use_https: bool = False,
        verify_ssl: bool = False,
        password: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        self._session = session
        self._host = normalize_host(host).host
        self._use_https = use_https
        self._verify_ssl = verify_ssl
        self._password = password or None
        self._timeout_seconds = timeout
        self._timeout = aiohttp.ClientTimeout(total=timeout)

    @property
    def host(self) -> str:
        """The host (and port) of the device."""
        return self._host

    @property
    def base_url(self) -> str:
        """Base URL of the web interface."""
        return f"{'https' if self._use_https else 'http'}://{self._host}"

    @property
    def websocket_url(self) -> str:
        """URL of the live WebSocket."""
        return f"{'wss' if self._use_https else 'ws'}://{self._host}/ws"

    @property
    def timeout(self) -> float:
        """Timeout for one request in seconds."""
        return self._timeout_seconds

    @property
    def ssl(self) -> bool:
        """Value for aiohttp's ssl argument.

        False disables the certificate check (the device uses a self-signed
        certificate); True keeps aiohttp's default checks and is ignored for http.
        """
        return self._verify_ssl or not self._use_https

    @property
    def session(self) -> aiohttp.ClientSession:
        """The aiohttp session used for all requests."""
        return self._session

    def auth_params(self) -> dict[str, str]:
        """Query parameters that authenticate a request, if a password is set.

        Not yet verified against a password-protected device: the vendor documents
        "?export=mini&password=..." for its mini dashboard.
        """
        return {PASSWORD_PARAM: self._password} if self._password else {}

    # --- requests ------------------------------------------------------------------

    @staticmethod
    def _check_allowed(path: str, params: Mapping[str, str]) -> None:
        allowed_sets = _READ_ALLOWLIST.get(path)
        names = frozenset(params) - {PASSWORD_PARAM}
        if allowed_sets is None or names not in allowed_sets:
            raise ValueError(f"Request not allowed: {path} {sorted(names)}")
        for name, value in params.items():
            fixed = _FIXED_VALUES.get((path, name))
            if fixed is not None and value not in fixed:
                raise ValueError(f"Value not allowed: {path} {name}={value}")

    async def _get_text(self, path: str, params: Mapping[str, str] | None = None) -> str:
        query = dict(params or {})
        self._check_allowed(path, query)
        query.update(self.auth_params())
        url = f"{self.base_url}/{path}"
        try:
            async with self._session.get(
                url,
                params=query,
                ssl=self.ssl,
                timeout=self._timeout,
                allow_redirects=False,
            ) as response:
                if response.status in (401, 403):
                    raise BayernluftAuthError(f"HTTP {response.status} from {path}")
                if response.status in (301, 302, 303, 307, 308):
                    raise BayernluftAuthError(f"Redirect from {path} (login required?)")
                if response.status != 200:
                    raise BayernluftResponseError(f"HTTP {response.status} from {path}")
                raw = await response.read()
        except TimeoutError as err:
            raise BayernluftConnectionError(f"Timeout talking to {self._host}") from err
        except aiohttp.ClientError as err:
            raise BayernluftConnectionError(f"Cannot reach {self._host}: {err}") from err
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            # The YAML-style export template is stored in Latin-1.
            return raw.decode("latin-1")

    # --- control commands ---------------------------------------------------------

    @staticmethod
    def _check_command(name: str, value: str) -> None:
        allowed = _COMMAND_ALLOWLIST.get(name)
        if allowed is None or value not in allowed:
            raise ValueError(f"Command not allowed: {name}={value}")

    async def _send_command(self, name: str, value: str) -> None:
        """Send one command; the device answers with its start page."""
        self._check_command(name, value)
        query = {name: value, **self.auth_params()}
        url = f"{self.base_url}/index.html"
        _LOGGER.debug("Sending %s=%s to %s", name, value, self._host)
        try:
            async with self._session.get(
                url,
                params=query,
                ssl=self.ssl,
                timeout=self._timeout,
                allow_redirects=False,
            ) as response:
                if response.status in (401, 403):
                    raise BayernluftAuthError(f"HTTP {response.status} for {name}")
                if response.status in (301, 302, 303, 307, 308):
                    location = response.headers.get("Location", "")
                    if "login" in location.lower() or "unlock" in location.lower():
                        raise BayernluftAuthError(f"Redirect to {location} for {name}")
                    return
                if response.status != 200:
                    raise BayernluftResponseError(f"HTTP {response.status} for {name}")
                raw = await response.read()
        except TimeoutError as err:
            raise BayernluftConnectionError(f"Timeout talking to {self._host}") from err
        except aiohttp.ClientError as err:
            raise BayernluftConnectionError(f"Cannot reach {self._host}: {err}") from err
        if looks_like_login_page(raw.decode("utf-8", errors="replace")):
            raise BayernluftAuthError(f"The device asks for a password ({name})")

    async def async_set_power(self, on: bool) -> None:
        """Switch the unit's own control on or off.

        Off also sets the fan stage to 0 and disables the frost protection.
        """
        await self._send_command("power", "on" if on else "off")

    async def async_set_stage(self, stage: int) -> None:
        """Set the fan stage 1-10 (freezes the automatic in some operating modes)."""
        if not 1 <= stage <= MAX_STAGE:
            raise ValueError("stage must be between 1 and 10")
        await self._send_command("speed", str(stage))

    async def async_release_automatic(self) -> None:
        """Let the unit's automatic choose the stage again."""
        await self._send_command("speed", "auto")

    async def async_set_supply_stage(self, stage: int) -> None:
        """Set the supply air motor 0-10 (only while the unit's control is off)."""
        await self._send_command("speedIn", str(stage))

    async def async_set_extract_stage(self, stage: int) -> None:
        """Set the extract air motor 0-10 (only while the unit's control is off)."""
        await self._send_command("speedOut", str(stage))

    async def async_set_antifreeze_output(self, value: int) -> None:
        """Set the frost protection output 0-50 in steps of 5 (only while off)."""
        await self._send_command("speedFrM", str(value))

    async def async_press_timer(self) -> None:
        """Press the timer button: one more hour at the timer stage set on the unit.

        The timer stage is a setting of the unit (it can be lower than the current
        stage). Setting a stage does not end the timer; switching off does.
        """
        await self._send_command("button", "timer")

    async def async_sync_time(self) -> None:
        """Let the unit set its clock from the internet time server."""
        await self._send_command("TimeSync", "1")

    # --- read requests --------------------------------------------------------------

    async def async_get_live(self) -> LiveData:
        """Read the live values (JSON export, falling back to the default export)."""
        text = await self._get_text("index.html", {"export": "live"})
        try:
            return parse_live_json(text)
        except BayernluftResponseError:
            if looks_like_login_page(text):
                raise
            _LOGGER.debug("No JSON live export on %s, trying export=1", self._host)
        return parse_key_value_export(await self._get_text("index.html", {"export": "1"}))

    async def async_get_operating_hours(self) -> OperatingHours:
        """Read the operating hours per fan stage."""
        return parse_operating_hours(await self._get_text("stunden.html"))

    async def async_get_sd_status(self) -> SdCardStatus:
        """Read whether a micro-SD card is fitted and which log files it holds."""
        text = await self._get_text("browser.html", {"list": "1", "fs": "sd", "dir": "/log"})
        return parse_sd_status(text)

    async def async_get_logdata(
        self,
        count: int,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> LoggerData:
        """Read up to `count` logger records, optionally limited to a time window."""
        if not 1 <= count <= 10000:
            raise ValueError("count must be between 1 and 10000")
        params = {"n": str(count)}
        if start is not None:
            params["ab"] = format_timestamp(start)
        if end is not None:
            params["bis"] = format_timestamp(end)
        return parse_logdata(await self._get_text("logdata", params))
