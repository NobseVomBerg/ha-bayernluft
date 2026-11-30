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

DEFAULT_MEASUREMENT_INTERVAL: Final = 30
DEFAULT_POLL_INTERVAL: Final = 30
DEFAULT_USE_WEBSOCKET: Final = True

HOURS_UPDATE_INTERVAL: Final = timedelta(minutes=15)
