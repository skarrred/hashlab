"""
knowledge.py — the "brain" behind the Hash Bot assistant.

Everything here is plain, hand-written, factual text plus a small amount of
templating logic to generate "why this over that" comparisons. It keeps the
explanations quick, consistent, and fully testable like any other code.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Facts:
    tagline: str       # one-line "what is this" hook
    era: str           # short origin/history note
    family: str        # construction family, short label
    bits: int          # output size in bits
    speed: str         # qualitative speed description
    security: str      # "secure" or "broken"
    detail: str        # one sentence of "why" for the security verdict
    good_for: str       # typical real-world use


FACTS: dict[str, Facts] = {
    "MD5": Facts(
        tagline="One of the earliest widely-used hash functions.",
        era="Designed by Ron Rivest in 1991.",
        family="Merkle–Damgård",
        bits=128,
        speed="very fast",
        security="broken",
        detail="practical collisions have been found since 2004 — two different inputs producing the same digest in seconds on a laptop.",
        good_for="non-security checksums only (e.g. detecting accidental file corruption), never anything security-sensitive.",
    ),
    "SHA-1": Facts(
        tagline="The successor to MD5, used for two decades in TLS and Git.",
        era="Published by NIST in 1995.",
        family="Merkle–Damgård",
        bits=160,
        speed="fast",
        security="broken",
        detail="Google and CWI Amsterdam published a real collision (the 'SHAttered' attack) in 2017.",
        good_for="legacy compatibility only — most major browsers and certificate authorities have already retired it.",
    ),
    "RIPEMD-160": Facts(
        tagline="A compact 160-bit hash still found in older systems and some blockchain tooling.",
        era="Published in 1996 by the RIPE project.",
        family="Merkle–Damgård",
        bits=160,
        speed="fast",
        security="legacy",
        detail="its short 160-bit output and age make it a compatibility choice, not a modern password-storage choice.",
        good_for="legacy interoperability and historical comparison.",
    ),
    "SHA-224": Facts(
        tagline="A shorter SHA-2 variant with a 224-bit digest.",
        era="Standardized by NIST as part of SHA-2.",
        family="Merkle–Damgård",
        bits=224,
        speed="moderate",
        security="secure",
        detail="no practical attack is known; it is less common than SHA-256 but uses the same SHA-2 design family.",
        good_for="protocols that explicitly require a 224-bit SHA-2 digest.",
    ),
    "SHA-256": Facts(
        tagline="The most widely deployed hash function on the internet today.",
        era="Part of the SHA-2 family, published by NIST in 2001.",
        family="Merkle–Damgård",
        bits=256,
        speed="moderate",
        security="secure",
        detail="no practical attack is known; it underpins TLS certificates, Bitcoin, and most software checksums.",
        good_for="general-purpose integrity checks, digital signatures, blockchains.",
    ),
    "SHA-384": Facts(
        tagline="SHA-512's internals, truncated to a shorter, still-huge output.",
        era="Published alongside SHA-512 in 2001 (SHA-2 family).",
        family="Merkle–Damgård",
        bits=384,
        speed="moderate",
        security="secure",
        detail="inherits SHA-512's security margin; the truncation is specifically designed to avoid known length-extension shortcuts.",
        good_for="contexts that want SHA-512's internal strength without printing a 128-character hex string.",
    ),
    "SHA-512": Facts(
        tagline="SHA-256's bigger sibling — often faster on modern 64-bit CPUs despite the larger output.",
        era="Published alongside SHA-256 in 2001 (SHA-2 family).",
        family="Merkle–Damgård",
        bits=512,
        speed="fast on 64-bit hardware",
        security="secure",
        detail="no practical attack is known; its bigger internal state gives an even larger security margin than SHA-256.",
        good_for="anywhere SHA-256 fits, when a larger digest or 64-bit-optimized speed is preferred.",
    ),
    "SHA-512/224": Facts(
        tagline="SHA-512's 64-bit-optimized core with a 224-bit output.",
        era="Standardized by NIST as an extra SHA-2 variant.",
        family="Merkle–Damgård",
        bits=224,
        speed="fast on 64-bit hardware",
        security="secure",
        detail="it keeps SHA-512's internal structure while returning a shorter, domain-separated digest.",
        good_for="systems that want SHA-512-family internals but a compact digest.",
    ),
    "SHA-512/256": Facts(
        tagline="SHA-512's 64-bit-optimized core with a SHA-256-sized output.",
        era="Standardized by NIST as an extra SHA-2 variant.",
        family="Merkle–Damgård",
        bits=256,
        speed="fast on 64-bit hardware",
        security="secure",
        detail="it is not just SHA-512 chopped down; it uses different initial values for a distinct SHA-2 variant.",
        good_for="64-bit systems that want a 256-bit SHA-2 digest.",
    ),
    "SHA3-224": Facts(
        tagline="A compact SHA-3 variant built on the Keccak sponge.",
        era="Standardized by NIST in 2015.",
        family="Sponge (Keccak)",
        bits=224,
        speed="slower (sponge construction overhead)",
        security="secure",
        detail="it shares SHA-3's structural independence from SHA-2 with a shorter output size.",
        good_for="protocols that explicitly need a 224-bit SHA-3 digest.",
    ),
    "SHA3-256": Facts(
        tagline="A structurally different hash, picked as a hedge in case SHA-2 were ever broken.",
        era="Won NIST's public hash competition in 2012, standardized in 2015.",
        family="Sponge (Keccak)",
        bits=256,
        speed="slower (sponge construction overhead)",
        security="secure",
        detail="built on an entirely different mathematical structure than SHA-1/2, so a future weakness in one family is unlikely to affect the other.",
        good_for="diversifying away from Merkle–Damgård designs; some newer protocols and blockchains.",
    ),
    "SHA3-512": Facts(
        tagline="The same Keccak sponge as SHA3-256, squeezing out a bigger digest.",
        era="Standardized by NIST in 2015 alongside SHA3-256.",
        family="Sponge (Keccak)",
        bits=512,
        speed="slower (sponge construction overhead)",
        security="secure",
        detail="shares SHA3-256's structural independence from SHA-2, just with more output bits.",
        good_for="same niche as SHA3-256, when a larger digest is wanted.",
    ),
    "SHA3-384": Facts(
        tagline="A middle-sized SHA-3 option with a 384-bit digest.",
        era="Standardized by NIST in 2015 alongside the rest of SHA-3.",
        family="Sponge (Keccak)",
        bits=384,
        speed="slower (sponge construction overhead)",
        security="secure",
        detail="it offers SHA-3's sponge design with an output size between SHA3-256 and SHA3-512.",
        good_for="applications that want SHA-3 with a larger-than-256-bit digest.",
    ),
    "BLAKE2b": Facts(
        tagline="A modern hash built to be faster than MD5 while staying as secure as SHA-3.",
        era="Designed in 2012 by Aumasson, Neves, Wilcox-O'Hearn and Winnerlein.",
        family="ChaCha-derived",
        bits=512,
        speed="very fast",
        security="secure",
        detail="no practical attack is known; it's used as the default hash in tools like the Argon2 password hasher and many checksum utilities.",
        good_for="file checksums, content addressing, and as a fast building block inside other crypto schemes.",
    ),
    "BLAKE2s": Facts(
        tagline="BLAKE2b's sibling, tuned for smaller/8–32-bit platforms.",
        era="Designed alongside BLAKE2b in 2012.",
        family="ChaCha-derived",
        bits=256,
        speed="very fast",
        security="secure",
        detail="same design lineage as BLAKE2b, just optimized for word sizes used on smaller processors.",
        good_for="embedded or resource-constrained environments that still want BLAKE2's speed and security.",
    ),
}


def describe(name: str) -> str:
    f = FACTS[name]
    if f.security == "secure":
        verdict = "is currently considered secure"
    elif f.security == "legacy":
        verdict = "is best treated as a legacy compatibility choice"
    else:
        verdict = "is considered broken today"
    return (f"{f.tagline} {f.era} It's a {f.family} hash producing a {f.bits}-bit "
            f"digest, runs {f.speed}, and {verdict} — {f.detail}")


def _sentence(text: str) -> str:
    """Capitalize just the first character without mangling acronyms
    elsewhere in the sentence (str.capitalize() lowercases everything else,
    which turns 'SHA-1' into 'sha-1')."""
    return text[0].upper() + text[1:] if text else text


def describe_switch(old_name: str, new_name: str) -> str:
    """A short 'why this over that' note for switching old_name -> new_name."""
    if old_name == new_name:
        return describe(new_name)

    old, new = FACTS[old_name], FACTS[new_name]
    parts = []

    old_modern = old.security == "secure"
    new_modern = new.security == "secure"

    if old_modern and not new_modern:
        if new.security == "legacy":
            parts.append(f"Heads up — {new_name} is mainly a legacy compatibility pick: {new.detail}")
        else:
            parts.append(f"Heads up — {new_name} is considered broken today: {new.detail}")
        parts.append(f"{old_name} would have been the safer pick for anything real.")
        return " ".join(parts)

    if not old_modern and new_modern:
        parts.append(f"Good move leaving {old_name} behind.")
        parts.append(f"{new_name} doesn't share its weaknesses: {new.detail}")
        return " ".join(parts)

    if not old_modern and not new_modern:
        parts.append(f"Both {old_name} and {new_name} are legacy or broken choices — "
                      f"use them only when you are deliberately comparing older designs.")
        if old.family != new.family:
            parts.append(f"{new_name} uses a {new.family} design versus {old_name}'s "
                          f"{old.family}, but that doesn't change the verdict here.")
        return " ".join(parts)

    # both secure — compare design
    if old.family != new.family:
        parts.append(f"{new_name} uses a {new.family} design, versus {old_name}'s {old.family}.")
        parts.append(_sentence(new.detail))
    elif old.bits != new.bits:
        parts.append(f"Same {new.family} construction as {old_name}, just a "
                      f"{new.bits}-bit digest instead of {old.bits}.")
        parts.append("Both are well beyond any practical attack today, so the bigger "
                      "output mainly shrinks the already-astronomical odds of a "
                      "coincidental collision rather than adding real-world security.")
    else:
        parts.append(_sentence(new.detail))

    if old.speed != new.speed:
        parts.append(f"Speed-wise, {new_name} runs {new.speed}, versus {old_name}'s {old.speed}.")
    else:
        parts.append(f"Speed-wise, the two run about the same.")
    return " ".join(parts)


PROCESS_EXPLAINER = (
    "Every time you type, the password field is encoded to UTF-8 bytes, "
    "fed through the selected algorithm's compression function in fixed-size "
    "blocks, and reduced to a fixed-length digest. Change a single character "
    "anywhere in the input and the whole digest comes out completely "
    "different — that's the 'avalanche effect', and it's exactly why hashes "
    "are useful for verification: there's no way to predict the output "
    "without actually running the input through the algorithm. Click "
    "'See how this works' below the form to watch this happen step by step "
    "for whatever's in the fields right now."
)

SALT_EXPLAINER = (
    "A salt is a random value mixed into the password before hashing, "
    "stored alongside the resulting hash. Without one, two users with the "
    "same password get the same digest — which lets an attacker pre-compute "
    "hashes for common passwords once (a 'rainbow table') and reuse that "
    "table against every stolen database they find. A unique salt per "
    "password defeats that. On top of salting, real systems also use a "
    "deliberately slow algorithm (bcrypt, scrypt, or Argon2) instead of a "
    "fast general-purpose hash like the ones in this app — speed is a "
    "feature for checksums, but a liability for password storage, since a "
    "fast hash just means an attacker can also try billions of guesses "
    "per second."
)

COLLISION_EXPLAINER = (
    "A collision is when two different inputs produce the same hash output. "
    "It's mathematically guaranteed to be possible eventually — a hash "
    "squeezes infinite possible inputs into a fixed-size output — but a "
    "good hash function makes finding one computationally infeasible, "
    "ideally requiring more attempts than there are atoms in the observable "
    "universe. MD5 and SHA-1 are 'broken' specifically because researchers "
    "found practical shortcuts that make collisions findable in seconds to "
    "hours instead, which is why both are retired from security-sensitive use."
)


QUICK_PROMPTS = [
    ("about", "About {algo}"),
    ("process", "What just happened?"),
    ("salt", "Why salt & slow hashing?"),
    ("collision", "What's a collision?"),
]


def answer_for(prompt_key: str, current_algo_name: str) -> str:
    if prompt_key == "about":
        return describe(current_algo_name)
    if prompt_key == "process":
        return PROCESS_EXPLAINER
    if prompt_key == "salt":
        return SALT_EXPLAINER
    if prompt_key == "collision":
        return COLLISION_EXPLAINER
    return "Not sure about that one."
