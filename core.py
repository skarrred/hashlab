"""
core.py — the actual hashing & strength logic for HashLab.

Deliberately kept free of any GUI code so it can be understood, reused,
and tested on its own. Everything in here is plain stdlib: hashlib for
the digests, hmac for a constant-time comparison, math for the entropy
estimate used by the strength meter.
"""

from __future__ import annotations

import hashlib
import hmac
import math
from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------------------
# Algorithm catalogue
# ---------------------------------------------------------------------------

_MERKLE_DAMGARD = (
    "Builds the digest with a Merkle–Damgård construction: the message is "
    "padded out to a multiple of the block size, then run block-by-block "
    "through a compression function, each block mixing in the running "
    "state left by the one before it."
)
_SPONGE = (
    "Built on the Keccak sponge construction: the message is absorbed into "
    "a large internal state through repeated permutation rounds, then the "
    "digest is squeezed back out of that same state."
)
_BLAKE2 = (
    "Uses a compression function descended from the ChaCha stream cipher, "
    "mixed through a HAIFA-style schedule — part of why BLAKE2 tends to "
    "run faster than MD5/SHA-2 in pure software while staying cryptographically strong."
)
_RIPEMD = (
    "A legacy 160-bit hash from the RIPEMD family. It is still seen in older "
    "systems and some blockchain tooling, but modern password designs should "
    "prefer a slow password hashing scheme."
)

SECURE = "secure"
LEGACY = "legacy"


@dataclass(frozen=True)
class Algorithm:
    display_name: str
    hashlib_name: str
    family_note: str
    status: str  # SECURE or LEGACY
    status_label: str


def _available_algorithm(display_name: str, hashlib_name: str, family_note: str,
                         status: str, status_label: str) -> Optional[Algorithm]:
    try:
        hashlib.new(hashlib_name)
    except (TypeError, ValueError):
        return None
    return Algorithm(display_name, hashlib_name, family_note, status, status_label)


ALGORITHMS: list[Algorithm] = [
    algo for algo in [
        Algorithm("MD5", "md5", _MERKLE_DAMGARD +
                  " MD5 is cryptographically broken (collisions are practical).",
                  LEGACY, "Insecure"),
        Algorithm("SHA-1", "sha1", _MERKLE_DAMGARD +
                  " SHA-1 is also broken and deprecated for security use.",
                  LEGACY, "Insecure"),
        _available_algorithm("RIPEMD-160", "ripemd160", _RIPEMD, LEGACY, "Legacy"),
        Algorithm("SHA-224", "sha224", _MERKLE_DAMGARD, SECURE, "Secure"),
        Algorithm("SHA-256", "sha256", _MERKLE_DAMGARD, SECURE, "Secure"),
        Algorithm("SHA-384", "sha384", _MERKLE_DAMGARD, SECURE, "Secure"),
        Algorithm("SHA-512", "sha512", _MERKLE_DAMGARD, SECURE, "Secure"),
        _available_algorithm("SHA-512/224", "sha512_224", _MERKLE_DAMGARD, SECURE, "Secure"),
        _available_algorithm("SHA-512/256", "sha512_256", _MERKLE_DAMGARD, SECURE, "Secure"),
        Algorithm("SHA3-224", "sha3_224", _SPONGE, SECURE, "Secure"),
        Algorithm("SHA3-256", "sha3_256", _SPONGE, SECURE, "Secure"),
        Algorithm("SHA3-384", "sha3_384", _SPONGE, SECURE, "Secure"),
        Algorithm("SHA3-512", "sha3_512", _SPONGE, SECURE, "Secure"),
        Algorithm("BLAKE2b", "blake2b", _BLAKE2, SECURE, "Secure"),
        Algorithm("BLAKE2s", "blake2s", _BLAKE2, SECURE, "Secure"),
    ] if algo is not None
]

_BY_NAME = {a.display_name: a for a in ALGORITHMS}


def get_algorithm(display_name: str) -> Algorithm:
    return _BY_NAME[display_name]


