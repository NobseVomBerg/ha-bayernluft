"""Client for the local web interface of BAYERNLÜFTER ventilation units.

Kept free of Home Assistant imports so it can be tested on its own and moved
into a separate package later.
"""

from .client import BayernluftClient, HostAddress, normalize_host
from .exceptions import (
    BayernluftAuthError,
    BayernluftConnectionError,
    BayernluftError,
    BayernluftResponseError,
)
from .live import FeedState, LiveFeed
from .models import (
    Capabilities,
    LiveData,
    LoggerData,
    LogRecord,
    OperatingHours,
    SdCardStatus,
)
from .parser import detect_capabilities, normalize_mac

__all__ = [
    "BayernluftAuthError",
    "BayernluftClient",
    "BayernluftConnectionError",
    "BayernluftError",
    "BayernluftResponseError",
    "Capabilities",
    "FeedState",
    "HostAddress",
    "LiveData",
    "LiveFeed",
    "LogRecord",
    "LoggerData",
    "OperatingHours",
    "SdCardStatus",
    "detect_capabilities",
    "normalize_host",
    "normalize_mac",
]
