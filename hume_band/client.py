"""Async BLE client for the Hume Band."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

from bleak import BleakClient, BleakScanner
from bleak.backends.device import BLEDevice

from . import protocol as p


async def scan(timeout: float = 10.0) -> list[tuple[BLEDevice, int]]:
    """Return nearby Hume bands with their signal strength (RSSI)."""
    found = await BleakScanner.discover(timeout=timeout, return_adv=True)
    bands = [
        (dev, adv.rssi)
        for dev, adv in found.values()
        if (dev.name or adv.local_name or "").startswith(p.DEVICE_NAME_PREFIX)
    ]
    return sorted(bands, key=lambda x: -x[1])


async def find_band(address: str | None, timeout: float = 10.0) -> BLEDevice | str:
    if address:
        return address
    bands = await scan(timeout)
    if not bands:
        raise RuntimeError("No Hume band found. Is it nearby and awake?")
    return bands[0][0]


class HumeBand:
    def __init__(self, target: BLEDevice | str):
        self._client = BleakClient(target, timeout=20)
        self._replies: asyncio.Queue[bytes] = asyncio.Queue()

    async def __aenter__(self) -> HumeBand:
        await self._client.connect()
        await self._client.start_notify(p.NOTIFY_CHAR, self._on_notify)
        return self

    async def __aexit__(self, *exc) -> None:
        if self._client.is_connected:
            await self._client.disconnect()

    def _on_notify(self, _char, data: bytearray) -> None:
        self._replies.put_nowait(bytes(data))

    async def _send(self, payload: bytes) -> None:
        await self._client.write_gatt_char(p.CMD_CHAR, payload, response=True)

    async def _wait_for(self, cmd: int, timeout: float = 5.0) -> bytes:
        async def loop() -> bytes:
            while True:
                data = await self._replies.get()
                if data and data[0] == cmd:
                    return data

        return await asyncio.wait_for(loop(), timeout)

    async def battery(self) -> int:
        await self._send(p.battery_request())
        return p.parse_battery(await self._wait_for(p.CMD_BATTERY))

    async def vibrate(self, times: int = 1) -> None:
        await self._send(p.vibrate_request(times))
        await self._wait_for(p.CMD_VIBRATE)

    async def realtime(self) -> AsyncIterator[p.Realtime]:
        """Stream live readings (~1/s). Stops the stream on exit."""
        await self._send(p.realtime_request(True))
        try:
            while True:
                yield p.parse_realtime(await self._wait_for(p.CMD_REALTIME, timeout=10))
        finally:
            if self._client.is_connected:
                await self._send(p.realtime_request(False))
