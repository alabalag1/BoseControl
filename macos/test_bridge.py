import unittest
import io
import json
from unittest.mock import patch
from types import SimpleNamespace

import bridge
from bridge import apply_and_read, read_device, update_device
from pybmap.connection import BmapConnection
from pybmap.constants import OP_ERROR, OP_GET, OP_RESULT, OP_SETGET, OP_START, OP_STATUS
from pybmap.devices import DEVICES, nc700, qc45, qc_earbuds, ultra_open
from pybmap.errors import BmapTimeoutError
from pybmap.types import AudioSettings


class Raw(bytes):
    """A reply sent exactly as given, for drained multi-frame answers."""


class FakeTransport:
    """Answers registered requests; every other one is refused.

    responses maps (fblock, func) or (fblock, func, op) to a STATUS payload,
    an (op, payload) tuple, or Raw bytes.
    """

    def __init__(self, responses=None):
        self.responses = responses or {}
        self.sent = []

    def send_recv(self, packet, drain=False):
        self.sent.append(bytes(packet))
        key = (packet[0], packet[1])
        reply = self.responses.get((*key, packet[2]), self.responses.get(key))
        if reply is None:
            return bytes([*key, OP_ERROR, 1, 4])  # FuncNotSupp
        if isinstance(reply, Raw):
            return bytes(reply)
        op, payload = reply if isinstance(reply, tuple) else (OP_STATUS, reply)
        return bytes([*key, op, len(payload)]) + payload

    def close(self):
        pass


def mode_frames(*configs):
    return Raw(b"".join(bytes([31, 6, OP_STATUS, len(c)]) + c for c in configs))


class Headphones:
    device_info = {"name": "QuietComfort 35", "codename": "baywolf"}
    level = "high"

    def has_feature(self, name):
        return name in {"anr", "sidetone"}

    def battery(self):
        return 74

    def anr(self):
        return self.level

    def set_anr(self, value):
        self.level = value

    def sidetone(self):
        raise BmapTimeoutError("No response from device")


