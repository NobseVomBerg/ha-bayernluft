"""Parsers for the answers of the BAYERNLÜFTER web server.

The device writes numbers with a decimal comma ("13,6"), stages with a leading
zero ("04"), flags as "0"/"1" and "N/A" when a value cannot be determined. Sensors
that are not fitted report 0. All export formats are templates on the device and
can be edited by the user, so every parser looks values up by name and tolerates
missing or unknown fields.
"""

from __future__ import annotations

import html
import json
import math
import re
from collections.abc import Mapping
from datetime import datetime

from .exceptions import BayernluftAuthError, BayernluftResponseError
from .models import (
    HUMIDITY_KEYS,
    KEY_ABS_HUMIDITY_IN,
    KEY_ABS_HUMIDITY_OUT,
    KEY_CROSS_VENTILATION,
    KEY_DATE,
    KEY_DEFROST,
    KEY_DEVICE_NAME,
    KEY_EFFICIENCY,
    KEY_FROST_PROTECTION,
    KEY_FW_MAIN,
    KEY_FW_WIFI,
    KEY_HUMIDITY_TRANSPORT,
    KEY_LANDLORD_MODE,
    KEY_LOCAL_IP,
    KEY_MAC,
    KEY_REL_HUMIDITY_IN,
    KEY_REL_HUMIDITY_OUT,
    KEY_RSSI,
    KEY_SPEED,
    KEY_SPEED_ANTIFREEZE,
    KEY_SPEED_FROZEN,
    KEY_SPEED_IN,
    KEY_SPEED_OUT,
    KEY_SPEED_TARGET,
    KEY_SYSTEM_MODE,
    KEY_SYSTEM_ON,
    KEY_TEMP_FRESH,
    KEY_TEMP_IN,
    KEY_TEMP_OUT,
    KEY_TIME,
    KEY_TIMER_ACTIVE,
    LOG_COLUMNS,
    Capabilities,
    LiveData,
    LoggerData,
    LogRecord,
    OperatingHours,
    SdCardStatus,
)

_INVALID_TEXT = {"", "n/a", "na", "-", "--", "null", "none", "nan"}
_MAC_RE = re.compile(r"^[0-9A-F]{12}$")
_ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.IGNORECASE | re.DOTALL)
_CELL_RE = re.compile(r"<t[dh][^>]*>(.*?)</t[dh]>", re.IGNORECASE | re.DOTALL)
_TAG_RE = re.compile(r"<[^>]+>")
_PASSWORD_INPUT_RE = re.compile(r"<input[^>]+type\s*=\s*[\"']?password", re.IGNORECASE)
_LOGIN_HINT_RE = re.compile(r"login|anmeld|benutzer-?passwort", re.IGNORECASE)


# --- single values -------------------------------------------------------------


def parse_number(value: object, decimal_separator: str = ",") -> float | None:
    """Parse a device number such as "13,6", "-212" or "N/A"."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return float(value)
    text = str(value).strip()
    if text.lower() in _INVALID_TEXT:
        return None
    if decimal_separator == ",":
        text = text.replace(",", ".")
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def parse_int(value: object) -> int | None:
    """Parse an integer such as "04"; decimals are rounded."""
    number = parse_number(value)
    return None if number is None else round(number)


def parse_bool(value: object) -> bool | None:
    """Parse a device flag ("0"/"1", also "true"/"false")."""
    if isinstance(value, bool):
        return value
    if value is None:
        return None
    text = str(value).strip().lower()
    if text in ("1", "true", "on", "ja", "yes"):
        return True
    if text in ("0", "false", "off", "nein", "no"):
        return False
    return None


def parse_text(value: object) -> str | None:
    """Return a stripped string, or None for empty values."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def normalize_mac(value: object) -> str | None:
    """Return a MAC address as 12 upper-case hex digits without separators."""
    if value is None:
        return None
    text = re.sub(r"[^0-9A-Fa-f]", "", str(value)).upper()
    return text if _MAC_RE.match(text) else None


def parse_device_time(date_text: object, time_text: object) -> datetime | None:
    """Parse the device clock ("30.11.2026", "07:52:23") as naive local time."""
    date_str = parse_text(date_text)
    time_str = parse_text(time_text)
    if not date_str or not time_str:
        return None
    for fmt in ("%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M"):
        try:
            return datetime.strptime(f"{date_str} {time_str}", fmt)
        except ValueError:
            continue
    return None


# --- live data -------------------------------------------------------------------


def looks_like_login_page(text: str) -> bool:
    """Return True if an HTML answer is a login page instead of the requested data."""
    return bool(_PASSWORD_INPUT_RE.search(text)) and bool(_LOGIN_HINT_RE.search(text))


