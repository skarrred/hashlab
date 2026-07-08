"""
app.py — assembles the main HashLab window.

Layout: a thin header, then a body split into three columns — the algorithm
sidebar, the password/confirm form card, and the Hash Bot assistant panel.
Real-time behaviour (the strength orbit, live digest, match indicator, and
the assistant's running commentary) is driven from two callbacks,
_on_password_change and _on_confirm_change, wired to the PillInput widgets,
plus _on_algorithm_change wired to the sidebar.
"""

import secrets
import tkinter as tk
import tkinter.font as tkfont

import core
import theme
import widgets
import knowledge
from working_panel import WorkingPanel
from assistant import AssistantPanel


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("HashLab — Password Hashing Visualizer")
        self.geometry("1400x780")
        self.minsize(1280, 680)
        self.configure(bg=theme.BG)

        theme.init_fonts(self)
        self.current_algorithm = core.default_algorithm()
        self.salt_value = ""
        self._working_window = None

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_body()

        self._refresh_strength("")
        self._refresh_hash_outputs()
        self._init_assistant()

    def _init_assistant(self):
        self.assistant.set_current_algorithm(self.current_algorithm.display_name)
        self.assistant.say(
            "Hi — I'm Hash Bot. Pick an algorithm on the left or tap a question "
            "below and I'll explain what's going on. "
            + knowledge.describe(self.current_algorithm.display_name)
        )

    # -- header ---------------------------------------------------------------

    def _build_header(self):
        header = tk.Frame(self, bg=theme.BG, height=78)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(0, weight=1)

        left = tk.Frame(header, bg=theme.BG)
        left.grid(row=0, column=0, sticky="w", padx=30, pady=16)

        logo = tk.Canvas(left, width=40, height=40, bg=theme.BG, highlightthickness=0, bd=0)
        logo.pack(side="left", padx=(0, 12))
        widgets.round_rect(logo, 2, 2, 38, 38, 12, fill=theme.ACCENT_SOFT, outline=theme.ACCENT, width=1.3)
        logo_font = tkfont.Font(family=theme.SANS_FAMILY, size=16, weight="bold")
        logo.create_text(20, 20, text="#", fill=theme.ACCENT, font=logo_font)

        title_box = tk.Frame(left, bg=theme.BG)
        title_box.pack(side="left", fill="y")
        tk.Label(title_box, text="HashLab", bg=theme.BG, fg=theme.TEXT,
                 font=theme.font("title")).pack(anchor="w", pady=(5, 0))

    # -- body -------------------------------------------------------------------

    def _build_body(self):
        body = tk.Frame(self, bg=theme.BG)
        body.grid(row=1, column=0, sticky="nsew", padx=30, pady=(2, 26))
        body.grid_columnconfigure(0, weight=0)
        body.grid_columnconfigure(1, weight=1)
        body.grid_columnconfigure(2, weight=0)
        body.grid_rowconfigure(0, weight=1)

        self._build_sidebar(body)
        self._build_form(body)
        self._build_assistant(body)

    def _build_sidebar(self, body):
        sidebar_card = widgets.Card(body, theme.BG, fill=theme.PANEL, outline=theme.BORDER,
                                     radius=theme.RADIUS_LG, pad=16)
        sidebar_card.grid(row=0, column=0, sticky="n", padx=(0, 22))

        tk.Label(sidebar_card.body, text="ALGORITHM", bg=theme.PANEL, fg=theme.TEXT_FAINT,
                 font=theme.font("small")).pack(anchor="w", pady=(2, 12), padx=4)

        default_index = core.ALGORITHMS.index(self.current_algorithm)
        list_frame = tk.Frame(sidebar_card.body, bg=theme.PANEL)
        list_frame.pack(fill="x")
        self.sidebar = widgets.AlgoSidebar(list_frame, theme.PANEL, core.ALGORITHMS,
                                            self._on_algorithm_change, default_index=default_index,
                                            height=436)
        self.sidebar.pack(side="left")
        if self.sidebar.scrollable:
            algo_vbar = tk.Scrollbar(list_frame, orient="vertical", command=self.sidebar.yview,
                                     width=12, bd=0, highlightthickness=0)
            self.sidebar.configure(yscrollcommand=algo_vbar.set)
            algo_vbar.pack(side="right", fill="y", padx=(6, 0))

    def _build_form(self, body):
        main_area = tk.Frame(body, bg=theme.BG)
        main_area.grid(row=0, column=1, sticky="nsew")
        main_area.grid_columnconfigure(0, weight=1)

        form_card = widgets.Card(main_area, theme.BG, fill=theme.PANEL, outline=theme.BORDER,
                                  radius=theme.RADIUS_LG, pad=30)
        form_card.grid(row=0, column=0, sticky="n")
        fb = form_card.body

        algo_row = tk.Frame(fb, bg=theme.PANEL)
        algo_row.pack(fill="x", pady=(0, 20))
        tk.Label(algo_row, text="Hashing with", bg=theme.PANEL, fg=theme.TEXT_DIM,
                 font=theme.font("body")).pack(side="left")
        self.algo_name_label = tk.Label(algo_row, text=self.current_algorithm.display_name,
                                         bg=theme.PANEL, fg=theme.ACCENT, font=theme.font("heading"))
        self.algo_name_label.pack(side="left", padx=(6, 0))

        # --- password ---
        tk.Label(fb, text="Password", bg=theme.PANEL, fg=theme.TEXT,
                 font=theme.font("body_bold")).pack(anchor="w")
        self.password_input = widgets.PillInput(fb, theme.PANEL, secret=True, width=440, height=48)
        self.password_input.pack(anchor="w", pady=(8, 14))
        self.password_input.on_change(self._on_password_change)

        strength_row = tk.Frame(fb, bg=theme.PANEL)
        strength_row.pack(fill="x", pady=(2, 22))
        self.strength_orbit = widgets.EnergyOrbit(strength_row, theme.PANEL)
        self.strength_orbit.pack(side="left", padx=(0, 18))

        strength_info = tk.Frame(strength_row, bg=theme.PANEL)
        strength_info.pack(side="left", fill="both", expand=True)
        self.strength_label = tk.Label(strength_info, text="Start typing…", bg=theme.PANEL,
                                        fg=theme.TEXT_DIM, font=theme.font("body_bold"), anchor="w")
        self.strength_label.pack(anchor="w", pady=(16, 12))

        chips_frame = tk.Frame(strength_info, bg=theme.PANEL)
        chips_frame.pack(anchor="w")
        self.chip_labels = {}
        for key, text in [("length", "8+ chars"), ("upper", "A-Z"), ("lower", "a-z"),
                           ("digit", "0-9"), ("symbol", "symbol")]:
            lbl = tk.Label(chips_frame, text=text, bg=theme.PANEL_ALT, fg=theme.TEXT_FAINT,
                           font=theme.font("small"), padx=8, pady=3)
            lbl.pack(side="left", padx=3)
            self.chip_labels[key] = lbl

        # --- confirm ---
        tk.Label(fb, text="Confirm Password", bg=theme.PANEL, fg=theme.TEXT,
                 font=theme.font("body_bold")).pack(anchor="w")
        self.confirm_input = widgets.PillInput(fb, theme.PANEL, secret=True, width=440, height=48)
        self.confirm_input.pack(anchor="w", pady=(8, 10))
        self.confirm_input.on_change(self._on_confirm_change)

        match_row = tk.Frame(fb, bg=theme.PANEL)
        match_row.pack(fill="x", pady=(0, 22))
        self.match_indicator = widgets.MatchIndicator(match_row, theme.PANEL)
        self.match_indicator.pack(side="left")
        self.match_label = tk.Label(match_row, text="Type a password and confirm it",
                                     bg=theme.PANEL, fg=theme.TEXT_DIM, font=theme.font("body"))
        self.match_label.pack(side="left", padx=(10, 0))

        # --- optional salt ---
        salt_row = tk.Frame(fb, bg=theme.PANEL)
        salt_row.pack(fill="x", pady=(0, 18))
        salt_info = tk.Frame(salt_row, bg=theme.PANEL)
        salt_info.pack(side="left", fill="x", expand=True)
        tk.Label(salt_info, text="Salt", bg=theme.PANEL, fg=theme.TEXT,
                 font=theme.font("body_bold")).pack(anchor="w")
        self.salt_label = tk.Label(salt_info, text="No salt applied", bg=theme.PANEL,
                                   fg=theme.TEXT_DIM, font=theme.font("small"),
                                   anchor="w")
        self.salt_label.pack(anchor="w", pady=(4, 0))
        self.salt_btn = widgets.IconButton(salt_row, theme.PANEL, "Add salt",
                                            command=self._toggle_salt, width=126, height=38,
                                            base=theme.PANEL_ALT, hover=theme.BORDER,
                                            fg=theme.TEXT, font=theme.font("button"),
                                            pill=True, outline=theme.BORDER)
        self.salt_btn.pack(side="right", padx=(12, 0), pady=(4, 0))

        # --- live digest panel ---
        digest_card = widgets.Card(fb, theme.PANEL, fill=theme.PANEL_ALT, outline=theme.BORDER_SOFT,
                                    radius=theme.RADIUS_MD, pad=14)
        digest_card.pack(fill="x", pady=(0, 24))
        dcb = digest_card.body

        digest_header = tk.Frame(dcb, bg=theme.PANEL_ALT)
        digest_header.pack(fill="x")
        self.live_dot = widgets.LiveDot(digest_header, theme.PANEL_ALT, color=theme.TEAL, size=8)
        self.live_dot.pack(side="left", padx=(0, 8))
        tk.Label(digest_header, text="LIVE DIGEST", bg=theme.PANEL_ALT, fg=theme.TEXT_FAINT,
                 font=theme.font("small")).pack(side="left")
        self.digest_meta_label = tk.Label(digest_header, text="", bg=theme.PANEL_ALT,
                                           fg=theme.TEXT_FAINT, font=theme.font("small"))
        self.digest_meta_label.pack(side="right")

        digest_row = tk.Frame(dcb, bg=theme.PANEL_ALT)
        digest_row.pack(fill="x", pady=(10, 0))
        self.digest_var = tk.StringVar(value="—")
        digest_entry = tk.Entry(digest_row, textvariable=self.digest_var, state="readonly",
                                 readonlybackground=theme.PANEL_ALT, fg=theme.TEAL, bd=0,
                                 highlightthickness=0, font=theme.font("mono_sm"), relief="flat")
        digest_entry.pack(side="left", fill="x", expand=True)
        self.copy_btn = widgets.CopyButton(digest_row, theme.PANEL_ALT, lambda: self.digest_var.get())
        self.copy_btn.pack(side="right")

        # --- CTA ---
        self.cta_btn = widgets.IconButton(fb, theme.PANEL, "See how this works  →",
                                           command=self._open_working_panel, width=240, height=46,
                                           base=theme.ACCENT, hover=theme.ACCENT_HOVER, fg=theme.BG,
                                           font=theme.font("button"), pill=True)
        self.cta_btn.pack(anchor="w")

    def _build_assistant(self, body):
        assistant_card = widgets.Card(body, theme.BG, fill=theme.PANEL, outline=theme.BORDER,
                                       radius=theme.RADIUS_LG, pad=18)
        assistant_card.grid(row=0, column=2, sticky="nsew", padx=(22, 0))

        self.assistant = AssistantPanel(assistant_card.body, theme.PANEL)
        self.assistant.pack(fill="both", expand=True)

    # -- event handlers -----------------------------------------------------

    def _on_algorithm_change(self, algorithm):
        previous = self.current_algorithm
        self.current_algorithm = algorithm
        self.algo_name_label.config(text=algorithm.display_name)
        self._refresh_hash_outputs()
        self.assistant.set_current_algorithm(algorithm.display_name)
        self.assistant.say(knowledge.describe_switch(previous.display_name, algorithm.display_name))

    def _on_password_change(self, value):
        self._refresh_strength(value)
        self._refresh_hash_outputs()

    def _on_confirm_change(self, _value):
        self._refresh_hash_outputs()

    # -- refresh logic --------------------------------------------------------

    def _refresh_strength(self, password):
        s = core.strength_eval(password)
        color = theme.LEVEL_COLORS.get(s.level, theme.LEVEL_COLORS[0])
        self.strength_orbit.set_value(s.level, color)

        if s.level == 0:
            text, fg = "Start typing…", theme.TEXT_DIM
        elif s.is_common:
            text, fg = f"{s.label} — found in common password lists", theme.DANGER
        else:
            text, fg = f"{s.label}  ·  ~{s.entropy_bits:.0f} bits of entropy", color
        self.strength_label.config(text=text, fg=fg)

        checks = {
            "length": s.length >= 8, "upper": s.has_upper, "lower": s.has_lower,
            "digit": s.has_digit, "symbol": s.has_symbol,
        }
        for key, ok in checks.items():
            lbl = self.chip_labels[key]
            lbl.config(bg=(theme.TEAL_SOFT if ok else theme.PANEL_ALT),
                       fg=(theme.TEAL if ok else theme.TEXT_FAINT))

    def _refresh_hash_outputs(self):
        password = self.password_input.get()
        confirm = self.confirm_input.get()
        algo = self.current_algorithm

        salt_note = " · salted" if self.salt_value else ""
        self.digest_meta_label.config(text=f"{algo.display_name} · {core.digest_bits(algo)}-bit output{salt_note}")

        if password:
            self.digest_var.set(core.compute_hash(algo, password, self.salt_value).hex_digest)
        else:
            self.digest_var.set("—")

        if not password and not confirm:
            self.match_indicator.set_state("neutral")
            self.match_label.config(text="Type a password and confirm it", fg=theme.TEXT_DIM)
        elif not password:
            self.match_indicator.set_state("neutral")
            self.match_label.config(text="Enter a password first", fg=theme.TEXT_DIM)
        elif not confirm:
            self.match_indicator.set_state("typing")
            self.match_label.config(text="Waiting for confirmation…", fg=theme.TEXT_DIM)
        else:
            pw_hex = core.compute_hash(algo, password, self.salt_value).hex_digest
            cf_hex = core.compute_hash(algo, confirm, self.salt_value).hex_digest
            if core.hashes_match(pw_hex, cf_hex):
                self.match_indicator.set_state("match")
                label = "Salted hashes match — passwords are identical" if self.salt_value else "Hashes match — passwords are identical"
                self.match_label.config(text=label, fg=theme.TEAL)
            else:
                self.match_indicator.set_state("mismatch")
                self.match_label.config(text="Hashes don't match", fg=theme.DANGER)

    def _toggle_salt(self):
        if self.salt_value:
            self.salt_value = ""
            self.salt_label.config(text="No salt applied", fg=theme.TEXT_DIM)
            self.salt_btn.set_text("Add salt")
        else:
            self.salt_value = secrets.token_hex(8)
            self.salt_label.config(text=f"Using salt: {self.salt_value}", fg=theme.TEAL)
            self.salt_btn.set_text("Remove salt")
        self._refresh_hash_outputs()

    # -- working panel --------------------------------------------------------

    def _open_working_panel(self):
        if self._working_window is not None and self._working_window.winfo_exists():
            self._working_window.destroy()
        self._working_window = WorkingPanel(self, self.current_algorithm,
                                             self.password_input.get(), self.confirm_input.get(),
                                             self.salt_value)
