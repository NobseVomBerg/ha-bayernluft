"""Send ONE control command to a real device and show the state before and after.

Usage:  python scripts/command_test.py <host> <command> --yes

Commands: power-on, power-off, stage-<1..10>, auto, timer, sync-time,
          supply-<0..10>, extract-<0..10>, antifreeze-<0..50>,
          mode-<0|1|2> (operating mode: timed, basement, comfort; rewrites the parameter block)

Safety guards (named, remove them here if ever needed):
- nothing is sent without --yes
- nothing is sent between 22:00 and 07:00 local time, unless the owner
  explicitly allows it (--allow-night)
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import time
from datetime import datetime
from pathlib import Path

import aiohttp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "bayernluft"))

from pybayernluft import BayernluftClient, LiveData

QUIET_HOURS = (22, 7)
FIELDS = (
    "system_on",
    "system_mode",
    "speed",
    "speed_in",
    "speed_out",
    "speed_antifreeze",
    "speed_frozen",
    "timer_active",
    "frost_protection",
    "cross_ventilation",
    "device_time",
)


def _summary(live: LiveData) -> dict[str, object]:
    return {name: getattr(live, name) for name in FIELDS}


def _command(client: BayernluftClient, name: str):
    if name == "power-on":
        return client.async_set_power(True)
    if name == "power-off":
        return client.async_set_power(False)
    if name == "auto":
        return client.async_release_automatic()
    if name == "timer":
        return client.async_press_timer()
    if name == "sync-time":
        return client.async_sync_time()
    kind, _, value = name.partition("-")
    number = int(value)
    if kind == "stage":
        return client.async_set_stage(number)
    if kind == "supply":
        return client.async_set_supply_stage(number)
    if kind == "extract":
        return client.async_set_extract_stage(number)
    if kind == "antifreeze":
        return client.async_set_antifreeze_output(number)
    if kind == "mode":
        return client.async_set_system_mode(number)
    raise SystemExit(f"unknown command {name}")


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("host")
    parser.add_argument("command")
    parser.add_argument("--yes", action="store_true", help="really send the command")
    parser.add_argument("--wait", type=float, default=3.0, help="seconds before reading back")
    parser.add_argument("--allow-night", action="store_true", help="owner allows commands at night")
    args = parser.parse_args()

    hour = datetime.now().hour
    if (hour >= QUIET_HOURS[0] or hour < QUIET_HOURS[1]) and not args.allow_night:
        raise SystemExit("Quiet hours (22:00-07:00): no commands are sent.")
    if not args.yes:
        raise SystemExit("Add --yes to really send the command.")

    async with aiohttp.ClientSession() as session:
        client = BayernluftClient(session, args.host)
        before = _summary(await client.async_get_live())
        print("before:", before)
        started = time.monotonic()
        await _command(client, args.command)
        print(f"sent {args.command} in {time.monotonic() - started:.2f} s")
        await asyncio.sleep(args.wait)
        after = _summary(await client.async_get_live())
        print("after: ", after)
        changed = {k: (before[k], after[k]) for k in FIELDS if before[k] != after[k]}
        print("changed:", changed)


if __name__ == "__main__":
    asyncio.run(main())
