"""
widgets.py — small, dependency-free building blocks the app is assembled from.

Plain tkinter has no rounded corners, no opacity, and no easing — so all of
that is hand-rolled here with Canvas drawing + `after()`-driven animation
loops. Every visual effect in the app (hover glow, sliding selection pill,
the strength bar filling, the match indicator "popping" in, the cascading
reveal in the working panel) goes through the same small `animate()` driver
at the top of this file.
"""

import tkinter as tk
import time
import math

import theme
from theme import (
    BG, PANEL, PANEL_ALT, BORDER, BORDER_SOFT, TEXT, TEXT_DIM, TEXT_FAINT,
    ACCENT, ACCENT_HOVER, ACCENT_SOFT, TEAL, TEAL_SOFT, DANGER, DANGER_SOFT,
    WARNING, RADIUS_LG, RADIUS_MD, RADIUS_SM,
)


# ---------------------------------------------------------------------------
# Animation primitives
# ---------------------------------------------------------------------------

def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_out_back(t, overshoot=1.6):
    c1 = overshoot
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lerp_color(c1, c2, t):
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    r = round(lerp(r1, r2, t))
    g = round(lerp(g1, g2, t))
    b = round(lerp(b1, b2, t))
    return f"#{r:02x}{g:02x}{b:02x}"


def animate(widget, duration_ms, on_update, on_done=None, easing=None):
    """Drive a 0..1 animation by wall-clock time, calling on_update(eased_t)
    every ~16ms. `widget` only needs a working `.after()` (any tk widget)."""
    easing = easing or ease_out_cubic
    start = time.perf_counter()
    duration_s = max(0.001, duration_ms / 1000)

    def step():
        if not widget.winfo_exists():
            return
        elapsed = time.perf_counter() - start
        t = min(1.0, elapsed / duration_s)
        on_update(easing(t))
        if t < 1.0:
            widget.after(15, step)
        elif on_done:
            on_done()

    step()


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

