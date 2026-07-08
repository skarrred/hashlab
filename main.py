"""
HashLab — a small desktop app that showcases password hashing.

Run:
    python3 main.py

Everything here is Python's standard library: tkinter for the window,
hashlib/hmac/math for the actual hashing and strength logic in core.py.
Nothing to install.
"""

from app import App

if __name__ == "__main__":
    app = App()
    app.mainloop()
