"""Command line: hume scan | battery | vibrate | hr | live"""

from __future__ import annotations

import argparse
import asyncio
import time

from .client import HumeBand, find_band, scan


async def cmd_scan(args) -> None:
    bands = await scan(args.timeout)
    if not bands:
        print("No Hume band found.")
    for dev, rssi in bands:
        print(f"{dev.name}  {dev.address}  RSSI {rssi}")


async def cmd_battery(args) -> None:
    async with HumeBand(await find_band(args.address)) as band:
        print(f"Battery: {await band.battery()}%")


async def cmd_vibrate(args) -> None:
    async with HumeBand(await find_band(args.address)) as band:
        await band.vibrate(args.times)
        print(f"Buzzed {args.times}x")


async def cmd_stream(args, hr_only: bool) -> None:
    async with HumeBand(await find_band(args.address)) as band:
        end = time.monotonic() + args.seconds if args.seconds else None
        async for r in band.realtime():
            if hr_only:
                print(f"{r.heart_rate} bpm" if r.has_heart_rate else "measuring…", flush=True)
            else:
                hr = f"{r.heart_rate} bpm" if r.has_heart_rate else "--"
                print(
                    f"HR {hr:>8}  steps {r.steps:>6}  {r.calories_kcal:6.1f} kcal  "
                    f"{r.distance_km:5.2f} km  {r.temperature_c:4.1f}°C",
                    flush=True,
                )
            if end and time.monotonic() >= end:
                break


def main() -> None:
    parser = argparse.ArgumentParser(prog="hume", description="Talk to a Hume Band over Bluetooth LE.")
    parser.add_argument("-a", "--address", help="band address (skips scanning)")
    sub = parser.add_subparsers(dest="command", required=True)

    s = sub.add_parser("scan", help="find nearby bands")
    s.add_argument("-t", "--timeout", type=float, default=10.0)
    sub.add_parser("battery", help="print battery level")
    v = sub.add_parser("vibrate", help="make the band buzz")
    v.add_argument("-n", "--times", type=int, default=1, help="number of buzzes, 1-10")
    for name, text in (("hr", "stream heart rate"), ("live", "stream all live readings")):
        sp = sub.add_parser(name, help=text)
        sp.add_argument("-s", "--seconds", type=float, default=0, help="stop after N seconds (default: until Ctrl+C)")

    args = parser.parse_args()
    handlers = {
        "scan": cmd_scan,
        "battery": cmd_battery,
        "vibrate": cmd_vibrate,
        "hr": lambda a: cmd_stream(a, hr_only=True),
        "live": lambda a: cmd_stream(a, hr_only=False),
    }
    try:
        asyncio.run(handlers[args.command](args))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