def live_from_mapping(raw_in: Mapping[str, object]) -> LiveData:
    """Build LiveData from the key/value pairs of any export format."""
    raw = {str(key).strip(): "" if value is None else str(value) for key, value in raw_in.items()}

    speed_in = parse_int(raw.get(KEY_SPEED_IN))
    speed_out = parse_int(raw.get(KEY_SPEED_OUT))
    speed = parse_int(raw.get(KEY_SPEED, raw.get(KEY_SPEED_TARGET)))
    speed_derived = False
    motors = [value for value in (speed_in, speed_out) if value is not None]
    if motors and (speed is None or (speed == 0 and max(motors) > 0)):
        # The running stage is not exported (WSCR264602), or the device reports 0
        # because its control is off while the fans run at separate stages
        # (WSCR264900). The device derives both motor stages from the stage;
        # AutoAdapt only throttles the supply air, so the higher of the two is
        # the best estimate.
        speed = max(motors)
        speed_derived = True

    return LiveData(
        raw=raw,
        device_name=parse_text(raw.get(KEY_DEVICE_NAME)),
        mac=normalize_mac(raw.get(KEY_MAC)),
        local_ip=parse_text(raw.get(KEY_LOCAL_IP)),
        rssi=parse_int(raw.get(KEY_RSSI)),
        fw_main=parse_text(raw.get(KEY_FW_MAIN)),
        fw_wifi=parse_text(raw.get(KEY_FW_WIFI)),
        device_time=parse_device_time(raw.get(KEY_DATE), raw.get(KEY_TIME)),
        system_mode=parse_text(raw.get(KEY_SYSTEM_MODE)),
        system_on=parse_bool(raw.get(KEY_SYSTEM_ON)),
        speed=speed,
        speed_derived=speed_derived,
        speed_in=speed_in,
        speed_out=speed_out,
        speed_antifreeze=parse_int(raw.get(KEY_SPEED_ANTIFREEZE)),
        temp_in=parse_number(raw.get(KEY_TEMP_IN)),
        temp_out=parse_number(raw.get(KEY_TEMP_OUT)),
        temp_fresh=parse_number(raw.get(KEY_TEMP_FRESH)),
        rel_humidity_in=parse_number(raw.get(KEY_REL_HUMIDITY_IN)),
        rel_humidity_out=parse_number(raw.get(KEY_REL_HUMIDITY_OUT)),
        abs_humidity_in=parse_number(raw.get(KEY_ABS_HUMIDITY_IN)),
        abs_humidity_out=parse_number(raw.get(KEY_ABS_HUMIDITY_OUT)),
        efficiency=parse_number(raw.get(KEY_EFFICIENCY)),
        humidity_transport=parse_number(raw.get(KEY_HUMIDITY_TRANSPORT)),
        frost_protection=parse_bool(raw.get(KEY_FROST_PROTECTION)),
        defrost=parse_bool(raw.get(KEY_DEFROST)),
        speed_frozen=parse_bool(raw.get(KEY_SPEED_FROZEN)),
        timer_active=parse_bool(raw.get(KEY_TIMER_ACTIVE)),
        cross_ventilation=parse_bool(raw.get(KEY_CROSS_VENTILATION)),
        landlord_mode=parse_bool(raw.get(KEY_LANDLORD_MODE)),
    )


def parse_live_json(text: str) -> LiveData:
    """Parse the live export (index.html?export=live) or one WebSocket frame."""
    stripped = text.lstrip("\ufeff").strip()
    try:
        data = json.loads(stripped)
    except ValueError as err:
        if looks_like_login_page(stripped):
            raise BayernluftAuthError("The device asks for a password") from err
        raise BayernluftResponseError("Live data is not valid JSON") from err
    if not isinstance(data, dict):
        raise BayernluftResponseError("Live data is not a JSON object")
    live = live_from_mapping(data)
    _check_live(live)
    return live


def parse_key_value_export(text: str) -> LiveData:
    """Parse the default "Key: value" export (index.html?export=1).

    Lines starting with "#" are comments. Used as a fallback for firmware
    that has no JSON live export.
    """
    stripped = text.lstrip("\ufeff")
    if looks_like_login_page(stripped):
        raise BayernluftAuthError("The device asks for a password")
    raw: dict[str, str] = {}
    for raw_line in stripped.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, _, value = line.partition(":")
        if key.strip() and " " not in key.strip():
            raw[key.strip()] = value.strip()
    live = live_from_mapping(raw)
    _check_live(live)
    return live


def _check_live(live: LiveData) -> None:
    """Reject answers that cannot be live data of a ventilation unit."""
    if live.mac is None and live.temp_in is None and live.system_on is None:
        raise BayernluftResponseError("Answer contains no known live values")


def detect_capabilities(live: LiveData) -> Capabilities:
    """Detect what a unit reports.

    Missing sensors report 0, so humidity counts as fitted only if at least one
    humidity value is above zero (a real relative humidity is never exactly 0 %).
    """
    humidity_values = (
        live.rel_humidity_in,
        live.rel_humidity_out,
        live.abs_humidity_in,
        live.abs_humidity_out,
    )
    has_humidity = any(live.has(key) for key in HUMIDITY_KEYS) and any(
        value is not None and value > 0 for value in humidity_values
    )
    return Capabilities(keys=frozenset(live.raw), humidity=has_humidity)


