"""Run with python -m unittest discover -s desktop (requires a display)."""

import errno
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from app import App, MODELS, target
from pybmap.devices import DEVICES
from pybmap import linux, windows


class DiscoveryTests(unittest.TestCase):
    def test_manual(self):
        self.assertEqual(target("aa-00-11-22-33-44", "QC35 / QC35 II"),
                         {"address": "AA:00:11:22:33:44", "deviceType": "qc35"})
        with self.assertRaises(ValueError):
            target("123", "QC35 / QC35 II")
        with self.assertRaises(ValueError):
            target("AA:00:11:22:33:44", "")

    def test_every_library_device_is_offered(self):
        self.assertEqual(sorted(MODELS.values()), sorted(DEVICES))

    def test_windows_names(self):
        for name, model in [("Bose QC35 II", "qc35"),
                            ("QC Ultra Headphones (2nd Gen)", "qc_ultra2"),
                            ("QuietComfort Ultra Earbuds II", "qc_ultra2_earbuds"),
                            ("Bose QC Ultra Earbuds", None),  # first generation
                            ("Bose QC Ultra Headphones", None),
                            ("Bose QC45", "qc45"), ("Alex's QC45", "qc45"),
                            ("Bose QC Headphones", "qc_prince"),
                            ("Bose QC Earbuds", "qc_earbuds"), ("Bose QC Earbuds II", None),
                            ("Bose NC 700 HP", "nc700"),
                            ("Bose Ultra Open Earbuds", "ultra_open"),
                            ("AirPods Pro", None)]:
            with patch.object(windows, "paired_devices", return_value=[("AA", name, True)]):
                self.assertEqual(windows.find_bmap_device()[1], model)

    def test_linux_connect(self):
        sock = Mock()
        sock.getsockopt.return_value = 0
        with patch.object(linux.ctypes, "CDLL") as libc, \
                patch.object(linux.ctypes, "get_errno", return_value=errno.EINPROGRESS), \
                patch.object(linux.select, "select", return_value=([], [sock], [])):
            libc.return_value.connect.return_value = -1
            linux.connect_rfcomm(sock, "00:11:22:33:44:55", 8)
            libc.return_value.connect.assert_called_once_with(
                sock.fileno(), bytes.fromhex("1f005544332211000800"), 10)
            sock.getsockopt.assert_called_once()


class DesktopTests(unittest.TestCase):
    def test_controls(self):
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        app = App(root)
        reply = {"address": "AA", "snapshot": {"model": "QC35", "anr": "low",
                                               "battery": 75, "prompts": False}}
        app.display(reply)
        root.update_idletasks()
        self.assertEqual(len(app.nav.winfo_children()), 2)
        reply["snapshot"] = {
            "model": "Ultra", "audio": {"anc_toggle": True, "wind_block": False,
                                         "cnc_level": 3, "spatial": 2},
            "eq": [{"name": n, "minimum": -10, "maximum": 10, "value": i}
                   for i, n in enumerate(["Bass", "Mid", "Treble"])],
        }
        app.display(reply)
        root.update_idletasks()
        self.assertEqual(len(app.nav.winfo_children()), 3)
        app.run = Mock()

        def descendants(w):
            for child in w.winfo_children():
                yield child
                yield from descendants(child)

        def sliders():
            return [w for w in descendants(app.body) if w.bind("<B1-Motion>")]

        def activate(label):
            for w in descendants(root):
                if isinstance(w, tk.Canvas) and any(
                        w.type(i) == "text" and w.itemcget(i, "text") == label
                        for i in w.find_all()):
                    w.event_generate("<Button-1>")
                    root.update()
                    return
            self.fail(f"Missing control: {label}")

        root.deiconify()
        root.update()
        sliders()[0].event_generate("<Button-1>", x=0, y=4)
        root.update()
        activate("Apply")
        self.assertEqual(app.run.call_args.args[0]["value"], 10)
        activate("Equalizer")
        self.assertEqual(len(sliders()), 3)
        activate("Apply EQ")
        self.assertEqual(app.run.call_args.args[0]["value"], [0, 1, 2])
        activate("Reset to flat")
        activate("Apply EQ")
        self.assertEqual(app.run.call_args.args[0]["value"], [0, 0, 0])
        activate("Device")
        self.assertEqual(app.tab, "Device")
        activate("Listening")
        self.assertEqual(app.tab, "Listening")
        activate("Disconnect")
        self.assertIsNone(app.snapshot)

    def test_direct_cnc_and_read_only_controls(self):
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        app = App(root)
        app.run = Mock()
        app.display({"address": "AA", "snapshot": {
            "model": "Bose Noise Cancelling Headphones 700", "cnc": {"level": 4, "maximum": 10},
            "eq": [{"name": n, "minimum": -10, "maximum": 10, "value": 0}
                   for n in ("Bass", "Mid", "Treble")],
            "multipoint": True, "readOnly": ["eq", "multipoint"]}})
        root.update_idletasks()

        def texts(widget):
            for child in widget.winfo_children():
                if isinstance(child, tk.Label):
                    yield child.cget("text")
                if isinstance(child, tk.Canvas):
                    yield from (child.itemcget(i, "text") for i in child.find_all()
                                if child.type(i) == "text")
                yield from texts(child)

        self.assertIn("Cancellation strength", list(texts(app.body)))
        self.assertIn("6/10", list(texts(app.body)))
        app.show_page("Equalizer")
        shown = list(texts(app.body))
        self.assertNotIn("Apply EQ", shown)
        self.assertTrue(any("read-only" in t for t in shown))
        app.show_page("Device")
        self.assertIn("On · read-only", list(texts(app.body)))


