"""
theme.py — the look of HashLab: colors, fonts, spacing.

Kept in one place so the whole app can be re-skinned by editing values
here, and so widgets.py / app.py never hard-code a color directly.
"""

import tkinter.font as tkfont

# --- Palette ---------------------------------------------------------------
BG          = "#0e1015"   # app background
PANEL       = "#161922"   # cards / sidebar
PANEL_ALT   = "#1c2030"   # inputs, recessed surfaces
BORDER      = "#262c3d"
BORDER_SOFT = "#1f2433"

TEXT        = "#eef1f8"
TEXT_DIM    = "#8b93ac"
TEXT_FAINT  = "#5b6178"

ACCENT      = "#7c5cff"   # violet — primary brand
ACCENT_HOVER= "#9277ff"
ACCENT_SOFT = "#241f44"
TEAL        = "#22d3ad"   # secondary accent — success / secure
TEAL_SOFT   = "#103a32"

DANGER      = "#ff5c7a"
DANGER_SOFT = "#3a1f29"
WARNING     = "#ffb454"

# Strength meter levels: 0 empty .. 5 very strong
LEVEL_COLORS = {
    0: BORDER,
    1: "#ff5c7a",
    2: "#ff9a5c",
    3: "#ffd95c",
    4: "#8fe27d",
    5: "#22d3ad",
}

RADIUS_LG = 20
RADIUS_MD = 14
RADIUS_SM = 10

# --- Fonts -------------------------------------------------------------------
_SANS_CANDIDATES = ["Segoe UI", "SF Pro Text", "Helvetica Neue", "Helvetica", "Arial"]
_MONO_CANDIDATES = ["Cascadia Mono", "Consolas", "SF Mono", "Menlo", "JetBrains Mono", "Courier New"]

_fonts = {}
SANS_FAMILY = "TkDefaultFont"
MONO_FAMILY = "TkFixedFont"


def _pick(candidates, available):
    for name in candidates:
        if name in available:
            return name
    return "TkDefaultFont"


def init_fonts(root):
    """Call once, right after the Tk root is created."""
    global SANS_FAMILY, MONO_FAMILY
    available = set(tkfont.families(root))
    SANS_FAMILY = _pick(_SANS_CANDIDATES, available)
    MONO_FAMILY = _pick(_MONO_CANDIDATES, available)
    sans, mono = SANS_FAMILY, MONO_FAMILY

    _fonts["title"]    = tkfont.Font(family=sans, size=20, weight="bold")
    _fonts["subtitle"] = tkfont.Font(family=sans, size=10)
    _fonts["heading"]  = tkfont.Font(family=sans, size=12, weight="bold")
    _fonts["body"]     = tkfont.Font(family=sans, size=10)
    _fonts["body_bold"]= tkfont.Font(family=sans, size=10, weight="bold")
    _fonts["small"]    = tkfont.Font(family=sans, size=9)
    _fonts["input"]    = tkfont.Font(family=sans, size=13)
    _fonts["button"]   = tkfont.Font(family=sans, size=11, weight="bold")
    _fonts["mono"]     = tkfont.Font(family=mono, size=10)
    _fonts["mono_sm"]  = tkfont.Font(family=mono, size=9)
    return _fonts


def font(name):
    return _fonts[name]