class BridgeTests(unittest.TestCase):
    def test_server_reuses_connection_and_closes_at_eof(self):
        device = Headphones()
        device.has_feature = lambda name: name == "anr"
        device.close = lambda: closed.append(True)
        closed = []
        requests = [{}, {"address": "AA", "deviceType": "qc35",
                         "control": "anr", "value": "low",
                         "previous": {"battery": 74, "anr": "high", "unavailable": []}}]
        output = io.StringIO()
        with patch.object(bridge.pybmap, "find_bmap_device", return_value=("AA", "qc35")), \
             patch.object(bridge.pybmap, "connect", return_value=device) as connect:
            bridge.serve(io.StringIO("".join(json.dumps(r) + "\n" for r in requests)), output)
        replies = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual([r["snapshot"]["anr"] for r in replies], ["high", "low"])
        self.assertEqual(connect.call_count, 1)
        self.assertEqual(closed, [True])

    def test_server_survives_invalid_json(self):
        output = io.StringIO()
        bridge.serve(io.StringIO('invalid\n{"check":true}\n'), output)
        replies = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertIn("error", replies[0])
        self.assertEqual(replies[1], {"ready": True})

    def test_server_reconnects_after_failed_write_without_replaying_it(self):
        device = Headphones()
        device.has_feature = lambda name: name == "anr"
        closed, writes = [], []
        device.close = lambda: closed.append(True)
        def failed_write(value):
            writes.append(value)
            raise BmapTimeoutError("No response from device")
        device.set_anr = failed_write
        requests = [{"address": "AA", "deviceType": "qc35", "control": "anr",
                     "value": "low", "previous": {"anr": "high", "unavailable": []}},
                    {"address": "AA", "deviceType": "qc35"}]
        output = io.StringIO()
        with patch.object(bridge.pybmap, "connect", return_value=device) as connect:
            bridge.serve(io.StringIO("".join(json.dumps(r) + "\n" for r in requests)), output)
        replies = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertIn("warning", replies[0])
        self.assertEqual(replies[1]["snapshot"]["anr"], "high")
        self.assertEqual(connect.call_count, 2)
        self.assertEqual(writes, ["low"])
        self.assertEqual(len(closed), 2)

    def test_battery_timeout_keeps_other_controls(self):
        device = Headphones()
        device.battery = device.sidetone
        snapshot = read_device(device)
        self.assertIsNone(snapshot["battery"])
        self.assertEqual(snapshot["anr"], "high")
        self.assertIn("Battery", snapshot["unavailable"])

    def test_missing_eq_response_keeps_other_controls(self):
        device = Headphones()
        device.has_feature = lambda name: name in {"eq", "anr"}
        device.eq = lambda: None
        snapshot = read_device(device)
        self.assertIsNone(snapshot["eq"])
        self.assertEqual(snapshot["anr"], "high")
        self.assertIn("Equalizer", snapshot["unavailable"])

    def test_audio_update_refreshes_externally_changed_mode(self):
        device = Headphones()
        device.has_feature = lambda name: name in {"current_mode", "audio_settings"}
        device.set_cnc = lambda value: None
        device.mode_idx = lambda: 1
        device.audio_settings = lambda: AudioSettings(3, False, 0, False, True)
        snapshot, warning = apply_and_read(device, "noise", 3,
                                           {"mode": 0, "unavailable": []})
        self.assertEqual(snapshot["mode"], 1)
        self.assertEqual(snapshot["audio"]["cnc_level"], 3)
        self.assertIsNone(warning)

    def test_update_reads_only_changed_setting(self):
        device = Headphones()
        previous = read_device(device)
        device.battery = lambda: self.fail("read battery during ANR update")
        device.sidetone = lambda: self.fail("read sidetone during ANR update")
        snapshot, warning = apply_and_read(device, "anr", "low", previous)
        self.assertEqual(snapshot["anr"], "low")
        self.assertEqual(snapshot["battery"], 74)
        self.assertEqual(snapshot["unavailable"], ["Sidetone"])
        self.assertIsNone(warning)

    def test_eq_verification_reuses_single_readback(self):
        device = Headphones()
        device.has_feature = lambda name: name == "eq"
        device.set_eq = lambda *_: None
        reads = iter([[SimpleNamespace(band_id=i, name=str(i), min_val=-10,
                                       max_val=10, current=0) for i in range(3)]])
        device.eq = lambda: next(reads)
        snapshot, warning = apply_and_read(device, "eq", [1, 0, 0], {"battery": 74})
        self.assertEqual([band["value"] for band in snapshot["eq"]], [0, 0, 0])
        self.assertIn("confirm", warning)

    def test_qc35_reports_only_available_controls_and_read_failures(self):
        snapshot = read_device(Headphones())
        self.assertEqual(snapshot["battery"], 74)
        self.assertEqual(snapshot["anr"], "high")
        self.assertNotIn("eq", snapshot)
        self.assertIsNone(snapshot["sidetone"])
        self.assertEqual(snapshot["unavailable"], ["Sidetone"])

    def test_anr_is_read_back_after_update(self):
        device = Headphones()
        update_device(device, "anr", "low")
        self.assertEqual(read_device(device)["anr"], "low")

    def test_eq_uses_band_ids_and_preserves_hardware_limits(self):
        device = Headphones()
        device.has_feature = lambda name: name == "eq"
        device.eq = lambda: [
            SimpleNamespace(band_id=i, name=name, min_val=-6, max_val=8, current=i)
            for i, name in ((2, "Treble"), (0, "Bass"), (1, "Mid"))
        ]
        self.assertEqual(read_device(device)["eq"], [
            {"id": i, "name": name, "minimum": -6, "maximum": 8, "value": i}
            for i, name in enumerate(("Bass", "Mid", "Treble"))
        ])

    def test_unsupported_control_is_rejected_before_write(self):
        with self.assertRaisesRegex(ValueError, "unavailable"):
            update_device(Headphones(), "eq", [0, 0, 0])


class RegistryTests(unittest.TestCase):
    """Run the bridge over every device config the library registers."""

    def test_every_device_reads_without_crashing(self):
        for key, module in DEVICES.items():
            with self.subTest(device=key):
                snapshot = read_device(BmapConnection(FakeTransport(), module))
                self.assertEqual(snapshot["model"], module.DEVICE_INFO["name"])
                self.assertIn("Battery", snapshot["unavailable"])
                self.assertIsInstance(snapshot["readOnly"], list)

    def test_direct_cnc_devices_expose_level_and_write_it(self):
        transport = FakeTransport({(1, 5): bytes([11, 3, 1])})
        device = BmapConnection(transport, qc_earbuds)
        previous = read_device(device)
        self.assertEqual(previous["cnc"], {"level": 3, "maximum": 10})
        self.assertNotIn("audio", previous)
        transport.responses[(1, 5)] = bytes([11, 6, 1])
        snapshot, warning = apply_and_read(device, "noise", 6, previous)
        self.assertIsNone(warning)
        self.assertIn(bytes([1, 5, OP_SETGET, 2, 6, 1]), transport.sent)
        self.assertEqual(snapshot["cnc"]["level"], 6)

    def test_read_only_features_are_reported_and_never_written(self):
        transport = FakeTransport()
        device = BmapConnection(transport, nc700)
        snapshot = read_device(device)
        self.assertTrue({"eq", "sidetone", "multipoint"} <= set(snapshot["readOnly"]))
        self.assertNotIn("noise", snapshot["readOnly"])
        sent = len(transport.sent)
        with self.assertRaisesRegex(ValueError, "read-only"):
            update_device(device, "eq", [0, 0, 0])
        self.assertEqual(len(transport.sent), sent)


