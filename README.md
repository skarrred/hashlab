# HashLab — Password Hashing Visualizer

A small desktop app that showcases how password hashing actually works:
live strength scoring, a hash digest that updates as you type, a
confirm-password field that's verified by **comparing hashes** (not the
raw text), and a step-by-step breakdown of the whole pipeline.

Built entirely on Python's standard library — `tkinter` for the window,
`hashlib` / `hmac` / `math` for the real logic. Nothing to `pip install`.

## Run it

```
python3 main.py
```

That's it. If `tkinter` isn't already available on your system (it ships
by default with the official Windows/Mac installers):

- **Linux (Debian/Ubuntu):** `sudo apt install python3-tk`
- **Linux (Fedora):** `sudo dnf install python3-tkinter`
- **macOS / Windows (python.org installer):** already included

## What it does

- **Pick an algorithm** from the scrollable sidebar — MD5, SHA-1,
  RIPEMD-160, SHA-2 variants, SHA-3 variants, BLAKE2b, and BLAKE2s.
  Legacy algorithms are labeled separately from modern secure choices.
- **Type a password** and watch the energy orbit react in real time — a
  glowing core with particles orbiting it; particle count, orbit speed,
  and color all scale with the strength level. Strength itself is
  entropy-based (character variety × length, with repeated characters
  discounted), and it also flags anything found on a small built-in list
  of extremely common passwords.
- **Type a confirmation** — both fields are hashed independently with the
  selected algorithm, and the two *digests* are compared with
  `hmac.compare_digest` (a constant-time check), not the plaintext. This
  mirrors how real login systems verify a password.
- **The live digest panel** shows the actual hex digest of whatever is in
  the password field right now, with a one-click copy button.
- **Add a salt** with the salt button to mix a random value into the
  password before hashing. The same salt is applied to the confirmation
  field so the digest comparison stays clear.
- **"See how this works"** opens a panel that walks through the entire
  pipeline for the current input: capturing the text, UTF-8 encoding,
  running the chosen algorithm (with a short note on how that family of
  hash functions is built internally), the resulting digest, and the
  digest comparison — plus a closing note on why production systems
  should pair unique salts with a slow KDF (bcrypt/scrypt/Argon2).
- **Hash Bot** (right panel) explains the currently selected algorithm,
  comments with a "why this over that" note every time you switch
  algorithms, and answers a few quick questions via clickable chips. All
  of it comes from `knowledge.py`.

## Project structure

```
main.py            entry point
core.py            the actual hashing & strength logic — no GUI code,
                    fully testable on its own (see below)
knowledge.py        curated explanations for the Hash Bot assistant —
                    also no GUI code, also fully testable
theme.py           color palette, fonts
widgets.py         reusable animated widgets (rounded cards, pill inputs,
                    the energy orbit, sidebar, buttons, etc.)
assistant.py        the Hash Bot chat-style panel
working_panel.py    the "See how this works" slide-in window
app.py             assembles the main window
```

`core.py` has no GUI dependency at all, so you can poke at the real logic
directly:

```python
import core
algo = core.get_algorithm("SHA-256")
print(core.compute_hash(algo, "hello world").hex_digest)
print(core.strength_eval("Tr0ub4dor&3").label)
```

## A note on security

This app can show the raw algorithm output with or without a salt; that's
the point, it's a teaching tool. **Don't use fast general-purpose hashes
alone for real password storage.** Production systems should use a unique
salt per password and a slow, purpose-built KDF (bcrypt, scrypt, or
Argon2).