def default_algorithm() -> Algorithm:
    return get_algorithm("SHA-256")


def digest_bits(algorithm: Algorithm) -> int:
    """Output size of the algorithm in bits (fixed per algorithm, independent of input)."""
    return hashlib.new(algorithm.hashlib_name).digest_size * 8


# ---------------------------------------------------------------------------
# Hashing
# ---------------------------------------------------------------------------

@dataclass
class HashResult:
    algorithm: Algorithm
    input_text: str
    input_bytes: bytes
    salt_text: str
    salt_bytes: bytes
    hash_input_bytes: bytes
    hex_digest: str
    digest_size_bytes: int
    block_size_bytes: int


def compute_hash(algorithm: Algorithm, text: str, salt: str = "") -> HashResult:
    """Encode `text` as UTF-8, optionally prefix a salt, then hash it."""
    data = text.encode("utf-8")
    try:
        salt_bytes = bytes.fromhex(salt) if salt else b""
    except ValueError:
        salt_bytes = salt.encode("utf-8")
    hash_input = salt_bytes + data
    digest_obj = hashlib.new(algorithm.hashlib_name, hash_input)
    return HashResult(
        algorithm=algorithm,
        input_text=text,
        input_bytes=data,
        salt_text=salt,
        salt_bytes=salt_bytes,
        hash_input_bytes=hash_input,
        hex_digest=digest_obj.hexdigest(),
        digest_size_bytes=digest_obj.digest_size,
        block_size_bytes=digest_obj.block_size,
    )


def hashes_match(hex_a: str, hex_b: str) -> bool:
    """Constant-time digest comparison — this is how real systems verify
    a password without ever comparing (or storing) the raw text."""
    return hmac.compare_digest(hex_a, hex_b)


# ---------------------------------------------------------------------------
# Strength evaluation
# ---------------------------------------------------------------------------

# A small, well-known set of extremely common passwords. Pure entropy math
# would rate "password" or "qwertyuiop" as decent simply because the
# characters vary — checking against known-common picks catches that.
_COMMON_PASSWORDS = frozenset({
    "password", "123456", "123456789", "12345678", "12345", "1234", "1234567",
    "qwerty", "qwertyuiop", "letmein", "admin", "welcome", "iloveyou", "monkey",
    "dragon", "111111", "abc123", "password1", "sunshine", "princess",
    "football", "baseball", "shadow", "master", "superman", "trustno1",
    "michael", "ninja", "qazwsx", "1q2w3e4r", "passw0rd", "starwars",
})


@dataclass
class StrengthResult:
    percent: float
    level: int  # 0..5
    label: str
    entropy_bits: float
    length: int
    has_lower: bool
    has_upper: bool
    has_digit: bool
    has_symbol: bool
    is_common: bool = False


