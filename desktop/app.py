"""Bose Control desktop client for Windows and Linux."""

from pathlib import Path
from queue import Queue, Empty
import os
import re
import sys
from threading import Thread
import tkinter as tk
from tkinter import font

# Source checkout and portable builds use the same bridge as the Swift client.
ROOT = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "desktop"), str(ROOT / "python"), str(ROOT / "macos")]
from bridge import BridgeSession
from controls import Theme, BG, CARD, SIDE, GREEN, MUTED, EDGE, TEXT, ACTIVE, TILE, icon, rounded
from pybmap.devices import DEVICES
from pybmap.usb import connected_usb

# Short button labels for the manual connection picker. Every device type
# pybmap registers is offered; a new one falls back to its library name.
LABELS = {
    "qc_ultra2": "QC Ultra Headphones 2", "qc_ultra2_earbuds": "QC Ultra Earbuds 2",
    "qc35": "QC35 / QC35 II", "qc_prince": "QC Headphones", "qc_earbuds": "QC Earbuds",
    "qc45": "QC45", "ultra_open": "Ultra Open Earbuds", "nc700": "NC 700",
}
MODELS = {LABELS.get(key, module.DEVICE_INFO["name"].removeprefix("Bose ")): key
          for key, module in DEVICES.items()}


def target(address, model):
    if not address.strip():
        return {}
    mac = address.strip().replace("-", ":").upper()
    if not re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", mac):
        raise ValueError("Enter a Bluetooth address like 01:23:45:67:89:AB.")
    if model not in MODELS:
        raise ValueError("Select the model for this Bluetooth address.")
    return {"address": mac, "deviceType": MODELS[model]}


