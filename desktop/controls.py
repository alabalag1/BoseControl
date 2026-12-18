"""Dark desktop controls in logical pixels, scaled for the current display."""

import tkinter as tk
from tkinter import font
import sys

BG = "#101411"
SIDE = "#171c19"
CARD = "#1d2320"
EDGE = "#303832"
TILE = "#272e29"
ACTIVE = "#30412e"
GREEN = "#bdef99"
TEXT = "#f1f5ef"
MUTED = "#abb7ac"
DIM = "#788379"


def rounded(canvas, x, y, w, h, radius, fill, border=None):
    r = min(radius, w / 2, h / 2)
    return canvas.create_polygon(
        x+r, y, x+w-r, y, x+w, y, x+w, y+r, x+w, y+h-r, x+w, y+h,
        x+w-r, y+h, x+r, y+h, x, y+h, x, y+h-r, x, y+r, x, y,
        smooth=True, splinesteps=18, fill=fill, outline=border or fill)


def icon(c, name, x, y, size, color):
    """Draw a small line icon in a 24-unit square."""
    u = size / 24
    def line(*points):
        coords = [(x if i % 2 == 0 else y) + p*u for i, p in enumerate(points)]
        c.create_line(*coords, fill=color, width=max(1, u*2), capstyle="round", joinstyle="round")

    def ring(cx, cy, r):
        c.create_oval(x+(cx-r)*u, y+(cy-r)*u, x+(cx+r)*u, y+(cy+r)*u,
                      outline=color, width=max(1, u*1.7))

    if name == "headphones":
        c.create_arc(x+2*u, y+2*u, x+22*u, y+22*u, start=0, extent=180,
                     style="arc", outline=color, width=2*u)
        for a in (2, 22):
            line(a, 12, a, 17)
            rounded(c, x+(a if a == 2 else a-5)*u, y+12*u, 5*u, 9*u, 2*u, color)
    elif name == "eq":
        for a, b in ((5, 15), (12, 8), (19, 13)):
            line(a, 3, a, b-2)
            line(a, b+2, a, 21)
            ring(a, b, 2)
    elif name == "device":
        ring(12, 12, 8)
        ring(12, 12, 3)
        for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7)):
            line(12+a*8, 12+b*8, 12+a*10.5, 12+b*10.5)
    elif name == "refresh":
        c.create_arc(x+3*u, y+4*u, x+21*u, y+22*u, start=90, extent=314,
                     style="arc", outline=color, width=2*u)
        line(8, 1, 12, 4, 8, 8)
    elif name == "cinema":
        line(2, 4, 22, 4, 22, 20, 2, 20, 2, 4)
        for a in (6, 18):
            line(a, 4, a, 20)
            for b in (9, 15):
                line(a, b, 2 if a == 6 else 22, b)
    elif name == "aware":
        c.create_arc(x+5*u, y+2*u, x+20*u, y+17*u, start=-25, extent=215,
                     style="arc", outline=color, width=2*u)
        line(19, 13, 14, 18, 12, 21, 9, 22, 7, 20)
        line(9, 13, 9, 9, 11, 7, 14, 7, 16, 10)
    elif name == "bluetooth":
        line(5, 6, 17, 17, 11, 22, 11, 2, 17, 7, 5, 18)
    elif name == "check":
        line(4, 12, 10, 18, 21, 6)
    else:
        for i, length in enumerate((3, 6, 10, 7, 3)):
            line(2+5*i, 12-length, 2+5*i, 12+length)
        if name == "quiet":
            c.create_line(x+2*u, y+u, x+22*u, y+21*u, width=4*u, fill=c["bg"])
            line(2, 2, 22, 22)


