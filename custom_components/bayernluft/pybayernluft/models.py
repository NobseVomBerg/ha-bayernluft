"""Data models of the Bayernluft client.

Naming follows the device: "in" is the supply air going into the house (Zuluft),
"out" the extract air leaving the house (Abluft), "fresh" the outdoor air taken in
(Frischluft; a fresh/exhaust mix while the winter frost protection is active).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime

# Raw keys of the live export (index.html?export=live and the /ws frames).
KEY_DATE = "Date"
KEY_TIME = "Time"
KEY_DEVICE_NAME = "DeviceName"
KEY_MAC = "MAC"
KEY_LOCAL_IP = "LocalIP"
KEY_RSSI = "RSSI"
KEY_FW_MAIN = "FW_MainController"
KEY_FW_WIFI = "FW_WiFi"
KEY_SYSTEM_MODE = "SystemMode"
KEY_SYSTEM_ON = "SystemOn"
KEY_SPEED = "Stufe"  # running stage; not sent by WSCR264602, used when present
KEY_SPEED_TARGET = "SollStufe"  # older name of the same value
KEY_SPEED_IN = "Speed_In"
KEY_SPEED_OUT = "Speed_Out"
KEY_SPEED_ANTIFREEZE = "Speed_AntiFreeze"
KEY_TEMP_IN = "Temp_In"
KEY_TEMP_OUT = "Temp_Out"
KEY_TEMP_FRESH = "Temp_Fresh"
KEY_REL_HUMIDITY_IN = "rel_Humidity_In"
KEY_REL_HUMIDITY_OUT = "rel_Humidity_Out"
KEY_ABS_HUMIDITY_IN = "abs_Humidity_In"
KEY_ABS_HUMIDITY_OUT = "abs_Humidity_Out"
KEY_EFFICIENCY = "Efficiency"
KEY_HUMIDITY_TRANSPORT = "Humidity_Transport"
KEY_FROST_PROTECTION = "FrostschutzAktiv"
KEY_DEFROST = "AbtauMode"
KEY_SPEED_FROZEN = "SpeedFrozen"
KEY_TIMER_ACTIVE = "TimerActiv"
KEY_CROSS_VENTILATION = "QuerlueftungAktiv"
KEY_LANDLORD_MODE = "VermieterMode"

HUMIDITY_KEYS = (
    KEY_REL_HUMIDITY_IN,
    KEY_REL_HUMIDITY_OUT,
    KEY_ABS_HUMIDITY_IN,
    KEY_ABS_HUMIDITY_OUT,
)


@dataclass(frozen=True, slots=True)
class LiveData:
    """One set of live values. A value is None when the device did not send it
    or sent something that is not a valid value (for example "N/A")."""

    raw: Mapping[str, str] = field(repr=False)
    device_name: str | None = None
    mac: str | None = None
    local_ip: str | None = None
    rssi: int | None = None
    fw_main: str | None = None
    fw_wifi: str | None = None
    device_time: datetime | None = None
    system_mode: str | None = None
    system_on: bool | None = None
    speed: int | None = None
    speed_derived: bool = False
    speed_in: int | None = None
    speed_out: int | None = None
    speed_antifreeze: int | None = None
    temp_in: float | None = None
    temp_out: float | None = None
    temp_fresh: float | None = None
    rel_humidity_in: float | None = None
    rel_humidity_out: float | None = None
    abs_humidity_in: float | None = None
    abs_humidity_out: float | None = None
    efficiency: float | None = None
    humidity_transport: float | None = None
    frost_protection: bool | None = None
    defrost: bool | None = None
    speed_frozen: bool | None = None
    timer_active: bool | None = None
    cross_ventilation: bool | None = None
    landlord_mode: bool | None = None

    def has(self, key: str) -> bool:
        """Return True if the device sent the raw key at all."""
        return key in self.raw


@dataclass(frozen=True, slots=True)
class Capabilities:
    """What a unit can report, detected from its live data."""

    keys: frozenset[str]
    humidity: bool

    def has(self, key: str) -> bool:
        """Return True if the unit reports the raw key."""
        if key in HUMIDITY_KEYS or key == KEY_HUMIDITY_TRANSPORT:
            return self.humidity and key in self.keys
        return key in self.keys


@dataclass(frozen=True, slots=True)
class OperatingHours:
    """Run time per fan stage (stunden.html)."""

    minutes_per_stage: Mapping[int, int]
    total_hours: int | None = None

    @property
    def total_minutes(self) -> int:
        """Sum of the run time of all stages in minutes."""
        return sum(self.minutes_per_stage.values())


@dataclass(frozen=True, slots=True)
class SdCardStatus:
    """State of the micro-SD card and the files in its log folder."""

    card_present: bool
    total_bytes: int = 0
    used_bytes: int = 0
    files: tuple[str, ...] = ()


# Columns of a logger record after date and time, in file order (see diagramm.html).
# "water_interval" is the amount moved in the interval in g (negative = removed),
# "state_flags" a bit field: 1 control on, 2 defrost, 4 cross ventilation, 8 frost
# protection, 16 max mode.
LOG_COLUMNS: tuple[str, ...] = (
    "temp_fresh",
    "temp_out",
    "temp_in",
    "rel_humidity_out",
    "rel_humidity_in",
    "abs_humidity_out",
    "abs_humidity_in",
    "efficiency",
    "humidity_transport",
    "water_interval",
    "speed_out",
    "speed_in",
    "speed_antifreeze",
    "state_flags",
)


@dataclass(frozen=True, slots=True)
class LogRecord:
    """One logger record. The timestamp is the device's local time (naive)."""

    timestamp: datetime
    values: Mapping[str, float | None]


@dataclass(frozen=True, slots=True)
class LoggerData:
    """Answer of the logdata endpoint."""

    records: tuple[LogRecord, ...] = ()
    interval_minutes: int | None = None
    error: str | None = None
    header: Mapping[str, str] = field(default_factory=dict)