class ModeConfigTests(unittest.TestCase):
    """Real-shaped ModeConfig frames, from upstream's connection tests."""

    # QC45 47-byte STATUS: idx 3, editable+configured, "Music", cnc 5.
    MUSIC = (bytes([3, 0, 0, 1, 1, 0]) + b"Music".ljust(32, b"\x00")
             + bytes([0, 0, 0, 0, 5, 0, 0, 0, 0]))
    QUIET = (bytes([0, 0, 0, 0, 1, 0]) + b"Quiet".ljust(32, b"\x00")
             + bytes([0, 0, 0, 0, 0, 0, 0, 0, 0]))
    # Ultra Open 48-byte STATUS: idx 1, configured but not editable, "Still".
    STILL = bytes([1, 0, 0, 0, 1, 0]) + b"Still".ljust(32, b"\x00") + bytes(10)

    def qc45(self, active):
        return FakeTransport({
            (31, 3, OP_GET): bytes([active]),
            (31, 1): mode_frames(self.QUIET, self.MUSIC),
            (31, 6): self.MUSIC,
            (1, 5): bytes([11, 5, 1]),
        })

    def test_fixed_modes_are_listed_and_switchable(self):
        transport = FakeTransport({(31, 3, OP_GET): bytes([0]), (31, 1): mode_frames(self.STILL),
                                   (31, 3, OP_START): (OP_RESULT, b"")})
        device = BmapConnection(transport, ultra_open)
        snapshot = read_device(device)
        self.assertEqual([(p["id"], p["name"]) for p in snapshot["profiles"]], [(1, "Still")])
        _, warning = apply_and_read(device, "mode", 1, snapshot)
        # The fake has no EQ reply, so only the re-read can warn, not the switch.
        self.assertNotIn("mode", (warning or "").lower())
        self.assertIn(bytes([31, 3, OP_START, 2, 1, 0]), transport.sent)

    def test_editable_slot_devices_still_hide_non_editable_extras(self):
        snapshot = read_device(BmapConnection(self.qc45(3), qc45))
        names = [p["name"] for p in snapshot["profiles"]]
        self.assertIn("Music", names)
        self.assertEqual(snapshot["cnc"], {"level": 5, "maximum": 10})

    def test_qc45_noise_writes_the_active_custom_mode(self):
        transport = self.qc45(3)
        device = BmapConnection(transport, qc45)
        previous = read_device(device)
        _, warning = apply_and_read(device, "noise", 7, previous)
        self.assertIsNone(warning)
        write = next(p for p in transport.sent if p[:3] == bytes([31, 6, OP_SETGET]))
        self.assertEqual(write[3], 39)
        self.assertEqual((write[4], write[4 + 35]), (3, 7))

    def test_qc45_noise_on_a_preset_warns_without_writing(self):
        transport = self.qc45(0)
        device = BmapConnection(transport, qc45)
        _, warning = apply_and_read(device, "noise", 7, read_device(device))
        self.assertIn("not editable", warning)
        self.assertFalse(any(p[2] == OP_SETGET for p in transport.sent))

    def test_nc700_noise_is_writable_through_direct_cnc(self):
        transport = FakeTransport({(1, 5): bytes([11, 2, 1])})
        device = BmapConnection(transport, nc700)
        previous = read_device(device)
        self.assertNotIn("noise", previous["readOnly"])
        _, warning = apply_and_read(device, "noise", 4, previous)
        self.assertIsNone(warning)
        self.assertIn(bytes([1, 5, OP_SETGET, 2, 4, 1]), transport.sent)


if __name__ == "__main__":
    unittest.main()
