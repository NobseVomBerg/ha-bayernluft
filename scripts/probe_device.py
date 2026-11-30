"""Read-only check of a real device with the client library.

Usage:  python scripts/probe_device.py <host> [--https] [--seconds 20] [--clients 2]

Only reads: live export, operating hours, SD card state, logger data and the live
WebSocket. Sends no commands. Prints values of the real device - do not paste the
output into public places (MAC, IP, device name).
"""

from __future__ import annotations

import argparse
import asyncio
import itertools
import sys
import time
from pathlib import Path

import aiohttp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "bayernluft"))

from pybayernluft import (
    BayernluftClient,
    BayernluftError,
    FeedState,
    LiveData,
    LiveFeed,
    detect_capabilities,
)


async def _probe_feed(client: BayernluftClient, seconds: float, name: str) -> dict[str, object]:
    stamps: list[float] = []
    states: list[str] = []

    def on_data(_: LiveData) -> None:
        stamps.append(time.monotonic())

    def on_state(state: FeedState, error: BayernluftError | None) -> None:
        states.append(f"{state.value}{f' ({error})' if error else ''}")

    feed = LiveFeed(client, on_data, on_state)
    task = asyncio.create_task(feed.run())
    await asyncio.sleep(seconds)
    await feed.async_stop()
    await task
    gaps = [b - a for a, b in itertools.pairwise(stamps)]
    return {
        "name": name,
        "frames": feed.frames_received,
        "rotations": feed.rotations,
        "rejected": feed.frames_rejected,
        "data_callbacks": len(stamps),
        "mean_interval_s": round(sum(gaps) / len(gaps), 2) if gaps else None,
        "max_gap_s": round(max(gaps), 2) if gaps else None,
        "states": states,
    }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("host")
    parser.add_argument("--https", action="store_true")
    parser.add_argument("--seconds", type=float, default=20)
    parser.add_argument("--clients", type=int, default=2)
    args = parser.parse_args()

    async with aiohttp.ClientSession() as session:
        client = BayernluftClient(session, args.host, use_https=args.https)

        live = await client.async_get_live()
        print("== live (HTTP)")
        for key in live.__class__.__dataclass_fields__:
            if key != "raw":
                print(f"  {key:20} {getattr(live, key)!r}")
        caps = detect_capabilities(live)
        print(f"== capabilities: humidity={caps.humidity}, keys={len(caps.keys)}")

        hours = await client.async_get_operating_hours()
        per_stage = dict(hours.minutes_per_stage)
        print(f"== operating hours: total {hours.total_minutes} min, per stage {per_stage}")

        sd = await client.async_get_sd_status()
        print(f"== SD card: {sd}")

        log = await client.async_get_logdata(5)
        print(f"== logdata: {len(log.records)} records, error {log.error!r}")

        print(f"== WebSocket: {args.clients} client(s) for {args.seconds:.0f} s")
        results = await asyncio.gather(
            *(_probe_feed(client, args.seconds, f"client{i + 1}") for i in range(args.clients))
        )
        for result in results:
            print(f"  {result}")

        live_after = await client.async_get_live()
        print(f"== HTTP still answers after the test: {live_after.device_time}")


if __name__ == "__main__":
    asyncio.run(main())