# --- operating hours ------------------------------------------------------------


def _cell_text(cell_html: str) -> str:
    return html.unescape(_TAG_RE.sub("", cell_html)).replace("\xa0", " ").strip()


def parse_operating_hours(text: str) -> OperatingHours:
    """Parse stunden.html: one row per stage with hours and started minutes."""
    if looks_like_login_page(text):
        raise BayernluftAuthError("The device asks for a password")
    minutes: dict[int, int] = {}
    total_hours: int | None = None
    for row in _ROW_RE.findall(text):
        cells = [_cell_text(cell) for cell in _CELL_RE.findall(row)]
        if len(cells) < 2:
            continue
        first = cells[0].lower()
        if first.startswith(("gesamt", "total", "summe")):
            total_hours = parse_int(cells[1])
            continue
        stage = parse_int(cells[0]) if cells[0].isdigit() else None
        hours = parse_int(cells[1]) if cells[1].replace(".", "").isdigit() else None
        if stage is None or hours is None or not 1 <= stage <= 10:
            continue
        started = 0
        if len(cells) > 2:
            match = re.match(r"(\d+)", cells[2])
            started = int(match.group(1)) if match else 0
        minutes[stage] = hours * 60 + started
    if not minutes:
        raise BayernluftResponseError("No operating hours found")
    return OperatingHours(minutes_per_stage=minutes, total_hours=total_hours)


# --- logger -----------------------------------------------------------------------


def parse_logdata(text: str) -> LoggerData:
    """Parse the logdata endpoint.

    Header lines look like "#von=...", "#bis=...", "#iv=15" (interval in minutes),
    "#sep=," (decimal separator) or "#fehler=..." (error). Data lines are
    "TT.MM.JJJJ;HH:MM;value;value;..." with the columns of LOG_COLUMNS.
    A last line without a line break is an aborted transfer and is dropped.
    """
    if looks_like_login_page(text):
        raise BayernluftAuthError("The device asks for a password")
    lines = text.lstrip("\ufeff").split("\n")
    if text and not text.endswith("\n"):
        lines.pop()

    header: dict[str, str] = {}
    data_lines: list[str] = []
    for raw_line in lines:
        line = raw_line.rstrip("\r")
        if not line:
            continue
        if line.startswith("#"):
            key, _, value = line[1:].partition("=")
            header[key.strip().lower()] = value.strip()
        else:
            data_lines.append(line)

    decimal_separator = header.get("sep") or ","
    records: list[LogRecord] = []
    for line in data_lines:
        parts = line.split(";")
        if len(parts) < 3:
            continue
        timestamp = parse_device_time(parts[0], parts[1])
        if timestamp is None:
            continue
        values = {
            name: parse_number(parts[index + 2], decimal_separator)
            if index + 2 < len(parts)
            else None
            for index, name in enumerate(LOG_COLUMNS)
        }
        records.append(LogRecord(timestamp=timestamp, values=values))

    return LoggerData(
        records=tuple(records),
        interval_minutes=parse_int(header.get("iv")),
        error=header.get("fehler"),
        header=header,
    )


def parse_sd_status(text: str) -> SdCardStatus:
    """Parse the JSON file list of browser.html?list=1&fs=sd."""
    try:
        data = json.loads(text)
    except ValueError as err:
        if looks_like_login_page(text):
            raise BayernluftAuthError("The device asks for a password") from err
        raise BayernluftResponseError("File list is not valid JSON") from err
    if not isinstance(data, dict):
        raise BayernluftResponseError("File list is not a JSON object")
    items = data.get("items") or []
    files = tuple(
        str(item["n"])
        for item in items
        if isinstance(item, dict) and item.get("n") and not item.get("d")
    )
    return SdCardStatus(
        card_present=bool(parse_int(data.get("card"))),
        total_bytes=parse_int(data.get("total")) or 0,
        used_bytes=parse_int(data.get("used")) or 0,
        files=files,
    )


CONFIG_BLOCK_SIZE = 128
_CONFIG_BLOCK = re.compile(r'<textarea[^>]*id="BinData"[^>]*>([0-9A-Fa-f\s]*)</textarea>')


def parse_config_block(html: str) -> bytes:
    """The unit's parameter block (128 bytes) from its settings page lcconfig.html."""
    match = _CONFIG_BLOCK.search(html)
    if match is None:
        raise BayernluftResponseError("no parameter block on the settings page")
    text = "".join(match.group(1).split())
    if len(text) != 2 * CONFIG_BLOCK_SIZE:
        raise BayernluftResponseError(f"parameter block has {len(text) // 2} bytes, expected 128")
    return bytes.fromhex(text)
