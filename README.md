# hume-band

Read battery, heart rate and live activity from a **Hume Band V2** over Bluetooth LE, from a Mac (or Linux/Windows via [bleak](https://github.com/hbldh/bleak)).

## Why this exists

A security demonstration. The Hume Band V2 exposes its control channel over plain, **unauthenticated** Bluetooth LE: there is no pairing, no bonding, and no app-level secret guarding the commands. Any program in range can connect and drive the band directly — including actions the official app never surfaces to the user, such as making the band vibrate on command (`hume vibrate`).

The whole protocol here was reverse-engineered in a single session with Claude Code: scan, connect, read the GATT services, then probe commands until the replies made sense. That it took one afternoon — and that nothing on the band pushed back — is the point.

This is published for defensive and educational purposes: to show band owners and the vendor what an unauthenticated control channel allows. It only talks to a band you are next to and physically control. It sends no reset or factory-wipe commands.

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
```

On macOS, the first run asks for Bluetooth permission for your terminal app.
Close the Hume phone app (or turn off the phone's Bluetooth) if the band won't connect: it usually allows one connection at a time.

## Use

```bash
hume scan              # find nearby bands
hume battery           # Battery: 56%
hume vibrate -n 2      # buzz twice
hume hr                # stream heart rate until Ctrl+C
hume live -s 30        # steps, kcal, km, HR, skin temp for 30 s
hume -a <ADDRESS> hr   # skip scanning
```

## Protocol

Commands are 16-byte frames written to `FFF6`; replies are notifications on `FFF7`.
Byte 0 is the command, byte 15 is the checksum (sum of bytes 0-14, low byte).

| Cmd | Request | Reply |
|---|---|---|
| `0x13` | battery | byte 1 = percent |
| `0x36` | vibrate, byte 1 = number of buzzes | `36 00 … 36` ack |
| `0x09` | live data, args `01 01` on / `00 00` off | 32 bytes, ~1/s: steps `[1:5]`, kcal×100 `[5:9]`, km×100 `[9:13]`, active time `[13:17]`, HR `[21]`, temp×10 `[22:24]` (all little-endian) |

This was worked out from the band's replies and matches the common 16-byte smart-bracelet protocol; it is not official Hume documentation.