def round_rect(canvas, x1, y1, x2, y2, r, **kwargs):
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    points = [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


# ---------------------------------------------------------------------------
# Card — a rounded panel that hosts ordinary widgets inside it
# ---------------------------------------------------------------------------

class Card(tk.Frame):
    def __init__(self, parent, parent_bg, fill=PANEL, outline=BORDER, radius=RADIUS_LG, pad=18, **kw):
        super().__init__(parent, bg=parent_bg, **kw)
        self._fill, self._outline, self._radius = fill, outline, radius
        self.canvas = tk.Canvas(self, bg=parent_bg, highlightthickness=0, bd=0)
        self.canvas.place(relx=0, rely=0, relwidth=1, relheight=1)
        # `body` is packed (not placed) so the card auto-sizes to whatever
        # gets packed inside it — the canvas just tracks that size and
        # redraws the rounded background to match.
        self.body = tk.Frame(self, bg=fill)
        self.body.pack(fill="both", expand=True, padx=pad, pady=pad)
        self.canvas.bind("<Configure>", self._redraw)

    def _redraw(self, event):
        self.canvas.delete("bg")
        w, h = event.width, event.height
        if w > 2 and h > 2:
            round_rect(self.canvas, 1, 1, w - 1, h - 1, self._radius,
                       fill=self._fill, outline=self._outline, width=1, tags="bg")
        self.canvas.tag_lower("bg")


# ---------------------------------------------------------------------------
# IconButton — rounded, hoverable, clickable canvas button
# ---------------------------------------------------------------------------

class IconButton(tk.Canvas):
    def __init__(self, parent, parent_bg, text, command=None, width=150, height=42,
                 base=PANEL_ALT, hover=BORDER, fg=TEXT, font=None, pill=True,
                 outline=""):
        super().__init__(parent, width=width, height=height, bg=parent_bg,
                          highlightthickness=0, bd=0, cursor="hand2")
        self._bw, self._bh = width, height
        self._base, self._hover, self._fg = base, hover, fg
        self._font = font or theme.font("button")
        self._text = text
        self._pill = pill
        self._outline = outline
        self._command = command
        self._cur = base
        self._gen = 0
        self._render(base)
        self.bind("<Enter>", lambda e: self._to(hover))
        self.bind("<Leave>", lambda e: self._to(base))
        self.bind("<ButtonRelease-1>", self._on_release)

    def set_text(self, text):
        self._text = text
        self._render(self._cur)

    def _render(self, color, outline=None):
        self.delete("all")
        r = self._bh / 2 if self._pill else RADIUS_SM
        round_rect(self, 1, 1, self._bw - 1, self._bh - 1, r,
                   fill=color, outline=outline if outline is not None else self._outline, width=1.4)
        self.create_text(self._bw / 2, self._bh / 2, text=self._text, fill=self._fg, font=self._font)

    def _to(self, color):
        self._gen += 1
        token = self._gen
        start = self._cur

        def on_update(t):
            if token != self._gen:
                return
            c = lerp_color(start, color, t)
            self._cur = c
            self._render(c)

        animate(self, 140, on_update)

    def _on_release(self, event):
        if 0 <= event.x <= self._bw and 0 <= event.y <= self._bh and self._command:
            self._command()


# ---------------------------------------------------------------------------
# PillInput — a rounded text entry with optional show/hide toggle
# ---------------------------------------------------------------------------

class PillInput(tk.Frame):
    def __init__(self, parent, parent_bg, secret=True, width=380, height=48, font=None):
        super().__init__(parent, bg=parent_bg, width=width, height=height)
        self._bw, self._bh = width, height
        self._secret = secret
        self._visible = False
        self._gen = 0
        self._border_color = BORDER

        self.canvas = tk.Canvas(self, width=width, height=height, bg=parent_bg,
                                 highlightthickness=0, bd=0)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self._draw(BORDER)

        self.var = tk.StringVar()
        right_pad = 46 if secret else 18
        self.entry = tk.Entry(self, textvariable=self.var, bd=0, highlightthickness=0,
                               bg=PANEL_ALT, fg=TEXT, insertbackground=ACCENT,
                               font=font or theme.font("input"), relief="flat",
                               show=("•" if secret else ""))
        self.entry.place(x=18, y=2, width=-(18 + right_pad), relwidth=1, relheight=1, height=-4)
        self.entry.bind("<FocusIn>", lambda e: self._set_focus(True))
        self.entry.bind("<FocusOut>", lambda e: self._set_focus(False))

        self.toggle_btn = None
        if secret:
            self.toggle_btn = tk.Canvas(self, width=28, height=28, bg=PANEL_ALT,
                                         highlightthickness=0, bd=0, cursor="hand2")
            self.toggle_btn.place(relx=1.0, x=-38, rely=0.5, anchor="w")
            self._draw_eye()
            self.toggle_btn.bind("<Button-1>", lambda e: self._toggle_visibility())

    def _draw(self, border_color):
        self.canvas.delete("bg")
        round_rect(self.canvas, 1, 1, self._bw - 1, self._bh - 1, self._bh / 2,
                   fill=PANEL_ALT, outline=border_color, width=1.4, tags="bg")
        self.canvas.tag_lower("bg")

    def _set_focus(self, focused):
        self._gen += 1
        token = self._gen
        start = self._border_color
        target = ACCENT if focused else BORDER

        def on_update(t):
            if token != self._gen:
                return
            c = lerp_color(start, target, t)
            self._border_color = c
            self._draw(c)

        animate(self, 160, on_update)

    def _draw_eye(self):
        c = self.toggle_btn
        c.delete("all")
        cx, cy = 14, 14
        color = TEXT_DIM
        c.create_oval(cx - 9, cy - 5, cx + 9, cy + 5, outline=color, width=1.6)
        c.create_oval(cx - 2.5, cy - 2.5, cx + 2.5, cy + 2.5, fill=color, outline="")
        if not self._visible:
            c.create_line(cx - 10, cy + 7, cx + 10, cy - 7, fill=color, width=1.6)

    def _toggle_visibility(self):
        self._visible = not self._visible
        self.entry.configure(show=("" if self._visible else "•"))
        self._draw_eye()
        self.toggle_btn.configure(bg=ACCENT_SOFT)
        self.after(140, lambda: self.toggle_btn.configure(bg=PANEL_ALT))

    def get(self):
        return self.var.get()

    def on_change(self, callback):
        self.var.trace_add("write", lambda *_: callback(self.var.get()))

    def focus(self):
        self.entry.focus_set()


# ---------------------------------------------------------------------------
# StrengthMeter — animated rounded progress bar
# ---------------------------------------------------------------------------

class StrengthMeter(tk.Canvas):
    def __init__(self, parent, parent_bg, width=420, height=10):
        super().__init__(parent, width=width, height=height, bg=parent_bg,
                          highlightthickness=0, bd=0)
        self._bw, self._bh = width, height
        self._cur_percent = 0.0
        self._cur_color = theme.LEVEL_COLORS[0]
        self._gen = 0
        self._draw_track()
        self._render(0.0, self._cur_color)

    def _draw_track(self):
        round_rect(self, 0, 0, self._bw, self._bh, self._bh / 2,
                   fill=PANEL_ALT, outline="", tags="track")

    def set_value(self, percent, color, duration_ms=320):
        self._gen += 1
        token = self._gen
        start_p, start_c = self._cur_percent, self._cur_color

        def on_update(t):
            if token != self._gen:
                return
            p = lerp(start_p, percent, t)
            c = lerp_color(start_c, color, t)
            self._render(p, c)

        def on_done():
            if token != self._gen:
                return
            self._cur_percent, self._cur_color = percent, color

        animate(self, duration_ms, on_update, on_done)

    def _render(self, percent, color):
        self.delete("fill")
        fw = max(0.0, min(self._bw, self._bw * percent / 100.0))
        if fw > 1.5:
            r = min(self._bh / 2, fw / 2)
            round_rect(self, 0, 0, fw, self._bh, r, fill=color, outline="", tags="fill")


# ---------------------------------------------------------------------------
# EnergyOrbit — a glowing core with particles orbiting it; particle count,
# orbit speed, and color all scale with the password strength level (0..5).
# Runs a perpetual rotation loop independent of the value-change animation.
# ---------------------------------------------------------------------------

class EnergyOrbit(tk.Canvas):
    SIZE = 112
    TRACK_R = 48
    ORBIT_R = 38

    def __init__(self, parent, parent_bg):
        super().__init__(parent, width=self.SIZE, height=self.SIZE, bg=parent_bg,
                          highlightthickness=0, bd=0)
        self._bg = parent_bg
        self._level = 0
        self._cur_color = theme.LEVEL_COLORS[0]
        self._core_r = 6.0
        self._flash = 0.0
        self._angle = 0.0
        self._gen = 0
        self._alive = True
        self.bind("<Destroy>", lambda e: setattr(self, "_alive", False))
        self._render()
        self._tick()

    def set_value(self, level, color, duration_ms=320):
        self._gen += 1
        token = self._gen
        start_color = self._cur_color
        start_r = self._core_r
        target_r = 6.0 + level * 2.4
        self._level = level

        def on_update(t):
            if token != self._gen:
                return
            self._cur_color = lerp_color(start_color, color, t)
            self._core_r = lerp(start_r, target_r, t)

        def on_done():
            if token != self._gen:
                return
            self._cur_color, self._core_r = color, target_r

        animate(self, duration_ms, on_update, on_done)

        # a quick "pop" flash on the core whenever the level changes
        self._flash = 1.0

        def flash_update(t):
            if token != self._gen:
                return
            self._flash = 1.0 - t

        animate(self, 240, flash_update, easing=ease_out_cubic)

    def _tick(self):
        if not self._alive or not self.winfo_exists():
            return
        self._angle += 0.018 + self._level * 0.022
        self._render()
        self.after(30, self._tick)

    def _render(self):
        self.delete("all")
        cx = cy = self.SIZE / 2
        round_rect(self, cx - self.TRACK_R, cy - self.TRACK_R, cx + self.TRACK_R,
                   cy + self.TRACK_R, self.TRACK_R, fill="", outline=BORDER_SOFT, width=1)

        # soft glow halo behind the core, simulated by blending toward bg color
        for fade, extra in ((0.16, 16), (0.28, 9)):
            rr = self._core_r + extra
            glow_color = lerp_color(self._bg, self._cur_color, fade)
            self.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, fill=glow_color, outline="")

        r = self._core_r + self._flash * 4
        self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=self._cur_color, outline="")

        n = max(0, min(5, self._level))
        for i in range(n):
            ang = self._angle + i * (2 * math.pi / n)
            px = cx + self.ORBIT_R * math.cos(ang)
            py = cy + self.ORBIT_R * math.sin(ang)
            self.create_oval(px - 3.4, py - 3.4, px + 3.4, py + 3.4,
                             fill=self._cur_color, outline="")