class Theme:
    def __init__(self, root):
        scale = root.winfo_fpixels("1i") / 96 if sys.platform == "win32" else 1
        self.scale = max(1, min(scale, root.winfo_screenwidth()/810, root.winfo_screenheight()/580))
        self.family = "Segoe UI" if sys.platform == "win32" else font.nametofont("TkDefaultFont").actual("family")

    def px(self, n):
        return round(n * self.scale)

    def face(self, size=14, bold=False):
        return (self.family, -self.px(size), "bold" if bold else "normal")

    def text(self, parent, text, size=14, color=TEXT, bold=False, **kw):
        return tk.Label(parent, text=text, font=self.face(size, bold), fg=color, bg=parent["bg"],
                        anchor="w", justify="left", bd=0, padx=0, pady=0, **kw)

    def panel(self, parent, fill=CARD, border=EDGE, pad=20, gap=16):
        p = self.px
        c = tk.Canvas(parent, bg=parent["bg"], bd=0, highlightthickness=0, width=1, height=1)
        c.pack(fill="x", pady=(0, p(gap)))
        inner = tk.Frame(c, bg=fill)
        inner.pack(fill="both", expand=True, padx=p(pad), pady=p(pad-2))

        def resize(event):
            c.delete("all")
            rounded(c, 1, 1, event.width-2, event.height-2, p(17), fill, border)
        c.bind("<Configure>", resize)
        return inner

    def button(self, parent, text, command, *, glyph="", selected=False, kind="button",
               width=112, height=36, disabled=False):
        p = self.px
        bg = parent["bg"]
        fill, fg, edge = TILE, TEXT, EDGE
        if kind in ("nav", "plain"):
            fill, fg, edge = bg, MUTED, bg
        if selected:
            fill, fg, edge = ACTIVE, GREEN, "#59714c" if kind == "mode" else ACTIVE
        if kind == "primary":
            fill, fg, edge = GREEN, "#172311", GREEN
        if disabled:
            fill, fg, edge = TILE, DIM, TILE
        c = tk.Canvas(parent, bg=bg, bd=0, highlightthickness=0, width=p(width),
                      height=p(height), cursor="" if disabled else "hand2", takefocus=not disabled)
        face = self.face(14 if kind == "nav" else 13, kind != "plain")
        def draw(event=None):
            c.delete("all")
            w, h = c.winfo_width(), c.winfo_height()
            hover = getattr(c, "hover", False) and not disabled
            surface = ("#d5ffb9" if kind == "primary" else "#39483a") if hover else fill
            rounded(c, 1, 1, w-2, h-2, p(10), surface, GREEN if c.focus_get() == c else edge)
            if kind == "mode":
                icon(c, glyph, p(14), p(12), p(21), fg)
                label = text
                f = font.Font(font=face)
                while len(label) > 1 and f.measure(label) > w-p(28):
                    label = label[:-2] + "…"
                c.create_text(p(14), h-p(19), text=label, font=face, anchor="w", fill=fg)
            elif kind == "nav":
                icon(c, glyph, p(14), (h-p(18))/2, p(18), fg)
                c.create_text(p(44), h/2, text=text, font=face, anchor="w", fill=fg)
            else:
                if glyph:
                    icon(c, glyph, p(14), (h-p(16))/2, p(16), fg)
                label = text
                f = font.Font(font=face)
                room = w - p(20) - (p(28) if glyph else 0)
                while len(label) > 1 and f.measure(label) > room:
                    label = label[:-2] + "…"
                c.create_text(w/2+(p(10) if glyph else 0), h/2, text=label, font=face, fill=fg)

        def hover(state):
            c.hover = state
            draw()
        def click(event):
            if not disabled:
                command()
        for event in ("<Configure>", "<FocusIn>", "<FocusOut>"):
            c.bind(event, draw)
        c.bind("<Enter>", lambda _: hover(True))
        c.bind("<Leave>", lambda _: hover(False))
        for event in ("<Button-1>", "<Return>", "<space>"):
            c.bind(event, click)
        return c

    def switch(self, parent, value, command):
        p = self.px
        c = tk.Canvas(parent, width=p(46), height=p(28), highlightthickness=0, bd=0,
                      bg=parent["bg"], takefocus=True, cursor="hand2")
        def paint(event=None):
            c.delete("all")
            rounded(c, p(2), p(3), p(42), p(22), p(11), GREEN if value else "#505952",
                    TEXT if c.focus_get() == c else None)
            x = p(33 if value else 13)
            c.create_oval(x-p(8), p(6), x+p(8), p(22), fill="#1c2a17" if value else TEXT, outline="")
        for event in ("<Configure>", "<FocusIn>", "<FocusOut>"):
            c.bind(event, paint)
        for event in ("<Button-1>", "<space>", "<Return>"):
            c.bind(event, lambda _: command(not value))
        return c

    def slider(self, parent, variable, low, high, enabled=True):
        p = self.px
        c = tk.Canvas(parent, bg=parent["bg"], height=p(28), width=p(120), highlightthickness=0,
                      bd=0, takefocus=enabled, cursor="hand2" if enabled else "")
        def paint(event=None):
            c.delete("all")
            w, mid, r = c.winfo_width(), p(14), p(10)
            stop = r + (w-2*r)*(variable.get()-low)/max(1, high-low)
            c.create_line(r, mid, w-r, mid, width=p(5), capstyle="round", fill="#404942")
            c.create_line(r, mid, stop, mid, width=p(5), capstyle="round", fill=GREEN if enabled else DIM)
            c.create_oval(stop-p(8), mid-p(8), stop+p(8), mid+p(8), fill=TEXT if enabled else DIM,
                          width=p(2), outline=GREEN if c.focus_get() == c else parent["bg"])
        def adjust(event):
            if event.keysym in ("Left", "Right"):
                value = variable.get() + (1 if event.keysym == "Right" else -1)
            else:
                value = low + round((event.x-p(10))*(high-low)/max(1, c.winfo_width()-2*p(10)))
            variable.set(min(high, max(low, value)))
            paint()
        for event in ("<Configure>", "<FocusIn>", "<FocusOut>"):
            c.bind(event, paint)
        if enabled:
            for event in ("<Button-1>", "<B1-Motion>", "<Left>", "<Right>"):
                c.bind(event, adjust)
        return c