class USBTests(unittest.TestCase):
    def test_windows_composite_devices(self):
        from pybmap import usb
        ids = [r"USB\VID_05A7&PID_4082\A", r"USB\VID_05A7&PID_4082&MI_00\B",
               r"USB\VID_1234&PID_4082\C", r"usb\vid_05a7&pid_4020\D"]
        self.assertEqual(list(usb._windows_products(ids)), [0x4082, 0x4020])
        with patch.object(usb.sys, "platform", "win32"), patch.object(
                usb, "_windows_ids", return_value=ids):
            names = usb.connected_usb()
        self.assertEqual(names, ["QuietComfort 35 II", "QuietComfort Ultra Headphones (2nd Gen)"])

    def test_linux_sysfs(self):
        from pathlib import Path
        import tempfile
        from pybmap import usb
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for device, vendor in [("1-2", "05a7"), ("1-1", "ff00")]:
                path = root / device
                path.mkdir()
                (path / "idVendor").write_text(vendor + "\n")
                (path / "idProduct").write_text("4082\n")
            (root / "interface-without-device-ids").mkdir()
            self.assertEqual(list(usb._linux_products(root)), [0x4082])
            (root / "1-2/idProduct").unlink()
            self.assertEqual(list(usb._linux_products(root)), [])

    def test_usb_status_survives_bluetooth_error_and_clears_on_unplug(self):
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        with patch("app.connected_usb", side_effect=[["QuietComfort 35"], []]):
            app = App(root)
            app.results.put({"error": "Bluetooth unavailable"})
            app.finish()
            self.assertIn("QuietComfort 35", app.usb.cget("text"))
            app.poll_usb()
            self.assertEqual(app.usb.cget("text"), "")


class RelayTests(unittest.TestCase):
    def test_guest_sends_only_one_control_and_consumes_matching_reply(self):
        import json
        import tempfile
        from pathlib import Path
        from relay import MacSession, publish
        with tempfile.TemporaryDirectory() as folder:
            session = MacSession(folder)

            def host(_):
                request = json.loads((Path(folder) / "request.json").read_text())
                self.assertEqual(set(request), {"id", "control", "value"})
                self.assertEqual(request["control"], "anr")
                self.assertEqual(request["value"], "high")
                publish(Path(folder) / (request["id"] + ".json"), {"snapshot": {"anr": "high"}})

            with patch("relay.time.sleep", side_effect=host):
                reply = session.request({"control": "anr", "value": "high", "previous": {}})
            self.assertEqual(reply["snapshot"]["anr"], "high")
            self.assertEqual(len(list(Path(folder).glob("*.json"))), 1)