class App(Theme):
    def __init__(self, root, relay=None):
        super().__init__(root)
        self.root, self.relay = root, relay
        p = self.px
        root.title("Bose Control")
        root.config(bg=BG)
        root.minsize(p(785), p(500))
        root.geometry(f"{p(1000)}x{min(p(790), root.winfo_screenheight()-p(95))}")
        self.address, self.model = tk.StringVar(), tk.StringVar()
        self.session = relay or BridgeSession()
        self.busy = False
        self.results = Queue()
        self.drafts = {}
        self.snapshot = None
        self.locked = set()
        self.tab = "Listening"
        self.art = tk.PhotoImage(file=Path(__file__).with_name("headphones.png")
                                 if not getattr(sys, "frozen", False) else ROOT / "headphones.png")
        # Tk zoom/subsample uses integer ratios. Keep the illustration inside
        # the hero even at fractional Windows display scales.
        from fractions import Fraction
        ratio = Fraction(min(8, round(4*self.scale)), 8)
        if ratio != 1:
            scaled = tk.PhotoImage()
            root.tk.call(str(scaled), "copy", str(self.art), "-zoom", ratio.numerator,
                         "-subsample", ratio.denominator)
            self.art = scaled
        self.sidebar = tk.Frame(root, bg=SIDE, width=p(200))
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        brand = tk.Frame(self.sidebar, bg=SIDE)
        brand.pack(fill="x", padx=p(20), pady=(p(25), p(32)))
        mark = tk.Canvas(brand, width=p(36), height=p(36), bg=SIDE, highlightthickness=0)
        mark.pack(side="left")
        rounded(mark, 1, 1, p(34), p(34), p(10), ACTIVE)
        icon(mark, "headphones", p(7), p(7), p(22), GREEN)
        self.text(brand, "Bose Control", 16, bold=True).pack(side="left", padx=p(10))
        self.nav = tk.Frame(self.sidebar, bg=SIDE)
        self.nav.pack(fill="x", padx=p(16))
        self.connection = self.text(self.sidebar, "", 12, GREEN, True)
        self.connection.pack(side="bottom", anchor="w", padx=p(20), pady=(p(8), p(23)))
        self.usb = self.text(self.sidebar, "", 12, MUTED, wraplength=p(160))
        self.usb.pack(side="bottom", anchor="w", padx=p(20), pady=p(8))
        self.poll_usb()
        self.disconnect = self.button(self.sidebar, "Disconnect", self.setup, kind="plain")
        tk.Frame(root, bg=EDGE, width=1).pack(side="left", fill="y")
        main = tk.Frame(root, bg=BG)
        main.pack(fill="both", expand=True)
        header = tk.Frame(main, bg=BG)
        header.pack(fill="x", padx=p(28), pady=(p(22), p(17)))
        self.heading = self.text(header, "", 28, bold=True)
        self.heading.pack(side="left")
        self.refresh = self.button(header, "Refresh", lambda: self.run({}), glyph="refresh")
        self.status = self.text(header, "", 13, GREEN, wraplength=p(300))
        self.status.pack(side="right", padx=p(12))
        self.scroll = tk.Canvas(main, bd=0, bg=BG, highlightthickness=0, yscrollincrement=p(20))
        self.rail = tk.Canvas(main, bd=0, width=p(7), bg=BG, highlightthickness=0)
        self.rail.pack(side="right", fill="y")
        self.rail.bind("<Button-1>", self.scroll_to)
        self.rail.bind("<B1-Motion>", self.scroll_to)
        self.scroll.configure(yscrollcommand=self.show_scroll)
        self.scroll.pack(fill="both", expand=True)
        self.body = tk.Frame(self.scroll, bg=BG)
        inner = self.scroll.create_window(p(28), 0, window=self.body, anchor="nw")
        self.scroll.bind("<Configure>", lambda e: self.scroll.itemconfigure(inner, width=e.width-p(56)))
        self.body.bind("<Configure>", lambda e: self.scroll.config(
            scrollregion=(0, 0, e.width+p(56), e.height)))
        root.bind("<MouseWheel>", lambda e: self.wheel(-1 if e.delta > 0 else 1))
        root.bind("<Button-4>", lambda _: self.wheel(-1))
        root.bind("<Button-5>", lambda _: self.wheel(1))
        root.bind("<Next>", lambda _: self.scroll.yview_scroll(1, "pages"))
        root.bind("<Prior>", lambda _: self.scroll.yview_scroll(-1, "pages"))
        root.bind("<Control-r>", lambda _: self.run({}) if self.snapshot else None)
        self.setup()

    def show_scroll(self, first, last):
        self.rail.delete("all")
        h = self.rail.winfo_height()
        if float(last)-float(first) < .999:
            self.rail.create_line(self.px(3), float(first)*h, self.px(3), float(last)*h,
                                  width=self.px(4), fill="#556157", capstyle="round")

    def scroll_to(self, event):
        first, last = self.scroll.yview()
        self.scroll.yview_moveto(event.y/max(1, self.rail.winfo_height()) - (last-first)/2)

    def wheel(self, delta):
        if self.body.winfo_height() > self.scroll.winfo_height():
            self.scroll.yview_scroll(3*delta, "units")

    def poll_usb(self):
        try:
            devices = connected_usb()
            label = "USB detected\n" + ", ".join(devices) if devices else ""
        except OSError:
            label = "USB detection unavailable"
        self.usb.config(text=label)
        self.root.after(2500, self.poll_usb)

    def clear(self):
        for frame in (self.body, self.nav):
            for widget in frame.winfo_children():
                widget.destroy()

    def setup(self):
        if self.busy:
            return
        self.clear()
        self.session.close()
        self.session = self.relay or BridgeSession()
        self.snapshot = None
        self.drafts.clear()
        self.tab = "Listening"
        self.disconnect.pack_forget()
        self.refresh.pack_forget()
        self.connection.config(text="●   Disconnected", fg=MUTED)
        self.status.config(text="")
        self.heading.config(text="Connect headphones")
        self.hero("Bose Control", "Connect your headphones to get started.")
        p = self.px
        frame = self.panel(self.body)
        self.text(frame, "Bluetooth via Mac" if self.relay else "Bluetooth", 17, bold=True).pack(anchor="w")
        hint = "Connect your headphones in macOS Bluetooth settings." if self.relay else (
            "Pair your headphones in Windows Bluetooth settings." if sys.platform == "win32"
            else "Pair your headphones in Bluetooth settings.")
        self.text(frame, hint, 14, MUTED).pack(anchor="w", pady=(p(6), p(18)))
        self.button(frame, "Connect via Mac" if self.relay else "Find headphones",
                    lambda: self.run({}), glyph="bluetooth", kind="primary", width=178, height=40).pack(anchor="w")
        if self.relay:
            return
        manual = self.panel(self.body)
        self.text(manual, "Connect manually", 16, bold=True).pack(anchor="w")
        self.options(manual, "model", self.model.get(), [(k, k) for k in MODELS])
        self.text(manual, "Bluetooth address", 13, MUTED).pack(anchor="w", pady=p(6))
        row = tk.Frame(manual, bg=CARD)
        row.pack(fill="x")
        self.button(row, "Connect", self.manual).pack(side="right", padx=(p(12), 0))
        entry = tk.Entry(row, font=self.face(), textvariable=self.address, bg=BG, fg=TEXT,
                         insertbackground=TEXT, relief="flat", highlightthickness=1,
                         highlightcolor=GREEN, highlightbackground=EDGE)
        entry.pack(fill="x", expand=True, ipady=p(7))
        entry.bind("<Return>", lambda _: self.manual())

    def manual(self):
        try:
            request = target(self.address.get(), self.model.get())
            if not request:
                raise ValueError("Enter the Bluetooth address from your device settings.")
        except ValueError as error:
            self.status.config(text=str(error), fg="#ffc091")
            return
        self.run(request)

    def update(self, control, value):
        if not self.busy:
            self.run({"control": control, "value": value, "previous": self.snapshot})

    def run(self, request):
        if self.busy:
            return
        self.busy = True
        self.pending = request.get("control")
        self.status.config(text="Saving…" if self.pending else "Reading headphones…", fg=GREEN)
        self.root.config(cursor="watch")

        def work():
            try:
                self.results.put(self.session.request(request))
            except Exception as error:
                self.results.put({"error": str(error) or type(error).__name__})

        Thread(target=work, daemon=True).start()
        self.root.after(80, self.finish)

    def finish(self):
        try:
            reply = self.results.get_nowait()
        except Empty:
            self.root.after(80, self.finish)
            return
        self.busy = False
        self.root.config(cursor="")
        if "error" in reply:
            self.setup()
            self.status.config(text=reply["error"], fg="#ffc091")
        else:
            if self.pending in (None, "mode"):
                self.drafts.clear()
            else:
                self.drafts.pop(self.pending, None)
            self.display(reply)

    def hero(self, title, subtitle, battery=None, mode=None):
        p = self.px
        c = tk.Canvas(self.body, height=p(175), width=1, bg=BG, highlightthickness=0)
        c.pack(fill="x", pady=(0, p(16)))
        def draw(e):
            c.delete("all")
            w, h = e.width, e.height
            # Match the Mac's 175-point panel, with 24 points of padding
            # around a 154-point slot for the headphones and three rings.
            radius = p(21)
            rounded(c, 1, 1, w//2+radius, h-2, radius, "#1c211f", "#3e4d38")
            rounded(c, w//2-radius, 1, w-w//2+radius-1, h-2, radius, "#293826", "#3e4d38")
            left, right = (28, 33, 31), (41, 56, 38)
            for i in range(32):
                color = "#%02x%02x%02x" % tuple(
                    round(a+(b-a)*i/31) for a, b in zip(left, right))
                x = radius + (w-2*radius)*i//32
                end = radius + (w-2*radius)*(i+1)//32
                c.create_rectangle(x, 2, end, h-2, fill=color, outline="")
            c.create_image(w-p(101), h/2, image=self.art)
            y = p(55) if battery is not None or mode else p(70)
            available = w-p(212)
            for label, top, size, color, bold in [(title, y, 30, TEXT, True),
                                                  (subtitle, y+p(36), 14, MUTED, False)]:
                face = font.Font(font=self.face(size, bold))
                while len(label) > 1 and face.measure(label) > available:
                    label = label[:-2] + "…"
                c.create_text(p(25), top, text=label, anchor="w", font=face, fill=color)
            x = p(25)
            for label, glyph in [(f"{battery}%" if battery is not None else "", "battery"),
                                  (mode, "wave")]:
                if not label:
                    continue
                face = font.Font(font=self.face(12, True))
                length = face.measure(label)+p(48)
                if x + length > w-p(200):
                    continue
                rounded(c, x, p(112), length, p(29), p(14), ACTIVE)
                if glyph == "battery":
                    rounded(c, x+p(12), p(122), p(16), p(9), p(2), ACTIVE, GREEN)
                    c.create_rectangle(x+p(29), p(125), x+p(30), p(128), fill=GREEN, outline="")
                    c.create_rectangle(x+p(14), p(124), x+p(14+12*battery/100), p(129),
                                       fill=GREEN, outline="")
                else:
                    icon(c, glyph, x+p(12), p(119), p(15), GREEN)
                c.create_text(x+p(36), p(126), text=label, anchor="w", font=face, fill=GREEN)
                x += length+p(9)
        c.bind("<Configure>", draw)

    def options(self, parent, key, current, options, modes=False):
        p = self.px
        if key in self.locked:
            label = next((name for name, value in options if value == current), current)
            self.read_only(parent, label)
            return
        row = tk.Frame(parent, bg=CARD)
        row.pack(fill="x", pady=(p(12), 0))
        cols = min(4, len(options))
        for i in range(cols):
            row.columnconfigure(i, weight=1, uniform="options")
        def select(value):
            if key == "model":
                self.model.set(value)
                self.setup()
            elif value != current:
                self.update(key, value)
        for i, (name, value) in enumerate(options):
            glyph = {0: "quiet", 1: "aware", 2: "wave", 3: "cinema"}.get(value, "eq")
            item = self.button(row, name, lambda v=value: select(v), selected=value == current,
                               width=1, height=68 if modes else 36, glyph=glyph if modes else "",
                               kind="mode" if modes else "button")
            item.grid(row=i//cols, column=i%cols, sticky="ew",
                      padx=(0 if i%cols == 0 else p(9), 0), pady=(p(8) if i>=cols else 0, 0))

    def toggle(self, parent, label, key, value):
        if value is None:
            return
        row = tk.Frame(parent, bg=CARD)
        row.pack(fill="x", pady=self.px(4))
        self.text(row, label).pack(side="left")
        if key in self.locked:
            self.text(row, ("On" if value else "Off") + " · read-only", 13, MUTED).pack(side="right")
        else:
            self.switch(row, value, lambda v: self.update(key, v)).pack(side="right")

    def read_only(self, parent, value):
        self.text(parent, f"{value} · read-only on this model", 13, MUTED).pack(
            anchor="w", pady=(self.px(10), 0))

    def section(self, name):
        frame = self.panel(self.body)
        self.text(frame, name, 15, bold=True).pack(anchor="w")
        return frame

    def divider(self, parent):
        tk.Frame(parent, height=1, bg=EDGE).pack(fill="x", pady=self.px(10))

    def level(self, parent, name, level, low, high, enabled=True):
        p = self.px
        row = tk.Frame(parent, bg=CARD)
        row.pack(fill="x", pady=(p(9), 0))
        self.text(row, name, 14, TEXT if enabled else MUTED, width=8 if low < 0 else 0).pack(side="left")
        number = self.text(row, "", 14, GREEN if enabled else MUTED, True, width=5)
        number.pack(side="right", padx=(p(14), 0))
        self.slider(row, level, low, high, enabled).pack(side="left", expand=True, fill="x", padx=(p(15), 0))
        def show(*_):
            value = level.get()
            number.config(text=(f"{value:+d}" if value else "0") if low < 0 else f"{value}/{high}")
        level.trace_add("write", show)
        show()

    def listening(self, data):
        p = self.px
        if data.get("profiles"):
            self.options(self.section("Listening modes"), "mode", data.get("mode"),
                         [(a["name"], a["id"]) for a in data["profiles"]], True)
        if data.get("anr"):
            self.options(self.section("Noise cancellation"), "anr", data["anr"],
                         [(v.title(), v) for v in ("off", "low", "wind", "high")])
        audio, cnc = data.get("audio"), data.get("cnc")
        if cnc:
            # Models without [31.10] audio settings report a level and maximum.
            self.noise(self.section("Noise control"), cnc["level"], cnc["maximum"],
                       "noise" not in self.locked,
                       "Read-only on this model.")
        if audio:
            frame = self.section("Noise control")
            enabled = audio["anc_toggle"] and not audio["wind_block"]
            self.noise(frame, audio["cnc_level"], 10, enabled,
                       "Enable cancellation and turn off wind block to adjust.")
            self.divider(frame)
            self.toggle(frame, "Noise cancellation", "anc", audio["anc_toggle"])
            self.toggle(frame, "Wind block", "wind", audio["wind_block"])
            self.options(self.section("Immersive audio"), "spatial",
                         {0: "off", 1: "room", 2: "head"}.get(audio["spatial"]),
                         [("Off", "off"), ("Still", "room"), ("Motion", "head")])

    def noise(self, frame, level, maximum, enabled, disabled_hint):
        """Cancellation strength slider; the library's scale is inverted."""
        p = self.px
        strength = tk.IntVar(value=self.drafts.get("noise", maximum-level))
        self.level(frame, "Cancellation strength", strength, 0, maximum, enabled)
        actions = tk.Frame(frame, bg=CARD, height=p(30))
        actions.pack_propagate(False)
        actions.pack(fill="x", pady=(p(6), 0))
        hint = "More surroundings" if enabled else disabled_hint
        self.text(actions, hint, 12, MUTED).pack(side="left")
        more = self.text(actions, "More cancellation", 12, MUTED)
        if enabled:
            more.pack(side="right")
        apply = self.button(actions, "Apply", lambda: self.update("noise", maximum-strength.get()),
                            kind="primary", height=30, width=84)
        def changed(*_):
            self.drafts["noise"] = strength.get()
            if strength.get() == maximum-level:
                apply.pack_forget()
                more.pack(side="right")
            else:
                more.pack_forget()
                apply.pack(side="right")
        strength.trace_add("write", changed)
        if enabled and strength.get() != maximum-level:
            changed()

    def equalizer(self, data):
        eq = self.section("Three-band equalizer")
        bands = data["eq"]
        levels = [tk.IntVar(value=v) for v in self.drafts.get("eq", [b["value"] for b in bands])]
        p = self.px
        graph = tk.Canvas(eq, width=1, height=p(148), bg=CARD, highlightthickness=0)
        graph.pack(fill="x", pady=p(12))
        limit = max(1, *(max(abs(b["minimum"]), abs(b["maximum"])) for b in bands))

        def plot(event=None):
            graph.delete("all")
            w, h = graph.winfo_width(), graph.winfo_height()
            mid, amp = h/2, h/2-p(16)
            start, end = p(64), w-p(44)
            rounded(graph, 1, 1, w-2, h-2, p(12), SIDE)
            for i in range(-2, 3):
                y = mid-amp*i/2
                graph.create_line(p(40), y, w-p(20), y, fill=EDGE if i else "#47564b")
                if i % 2 == 0:
                    graph.create_text(p(20), y, text=f"{i*limit//2:+d}" if i else "0",
                                      fill=MUTED, font=self.face(11))
            points = []
            for i, v in enumerate(levels):
                x = start + i*(end-start)/2
                y = mid - amp*v.get()/limit
                graph.create_line(x, p(12), x, h-p(12), fill=EDGE)
                points.append((x, y))
            # Horizontal tangents through the three selected band levels.
            curve = [points[0]]
            for a, b in zip(points, points[1:]):
                dx = (b[0]-a[0])*.4
                curve.extend([(a[0]+dx, a[1]), (b[0]-dx, b[1]), b])
            graph.create_line(*curve, fill=GREEN, smooth="raw", splinesteps=36, width=p(3))
            for x, y in points:
                graph.create_oval(x-p(5), y-p(5), x+p(5), y+p(5), outline=GREEN, fill=SIDE, width=p(3))

        graph.bind("<Configure>", plot)
        def changed(*_):
            self.drafts["eq"] = [v.get() for v in levels]
            plot()
        locked = "eq" in self.locked
        for band, level in zip(bands, levels):
            self.level(eq, band["name"], level, band["minimum"], band["maximum"], not locked)
            level.trace_add("write", changed)
            self.divider(eq)
        if locked:
            self.text(eq, "The equalizer is read-only on this model until a write is "
                      "verified on the hardware.", 13, MUTED, wraplength=p(475)).pack(anchor="w")
            return
        self.button(eq, "Apply EQ", lambda: self.update("eq", [v.get() for v in levels]),
                    kind="primary").pack(side="right")
        self.button(eq, "Reset to flat", lambda: [v.set(0) for v in levels]).pack(side="left")

    def device(self, data):
        info = self.section("Headphones")
        for key, value in [("Bluetooth address", self.mac), ("Firmware", data.get("firmware"))]:
            if value:
                row = tk.Frame(info, bg=CARD)
                row.pack(fill="x", pady=(self.px(12), 0))
                self.text(row, key).pack(side="left")
                self.text(row, value, color=MUTED).pack(side="right")
        if data.get("sidetone"):
            self.options(self.section("Sidetone"), "sidetone", data["sidetone"],
                         [(v.title(), v) for v in ("off", "low", "medium", "high")])
        labels = [("multipoint", "Multipoint"), ("autoPause", "Auto-pause"),
                  ("autoAnswer", "Auto-answer calls"), ("prompts", "Voice prompts")]
        if any(data.get(k) is not None for k, _ in labels):
            prefs = self.section("Preferences")
            for key, label in labels:
                self.toggle(prefs, label, key, data.get(key))

    def display(self, reply):
        self.snapshot = reply["snapshot"]
        self.locked = set(self.snapshot.get("readOnly") or [])
        self.mac = reply["address"]
        self.connection.config(text="●   Bluetooth via Mac" if self.relay else "●   Bluetooth", fg=GREEN)
        self.disconnect.pack(side="bottom", anchor="w", padx=self.px(6))
        self.refresh.pack(side="right", before=self.status)
        self.warning = reply.get("warning")
        self.status.config(text="")
        self.show_page(self.tab, reset=False)

    def show_page(self, name, reset=True):
        if self.busy:
            return
        self.clear()
        data = self.snapshot
        pages = {"Listening": ("wave", self.listening)}
        if data.get("eq"):
            pages["Equalizer"] = ("eq", self.equalizer)
        pages["Device"] = ("device", self.device)
        self.tab = name if name in pages else "Listening"
        if reset:
            self.scroll.yview_moveto(0)
        self.heading.config(text=self.tab)
        for title, (glyph, _) in pages.items():
            self.button(self.nav, title, lambda t=title: self.show_page(t), glyph=glyph, kind="nav",
                        height=43, selected=title == self.tab).pack(fill="x", pady=self.px(3))
        active = next((v for v in data.get("profiles") or [] if v["id"] == data.get("mode")), {})
        self.hero(data.get("name") or data["model"], data["model"] if data.get("name") else "Bose headphones",
                  data.get("battery"), active.get("name") or (data.get("anr") or "").title())
        missing = data.get("unavailable")
        notice = self.warning or ("Unavailable: " + ", ".join(missing) if missing else "")
        if notice:
            self.text(self.body, notice, 13, "#ffc091", wraplength=self.px(475)).pack(
                anchor="w", pady=(0, self.px(12)))
        pages[self.tab][1](data)

    def close(self):
        if not self.busy:
            self.session.close()
        self.root.destroy()


if __name__ == "__main__":
    if sys.platform == "win32" and (ROOT / "runtime/tcl").is_dir():
        os.environ["TCL_LIBRARY"] = str(ROOT / "runtime/tcl/tcl8.6")
        os.environ["TK_LIBRARY"] = str(ROOT / "runtime/tcl/tk8.6")
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    window = tk.Tk()
    if sys.platform == "win32":
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(ctypes.c_int(1)), 4)
    if (ROOT / "bosecontrol.png").exists():
        window.iconphoto(True, tk.PhotoImage(file=ROOT / "bosecontrol.png"))
    relay = None
    if sys.argv[1:2] == ["--parallels"]:
        from relay import MacSession
        relay = MacSession(Path(sys.executable).parent if getattr(sys, "frozen", False) else sys.argv[2])
    app = App(window, relay)
    if relay:
        app.run({})
    window.protocol("WM_DELETE_WINDOW", app.close)
    if sys.argv[1:] == ["--smoke-test"]:
        if sys.platform == "win32":
            import socket
            assert socket.AF_BLUETOOTH and socket.BTPROTO_RFCOMM
        window.update()
        app.close()
    else:
        window.mainloop()