def strength_eval(password: str) -> StrengthResult:
    length = len(password)
    has_lower = any(c.islower() for c in password)
    has_upper = any(c.isupper() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_symbol = any(not c.isalnum() for c in password)

    if length == 0:
        return StrengthResult(0.0, 0, "Empty", 0.0, 0, False, False, False, False)

    charset = 0
    charset += 26 if has_lower else 0
    charset += 26 if has_upper else 0
    charset += 10 if has_digit else 0
    charset += 33 if has_symbol else 0
    charset = max(charset, 1)
    bits_per_char = math.log2(charset)

    unique_chars = set(password)
    unique_count = len(unique_chars)

    # First occurrence of each distinct character counts at full strength;
    # repeats of a character already seen add only a fraction of a bit,
    # since "aaaaaaaa" doesn't get safer just by getting longer.
    repeats = length - unique_count
    adjusted = unique_count * bits_per_char + repeats * bits_per_char * 0.15

    percent = max(0.0, min(100.0, (adjusted / 70.0) * 100.0))

    if percent < 20:
        level, label = 1, "Very Weak"
    elif percent < 40:
        level, label = 2, "Weak"
    elif percent < 60:
        level, label = 3, "Fair"
    elif percent < 80:
        level, label = 4, "Strong"
    else:
        level, label = 5, "Very Strong"

    # A trivial alphabet (1-2 distinct characters repeated) is always weak,
    # no matter how long it is.
    if unique_count <= 2 and length >= 4:
        level, label = min(level, 1), "Very Weak"
        percent = min(percent, 15.0)

    is_common = password.lower() in _COMMON_PASSWORDS
    if is_common:
        level, label = 1, "Very Weak"
        percent = min(percent, 10.0)

    return StrengthResult(percent, level, label, adjusted, length,
                           has_lower, has_upper, has_digit, has_symbol, is_common)


# ---------------------------------------------------------------------------
# "See working" step-by-step report
# ---------------------------------------------------------------------------

@dataclass
class Step:
    title: str
    lines: list[str]
    mono_lines: list[str] = field(default_factory=list)  # rendered in monospace


@dataclass
class WorkingReport:
    steps: list[Step]
    match: Optional[bool]
    password_hash: Optional[HashResult]
    confirm_hash: Optional[HashResult]


def build_working_report(algorithm: Algorithm, password: str, confirm: str,
                         salt: str = "") -> WorkingReport:
    steps: list[Step] = []

    steps.append(Step(
        "1 · Capture the input",
        [
            f"Password field: {len(password)} character(s)." if password else "Password field is empty.",
            f"Confirm field: {len(confirm)} character(s)." if confirm else "Confirm field is empty.",
        ],
    ))

    pw_hash = compute_hash(algorithm, password, salt) if password else None
    cf_hash = compute_hash(algorithm, confirm, salt) if confirm else None

    if pw_hash:
        preview = pw_hash.input_bytes[:8].hex()
        ellipsis = "…" if pw_hash.digest_size_bytes and len(pw_hash.input_bytes) > 8 else ""
        steps.append(Step(
            "2 · Encode to bytes (UTF-8)",
            [f"\"{password}\"  →  {len(pw_hash.input_bytes)} byte(s)"],
            [f"first bytes: {preview}{ellipsis}"],
        ))
        step_no = 3
        if salt:
            steps.append(Step(
                f"{step_no} · Mix in the salt",
                [
                    f"Salt value: {salt}",
                    "The salt bytes are placed before the password bytes before hashing.",
                ],
                [f"salt bytes: {pw_hash.salt_bytes.hex()}"],
            ))
            step_no += 1
        steps.append(Step(
            f"{step_no} · Run {algorithm.display_name}",
            [
                algorithm.family_note,
                f"Internal block size: {pw_hash.block_size_bytes} bytes   ·   "
                f"Output size: {pw_hash.digest_size_bytes} bytes "
                f"({pw_hash.digest_size_bytes * 8} bits)",
            ],
        ))
        step_no += 1
        steps.append(Step(
            f"{step_no} · Resulting digest (password)",
            [],
            [pw_hash.hex_digest],
        ))
    else:
        step_no = 2

    match = None
    if cf_hash:
        steps.append(Step(
            f"{step_no + 1} · Hash the confirmation the same way",
            [],
            [cf_hash.hex_digest],
        ))
        match = hashes_match(pw_hash.hex_digest, cf_hash.hex_digest) if pw_hash else False
        steps.append(Step(
            f"{step_no + 2} · Compare digests — not the raw text",
            [
                "Digests match → passwords are identical." if match
                else "Digests differ → passwords do not match.",
                "The comparison uses hmac.compare_digest, a constant-time check, "
                "so the time it takes can't leak where two strings differ.",
            ],
        ))

    steps.append(Step(
        "Good to know",
        ["This demo can show the raw algorithm output with or without a salt. "
         "Real password storage should use a unique salt and a slow, "
         "purpose-built KDF (bcrypt, scrypt or Argon2) — fast general-purpose "
         "hashes like these are cheap to brute-force at scale."],
    ))

    return WorkingReport(steps=steps, match=match, password_hash=pw_hash, confirm_hash=cf_hash)
