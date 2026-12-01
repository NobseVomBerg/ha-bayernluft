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

DEFAULT_MEASUREMENT_INTERVAL: Final = 30
DEFAULT_POLL_INTERVAL: Final = 30
DEFAULT_USE_WEBSOCKET: Final = True

DEFAULT_FIRMWARE_CHECK: Final = False
DEFAULT_SHOW_PANEL: Final = True

HOURS_UPDATE_INTERVAL: Final = timedelta(minutes=15)
FIRMWARE_UPDATE_INTERVAL: Final = timedelta(hours=12)
ANALYTICS_SAVE_DELAY: Final = 300  # seconds
STORAGE_VERSION: Final = 1
