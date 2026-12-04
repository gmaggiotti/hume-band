"""Wire format for the Hume Band V2.

Commands are 16-byte frames written to characteristic FFF6:
byte 0 is the command id, bytes 1-14 are arguments, and byte 15 is the
checksum (sum of bytes 0-14, low 8 bits). Replies arrive as notifications
on FFF7 and start with the same command id.

This layout was worked out from the band's replies and matches the common
16-byte smart-bracelet protocol. It is not official Hume documentation.
"""

from __future__ import annotations

from dataclasses import dataclass

SERVICE_UUID = "0000fff0-0000-1000-8000-00805f9b34fb"
CMD_CHAR = "0000fff6-0000-1000-8000-00805f9b34fb"
NOTIFY_CHAR = "0000fff7-0000-1000-8000-00805f9b34fb"

DEVICE_NAME_PREFIX = "Hume Band"

CMD_REALTIME = 0x09
CMD_BATTERY = 0x13
CMD_VIBRATE = 0x36


def frame(*payload: int) -> bytes:
    """Build a 16-byte command frame with its checksum."""
    if len(payload) > 15:
        raise ValueError("payload is at most 15 bytes")
    buf = bytearray(16)
    buf[: len(payload)] = bytes(payload)
    buf[15] = sum(buf[:15]) & 0xFF
    return bytes(buf)


def battery_request() -> bytes:
    return frame(CMD_BATTERY)


def realtime_request(enabled: bool) -> bytes:
    flag = 1 if enabled else 0
    return frame(CMD_REALTIME, flag, flag)


def vibrate_request(times: int) -> bytes:
    if not 1 <= times <= 10:
        raise ValueError("times must be 1-10")
    return frame(CMD_VIBRATE, times)


def parse_battery(data: bytes) -> int:
    """Return battery percentage from a 0x13 reply."""
    if not data or data[0] != CMD_BATTERY:
        raise ValueError(f"not a battery reply: {data.hex(' ')}")
    return data[1]


def _u32(data: bytes, start: int) -> int:
    return int.from_bytes(data[start : start + 4], "little")


@dataclass
class Realtime:
    steps: int
    calories_kcal: float
    distance_km: float
    active_time: int
    heart_rate: int
    temperature_c: float

    @property
    def has_heart_rate(self) -> bool:
        return self.heart_rate > 0


def parse_realtime(data: bytes) -> Realtime:
    """Decode a 0x09 live-data notification (32 bytes)."""
    if len(data) < 24 or data[0] != CMD_REALTIME:
        raise ValueError(f"not a realtime frame: {data.hex(' ')}")
    return Realtime(
        steps=_u32(data, 1),
        calories_kcal=_u32(data, 5) / 100,
        distance_km=_u32(data, 9) / 100,
        active_time=_u32(data, 13),
        heart_rate=data[21],
        temperature_c=int.from_bytes(data[22:24], "little") / 10,
    )
