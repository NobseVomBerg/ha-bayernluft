"""Constants of the Bayernluft integration."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Final

DOMAIN: Final = "bayernluft"
LOGGER = logging.getLogger(__package__)

MANUFACTURER: Final = "BAYERNLUFT"
MODEL: Final = "BAYERNLÜFTER"

# Config entry data
CONF_USE_HTTPS: Final = "use_https"
CONF_VERIFY_SSL: Final = "verify_ssl"
CONF_CAPABILITIES: Final = "capabilities"
CAPABILITY_HUMIDITY: Final = "humidity"
CAPABILITY_KEYS: Final = "keys"

# Options
CONF_MEASUREMENT_INTERVAL: Final = "measurement_interval"
CONF_USE_WEBSOCKET: Final = "use_websocket"
CONF_POLL_INTERVAL: Final = "poll_interval"
CONF_REDETECT: Final = "redetect"
CONF_FIRMWARE_CHECK: Final = "firmware_check"
CONF_SHOW_PANEL: Final = "show_panel"
CONF_FROST_GUARD: Final = "frost_guard"
CONF_FIREPLACE: Final = "fireplace_in_room"
CONF_ROOM_MIN_TEMP: Final = "room_min_temperature"
CONF_RESTORE: Final = "restore_after_interruption"

DEFAULT_MEASUREMENT_INTERVAL: Final = 30
DEFAULT_POLL_INTERVAL: Final = 30
DEFAULT_USE_WEBSOCKET: Final = True

DEFAULT_FIRMWARE_CHECK: Final = False
DEFAULT_SHOW_PANEL: Final = True
DEFAULT_FROST_GUARD: Final = True
DEFAULT_FIREPLACE: Final = False
DEFAULT_ROOM_MIN_TEMP: Final = 10.0  # °C extract (room) air; 0 = off
DEFAULT_RESTORE: Final = True

# Split operation (supply and extract set apart) needs the unit control off,
# which also stops the unit's frost protection. With CONF_FROST_GUARD on (the
# default) the integration takes it over, see pybayernluft/frost.py.
ROOM_TOO_COLD_HYSTERESIS: Final = 1.0  # K before the room warning re-arms

# After a power cut the unit comes back with its control off and both fans at 0
# (split stages are lost). With CONF_RESTORE on (the default) the integration
# restores the last operation it saw, once the unit had time to start up (also a
# firmware update at boot), unless the owner sends a command in the meantime.
RESTORE_DELAY: Final = 120  # seconds after the unit is back
FIREPLACE_RETRY: Final = 10.0  # seconds until the fireplace guard sends its command again
RUN_STATE_SAVE_DELAY: Final = 10  # seconds

SERVICE_SET_SPLIT_STAGES: Final = "set_split_stages"
ATTR_SUPPLY: Final = "supply"
ATTR_EXTRACT: Final = "extract"

HOURS_UPDATE_INTERVAL: Final = timedelta(minutes=15)
FIRMWARE_UPDATE_INTERVAL: Final = timedelta(hours=12)
ANALYTICS_SAVE_DELAY: Final = 300  # seconds
STORAGE_VERSION: Final = 1
