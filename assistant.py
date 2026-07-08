"""
assistant.py — the "Hash Bot" panel: a small chat-style UI that explains
what's happening, powered entirely by the curated explanations in knowledge.py.
"""

import tkinter as tk

import theme
import widgets
import knowledge


class AssistantPanel(tk.Frame):
    def __init__(self, parent, parent_bg):
        super().__init__(parent, bg=parent_bg)
        self._bg = parent_bg
        self._build_header()
        tk.Frame(self, bg=theme.BORDER_SOFT, height=1).pack(fill="x", pady=(2, 0))

        self.scroller = widgets.ScrollableFrame(self, self._bg)
        self.scroller.pack(fill="both", expand=True, pady=(10, 10))

        tk.Frame(self, bg=theme.BORDER_SOFT, height=1).pack(fill="x")
        self._prompts_frame = tk.Frame(self, bg=self._bg)
        self._prompts_frame.pack(fill="x", pady=(12, 0))
        self._current_algo_name = None

    # -- header ---------------------------------------------------------------

    def _build_header(self):
        header = tk.Frame(self, bg=self._bg)
        header.pack(fill="x", pady=(0, 4))

        avatar = tk.Canvas(header, width=32, height=32, bg=self._bg,
                           highlightthickness=0, bd=0)
        avatar.pack(side="left", padx=(0, 10))
        widgets.round_rect(avatar, 1, 1, 31, 31, 10, fill=theme.ACCENT_SOFT,
                           outline=theme.ACCENT, width=1.2)
        cx = cy = 16
        for dx, dy in ((0, -7), (0, 7), (-7, 0), (7, 0)):
            avatar.create_line(cx, cy, cx + dx, cy + dy, fill=theme.ACCENT, width=1.6, capstyle="round")
        avatar.create_oval(cx - 2.4, cy - 2.4, cx + 2.4, cy + 2.4, fill=theme.ACCENT, outline="")

        title_box = tk.Frame(header, bg=self._bg)
        title_box.pack(side="left")
        tk.Label(title_box, text="Hash Bot", bg=self._bg, fg=theme.TEXT,
                 font=theme.font("body_bold")).pack(anchor="w")
        tk.Label(title_box, text="Guided hashing explanations", bg=self._bg,
                 fg=theme.TEXT_FAINT, font=theme.font("small")).pack(anchor="w")

    # -- chat bubbles -----------------------------------------------------------

    def _add_bubble(self, text, sender, animate_text):
        row = tk.Frame(self.scroller.inner, bg=self._bg)
        row.pack(fill="x", padx=4, pady=(0, 10))

        is_user = (sender == "user")
        bubble_bg = theme.ACCENT_SOFT if is_user else theme.PANEL_ALT
        fg = theme.TEXT if is_user else theme.TEXT_DIM

        holder = tk.Frame(row, bg=self._bg)
        holder.pack(side=("right" if is_user else "left"), fill="none")

        bubble = tk.Frame(holder, bg=bubble_bg)
        bubble.pack()
        label = tk.Label(bubble, text=("" if animate_text else text), bg=bubble_bg, fg=fg,
                         font=theme.font("body"), justify="left", anchor="w",
                         wraplength=232, padx=12, pady=9)
        label.pack()

        self._scroll_to_bottom()
        if animate_text:
            self._typewriter(label, text)
        return row, label

    def _typewriter(self, label, text, delay=24):
        words = text.split(" ")

        def step(i=1):
            if not label.winfo_exists():
                return
            label.config(text=" ".join(words[:i]))
            self._scroll_to_bottom()
            if i < len(words):
                label.after(delay, lambda: step(i + 1))

        step()

    def _scroll_to_bottom(self):
        self.scroller.canvas.update_idletasks()
        self.scroller.canvas.yview_moveto(1.0)

    def _pulse(self, label, c1, c2, period=280):
        if not label.winfo_exists():
            return

        def on_update(t):
            if label.winfo_exists():
                label.config(fg=widgets.lerp_color(c1, c2, t))

        def on_done():
            self._pulse(label, c2, c1, period)

        widgets.animate(self, period, on_update, on_done)

    # -- public API ---------------------------------------------------------------

    def say(self, text):
        """Bot speaks: shows a brief pulsing '· · ·' placeholder, then
        replaces it with the real message revealed word by word."""
        placeholder_row, placeholder_label = self._add_bubble("·  ·  ·", "bot", animate_text=False)
        self._pulse(placeholder_label, theme.TEXT_FAINT, theme.TEXT_DIM)

        def reveal():
            if placeholder_row.winfo_exists():
                placeholder_row.destroy()
            self._add_bubble(text, "bot", animate_text=True)

        self.after(420, reveal)

    def ask(self, question_text, answer_text):
        """User 'asks' something (instant bubble), then the bot answers."""
        self._add_bubble(question_text, "user", animate_text=False)
        self.say(answer_text)

    def set_current_algorithm(self, display_name):
        self._current_algo_name = display_name
        self._rebuild_prompts()

    def _rebuild_prompts(self):
        for child in self._prompts_frame.winfo_children():
            child.destroy()
        if not self._current_algo_name:
            return
        for key, label_template in knowledge.QUICK_PROMPTS:
            label_text = label_template.format(algo=self._current_algo_name)
            self._make_chip(label_text, key)

    def _make_chip(self, label_text, prompt_key):
        chip = tk.Label(self._prompts_frame, text=label_text, bg=theme.PANEL_ALT,
                        fg=theme.TEXT_DIM, font=theme.font("small"), padx=12, pady=8,
                        anchor="w", cursor="hand2")
        chip.pack(fill="x", pady=3)
        chip.bind("<Enter>", lambda e: chip.config(bg=theme.BORDER, fg=theme.TEXT))
        chip.bind("<Leave>", lambda e: chip.config(bg=theme.PANEL_ALT, fg=theme.TEXT_DIM))
        chip.bind("<Button-1>", lambda e: self._on_chip_click(label_text, prompt_key))

    def _on_chip_click(self, label_text, prompt_key):
        answer = knowledge.answer_for(prompt_key, self._current_algo_name)
        self.ask(label_text, answer)