# ---------------------------------------------------------------------------
# MatchIndicator — small pop-in check / cross / neutral dot
# ---------------------------------------------------------------------------

class MatchIndicator(tk.Canvas):
    SIZE = 30

    def __init__(self, parent, parent_bg):
        super().__init__(parent, width=self.SIZE, height=self.SIZE, bg=parent_bg,
                          highlightthickness=0, bd=0)
        self._state = "neutral"
        self._gen = 0
        self._render(1.0)

    def set_state(self, state):
        if state == self._state:
            return
        self._state = state
        self._gen += 1
        token = self._gen

        def on_update(t):
            if token != self._gen:
                return
            self._render(max(0.0, ease_out_back(t)))

        animate(self, 280, on_update)

    def _render(self, t):
        self.delete("all")
        cx = cy = self.SIZE / 2
        state = self._state
        if state == "neutral":
            self.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill=TEXT_FAINT, outline="")
            return
        if state == "typing":
            r = (self.SIZE / 2 - 3) * min(1.0, t)
            self.create_oval(cx - r, cy - r, cx + r, cy + r, outline=TEXT_DIM, width=2)
            return
        r = (self.SIZE / 2 - 2) * t
        if r <= 0:
            return
        fill = TEAL if state == "match" else DANGER
        self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=fill, outline="")
        mark = BG
        s = min(1.0, t)
        if state == "match":
            self.create_line(cx - 5 * s, cy + 0.5 * s, cx - 1.5 * s, cy + 4 * s,
                              fill=mark, width=2.4, capstyle="round")
            self.create_line(cx - 1.5 * s, cy + 4 * s, cx + 5 * s, cy - 4 * s,
                              fill=mark, width=2.4, capstyle="round")
        else:
            self.create_line(cx - 4 * s, cy - 4 * s, cx + 4 * s, cy + 4 * s,
                              fill=mark, width=2.4, capstyle="round")
            self.create_line(cx - 4 * s, cy + 4 * s, cx + 4 * s, cy - 4 * s,
                              fill=mark, width=2.4, capstyle="round")


