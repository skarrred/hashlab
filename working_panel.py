"""
working_panel.py — the "See how this works" window.

A borderless Toplevel that slides + fades in over the main window, then
reveals the hashing pipeline one step at a time (computed fresh from
core.build_working_report so it always reflects exactly what's in the
fields right now).
"""

import tkinter as tk

import core
import theme
import widgets


class WorkingPanel(tk.Toplevel):
    WIDTH, HEIGHT = 660, 600

    def __init__(self, master, algorithm, password, confirm, salt=""):
        super().__init__(master, bg=theme.BORDER)
        self._master = master
        self.overrideredirect(True)
        try:
            self.attributes("-topmost", True)
        except tk.TclError:
            pass

        report = core.build_working_report(algorithm, password, confirm, salt)

        outer = tk.Frame(self, bg=theme.PANEL)
        outer.pack(fill="both", expand=True, padx=1, pady=1)

        self._build_topbar(outer, algorithm, salt)
        tk.Frame(outer, bg=theme.BORDER, height=1).pack(fill="x")

        scroller = widgets.ScrollableFrame(outer, theme.PANEL)
        scroller.pack(fill="both", expand=True)
        tk.Frame(scroller.inner, bg=theme.PANEL, height=18).pack(fill="x")  # top breathing room
        self._build_steps(scroller.inner, report)
        tk.Frame(scroller.inner, bg=theme.PANEL, height=18).pack(fill="x")  # bottom breathing room

        self.bind("<Escape>", lambda e: self._close())
        self._slide_in()

    # -- chrome -------------------------------------------------------------

    def _build_topbar(self, outer, algorithm, salt):
        topbar = tk.Frame(outer, bg=theme.PANEL, height=58)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        title_box = tk.Frame(topbar, bg=theme.PANEL)
        title_box.pack(side="left", padx=20)
        tk.Label(title_box, text="How this works", bg=theme.PANEL, fg=theme.TEXT,
                 font=theme.font("heading")).pack(anchor="w", pady=(11, 0))
        salt_note = " · salted" if salt else ""
        tk.Label(title_box, text=f"{algorithm.display_name} · step by step{salt_note}", bg=theme.PANEL,
                 fg=theme.TEXT_DIM, font=theme.font("small")).pack(anchor="w")

        close_btn = widgets.IconButton(topbar, theme.PANEL, "×", command=self._close,
                                        width=38, height=38, base=theme.PANEL,
                                        hover=theme.DANGER_SOFT, fg=theme.TEXT_DIM,
                                        font=theme.font("heading"), pill=True)
        close_btn.pack(side="right", padx=12, pady=10)

        for w in (topbar, title_box):
            w.bind("<Button-1>", self._start_drag)
            w.bind("<B1-Motion>", self._do_drag)

    def _start_drag(self, event):
        self._drag_dx = event.x_root - self.winfo_x()
        self._drag_dy = event.y_root - self.winfo_y()

    def _do_drag(self, event):
        x = event.x_root - self._drag_dx
        y = event.y_root - self._drag_dy
        self.geometry(f"+{x}+{y}")

    # -- step cards -----------------------------------------------------------

    def _build_steps(self, parent, report):
        self._step_widgets = []
        for step in report.steps:
            card = tk.Frame(parent, bg=theme.PANEL)
            card.pack(fill="x", padx=26, pady=(0, 18))

            title_lbl = tk.Label(card, text=step.title, bg=theme.PANEL, fg=theme.PANEL,
                                  font=theme.font("heading"), anchor="w")
            title_lbl.pack(fill="x")

            body_labels = []
            for line in step.lines:
                lbl = tk.Label(card, text=line, bg=theme.PANEL, fg=theme.PANEL,
                               font=theme.font("body"), anchor="w", justify="left", wraplength=560)
                lbl.pack(fill="x", pady=(6, 0))
                body_labels.append(lbl)

            mono_items = []
            for line in step.mono_lines:
                row = tk.Frame(card, bg=theme.PANEL_ALT)
                row.pack(fill="x", pady=(8, 0))
                mlbl = tk.Label(row, text=line, bg=theme.PANEL_ALT, fg=theme.PANEL_ALT,
                                font=theme.font("mono_sm"), anchor="w", justify="left",
                                wraplength=440, padx=12, pady=9)
                mlbl.pack(side="left", fill="x", expand=True)
                copy_btn = widgets.CopyButton(row, theme.PANEL_ALT, (lambda l=line: l))
                copy_btn.pack(side="right", padx=8)
                mono_items.append((row, mlbl))

            self._step_widgets.append((title_lbl, body_labels, mono_items))

    def _reveal_steps(self):
        for i, sw in enumerate(self._step_widgets):
            self.after(i * 100, lambda sw=sw: self._reveal_step(sw))

    def _reveal_step(self, sw):
        if not self.winfo_exists():
            return
        title_lbl, body_labels, mono_items = sw

        def fade(lbl, bg, fg, dur=260):
            def on_update(t):
                if lbl.winfo_exists():
                    lbl.config(fg=widgets.lerp_color(bg, fg, t))
            widgets.animate(self, dur, on_update)

        fade(title_lbl, theme.PANEL, theme.ACCENT)
        for lbl in body_labels:
            fade(lbl, theme.PANEL, theme.TEXT_DIM)
        for _row, lbl in mono_items:
            fade(lbl, theme.PANEL_ALT, theme.TEAL)

    # -- open / close animation ----------------------------------------------

    def _slide_in(self):
        self.update_idletasks()
        mx, my = self._master.winfo_x(), self._master.winfo_y()
        mw, mh = self._master.winfo_width(), self._master.winfo_height()
        target_x = mx + max(20, (mw - self.WIDTH) // 2)
        target_y = my + max(20, (mh - self.HEIGHT) // 2)
        start_x = target_x + 70

        self.geometry(f"{self.WIDTH}x{self.HEIGHT}+{start_x}+{target_y}")
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass

        def on_update(t):
            x = int(start_x + (target_x - start_x) * t)
            self.geometry(f"+{x}+{target_y}")
            try:
                self.attributes("-alpha", t)
            except tk.TclError:
                pass

        def on_done():
            self._reveal_steps()

        widgets.animate(self, 260, on_update, on_done)

    def _close(self):
        def on_update(t):
            try:
                self.attributes("-alpha", 1 - t)
            except tk.TclError:
                pass

        widgets.animate(self, 150, on_update, self.destroy)
