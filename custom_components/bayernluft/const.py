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

DEFAULT_MEASUREMENT_INTERVAL: Final = 30
DEFAULT_POLL_INTERVAL: Final = 30
DEFAULT_USE_WEBSOCKET: Final = True

DEFAULT_FIRMWARE_CHECK: Final = False
DEFAULT_SHOW_PANEL: Final = True
DEFAULT_FROST_GUARD: Final = True
DEFAULT_FIREPLACE: Final = False

# Split operation (supply and extract set apart) needs the unit control off,
# which also stops the unit's frost protection (factory setting: on at -1 °C).
# The frost guard switches the control back on at this outdoor temperature.
FROST_GUARD_BELOW: Final = 1.0  # °C outdoor air
FROST_GUARD_RETRY: Final = 60  # seconds between attempts

SERVICE_SET_SPLIT_STAGES: Final = "set_split_stages"
ATTR_SUPPLY: Final = "supply"
ATTR_EXTRACT: Final = "extract"

HOURS_UPDATE_INTERVAL: Final = timedelta(minutes=15)
FIRMWARE_UPDATE_INTERVAL: Final = timedelta(hours=12)
ANALYTICS_SAVE_DELAY: Final = 300  # seconds
STORAGE_VERSION: Final = 1