# ---------------------------------------------------------------------------
# LiveDot — a continuously breathing dot, signalling "this updates live"
# ---------------------------------------------------------------------------

class LiveDot(tk.Canvas):
    def __init__(self, parent, parent_bg, color=TEAL, size=8):
        super().__init__(parent, width=size, height=size, bg=parent_bg,
                          highlightthickness=0, bd=0)
        self._bg, self._color, self._size = parent_bg, color, size
        self._oval = self.create_oval(1, 1, size - 1, size - 1, fill=color, outline="")
        self._breathe(1.0, 0.25)

    def _breathe(self, start_a, end_a):
        if not self.winfo_exists():
            return

        def on_update(t):
            if not self.winfo_exists():
                return
            a = lerp(start_a, end_a, t)
            self.itemconfig(self._oval, fill=lerp_color(self._bg, self._color, a))

        def on_done():
            self._breathe(end_a, start_a)

        animate(self, 1000, on_update, on_done, easing=ease_out_cubic)


# ---------------------------------------------------------------------------
# AlgoSidebar — selectable algorithm list with a sliding selection pill
# ---------------------------------------------------------------------------

class AlgoSidebar(tk.Canvas):
    ITEM_H = 60

    def __init__(self, parent, parent_bg, algorithms, on_select, width=232,
                 default_index=2, height=None):
        content_height = 16 + AlgoSidebar.ITEM_H * len(algorithms)
        visible_height = min(height or content_height, content_height)
        super().__init__(parent, width=width, height=visible_height, bg=parent_bg,
                          highlightthickness=0, bd=0, cursor="hand2")
        self._bw, self._bh = width, visible_height
        self._content_h = content_height
        self.scrollable = content_height > visible_height
        self.algorithms = algorithms
        self.on_select = on_select
        self.selected_index = default_index
        self.hover_index = None
        self._gen = 0
        self._pill_y = None
        self._items = []
        self._build()
        self.configure(scrollregion=(0, 0, width, content_height))
        self.bind("<Button-1>", self._on_click)
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<MouseWheel>", self._on_wheel)
        self.bind("<Button-4>", lambda e: self.yview_scroll(-3, "units"))
        self.bind("<Button-5>", lambda e: self.yview_scroll(3, "units"))

    def _bounds(self, i):
        y1 = 8 + i * self.ITEM_H
        y2 = y1 + self.ITEM_H - 6
        return 6, y1, self._bw - 6, y2

    def _build(self):
        self.delete("all")
        x1, y1, x2, y2 = self._bounds(self.selected_index)
        self._pill_y = y1
        round_rect(self, x1, y1, x2, y2, RADIUS_MD, fill=ACCENT_SOFT, outline=ACCENT, width=1.2, tags="pill")
        self._items = []
        for i, algo in enumerate(self.algorithms):
            bx1, by1, bx2, by2 = self._bounds(i)
            selected = (i == self.selected_index)
            hover_rect = round_rect(self, bx1, by1, bx2, by2, RADIUS_MD, fill="", outline="")
            secure = (algo.status == "secure")
            badge_fill = TEAL_SOFT if secure else DANGER_SOFT
            badge_fg = TEAL if secure else DANGER
            bw, bh = 58, 17
            bbx, bby = bx2 - bw - 8, by1 + 7
            round_rect(self, bbx, bby, bbx + bw, bby + bh, bh / 2, fill=badge_fill, outline="")
            self.create_text(bbx + bw / 2, bby + bh / 2, text=algo.status_label,
                              fill=badge_fg, font=theme.font("small"))
            name_id = self.create_text(bx1 + 14, by1 + 19, text=algo.display_name, anchor="w",
                                        fill=(TEXT if selected else TEXT_DIM), font=theme.font("body_bold"))
            self.create_text(bx1 + 14, by1 + 39, text=algo.hashlib_name, anchor="w",
                              fill=TEXT_FAINT, font=theme.font("small"))
            self._items.append({"hover_rect": hover_rect, "name_id": name_id,
                                 "bounds": (bx1, by1, bx2, by2)})

    def _index_at(self, y):
        y = self.canvasy(y)
        idx = int((y - 8) // self.ITEM_H)
        return idx if 0 <= idx < len(self.algorithms) else None

    def _on_motion(self, event):
        idx = self._index_at(event.y)
        if idx != self.hover_index:
            self._set_hover(self.hover_index, False)
            self.hover_index = idx
            self._set_hover(idx, True)

    def _on_leave(self, event):
        self._set_hover(self.hover_index, False)
        self.hover_index = None

    def _set_hover(self, idx, on):
        if idx is None or idx == self.selected_index or idx >= len(self._items):
            return
        self.itemconfig(self._items[idx]["hover_rect"], fill=(PANEL_ALT if on else ""))

    def _on_click(self, event):
        idx = self._index_at(event.y)
        if idx is None or idx == self.selected_index:
            return
        self._select(idx)
        self.on_select(self.algorithms[idx])

    def _on_wheel(self, event):
        direction = -1 if event.delta > 0 else 1
        self.yview_scroll(direction * 3, "units")

    def select_by_name(self, display_name):
        for i, a in enumerate(self.algorithms):
            if a.display_name == display_name and i != self.selected_index:
                self._select(i)
                return

    def _select(self, idx):
        old = self.selected_index
        self.selected_index = idx
        self.itemconfig(self._items[old]["name_id"], fill=TEXT_DIM)
        self.itemconfig(self._items[idx]["name_id"], fill=TEXT)
        self.itemconfig(self._items[idx]["hover_rect"], fill="")
        x1, y1, x2, y2 = self._items[idx]["bounds"]
        self._gen += 1
        token = self._gen
        start_y = self._pill_y
        x1_s, w_s, h_s = x1, x2 - x1, y2 - y1

        def on_update(t):
            if token != self._gen:
                return
            y = lerp(start_y, y1, t)
            self.delete("pill")
            round_rect(self, x1_s, y, x1_s + w_s, y + h_s, RADIUS_MD,
                       fill=ACCENT_SOFT, outline=ACCENT, width=1.2, tags="pill")
            self.tag_lower("pill")

        def on_done():
            if token != self._gen:
                return
            self._pill_y = y1

        animate(self, 240, on_update, on_done)
        self._ensure_visible(idx)

    def _ensure_visible(self, idx):
        if not self.scrollable:
            return
        _x1, y1, _x2, y2 = self._items[idx]["bounds"]
        top = self.canvasy(0)
        bottom = top + self._bh
        if y1 < top:
            self.yview_moveto(max(0, (y1 - 8) / self._content_h))
        elif y2 > bottom:
            self.yview_moveto(min(1, (y2 - self._bh + 8) / self._content_h))


# ---------------------------------------------------------------------------
# CopyButton — tiny "copy to clipboard" affordance
# ---------------------------------------------------------------------------

class CopyButton(tk.Canvas):
    def __init__(self, parent, parent_bg, get_text):
        super().__init__(parent, width=56, height=24, bg=parent_bg,
                          highlightthickness=0, bd=0, cursor="hand2")
        self._get_text = get_text
        self._label = "Copy"
        self._render(PANEL_ALT)
        self.bind("<Enter>", lambda e: self._render(BORDER))
        self.bind("<Leave>", lambda e: self._render(PANEL_ALT))
        self.bind("<Button-1>", self._copy)

    def _render(self, bg):
        self.delete("all")
        round_rect(self, 1, 1, 55, 23, 11, fill=bg, outline=BORDER, width=1)
        self.create_text(28, 12, text=self._label, fill=TEXT_DIM, font=theme.font("small"))

    def _copy(self, event):
        try:
            text = self._get_text()
            self.clipboard_clear()
            self.clipboard_append(text)
        except Exception:
            pass
        self._label = "Copied!"
        self._render(TEAL_SOFT)
        self.after(900, self._reset)

    def _reset(self):
        self._label = "Copy"
        self._render(PANEL_ALT)


# ---------------------------------------------------------------------------
# ScrollableFrame — vertical-scroll container for the working panel
# ---------------------------------------------------------------------------

class ScrollableFrame(tk.Frame):
    def __init__(self, parent, bg):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.vbar = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._sync_scrollregion)
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self._win, width=e.width))
        self.canvas.configure(yscrollcommand=self.vbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.vbar.pack(side="right", fill="y")
        self._bind_wheel(self)
        self._bind_wheel(self.canvas)
        self._bind_wheel(self.inner)

    def _sync_scrollregion(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self._bind_tree(self.inner)

    def _bind_tree(self, widget):
        self._bind_wheel(widget)
        for child in widget.winfo_children():
            self._bind_tree(child)

    def _bind_wheel(self, widget):
        if getattr(widget, "_hashlab_wheel_bound", False):
            return
        widget._hashlab_wheel_bound = True
        widget.bind("<MouseWheel>", self._on_wheel, add="+")
        widget.bind("<Button-4>", lambda e: self.canvas.yview_scroll(-3, "units"), add="+")
        widget.bind("<Button-5>", lambda e: self.canvas.yview_scroll(3, "units"), add="+")

    def _on_wheel(self, event):
        direction = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(direction * 2, "units")
