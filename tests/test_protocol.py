from hume_band import protocol as p

# Real frames captured from a Hume Band V2.
BATTERY_REPLY = bytes.fromhex("13 38 00 39 21 00 39 29 3e 55 3e 00 00 20 00 f8")
REALTIME = bytes.fromhex(
    "09 0c 04 00 00 2f 0c 00 00 42 00 00 00 75 01 00 00 00 00 00 00 5b 65 01 00 00 00 00 00 00 75 30"
)


def test_frame_checksum():
    assert p.battery_request() == bytes([0x13] + [0] * 14 + [0x13])
    assert p.realtime_request(True)[:3] == bytes([0x09, 1, 1])
    assert p.realtime_request(True)[15] == 0x0B

    assert p.vibrate_request(3) == bytes([0x36, 3] + [0] * 13 + [0x39])


def test_parse_battery():
    assert p.parse_battery(BATTERY_REPLY) == 56


def test_parse_realtime():
    r = p.parse_realtime(REALTIME)
    assert r.steps == 1036
    assert r.calories_kcal == 31.19
    assert r.distance_km == 0.66
    assert r.heart_rate == 91
    assert r.temperature_c == 35.7
