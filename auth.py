"""
auth.py - Who is the user?

Phase 1: password hashing and checking.
Phase 5: JWT login tokens will be added here.

Passwords are hashed with PBKDF2-SHA256 from Python's standard library,
so no extra package is needed.
"""

import hashlib
import hmac
import secrets

from config import PASSWORD_HASH_ITERATIONS

HASH_ALGORITHM = "pbkdf2_sha256"


def hash_password(password: str) -> str:
    """Hash a password with a random salt.

    Returns one string: "pbkdf2_sha256$<iterations>$<salt>$<hash>".
    Everything needed to check the password later is stored together, so if we
    raise PASSWORD_HASH_ITERATIONS one day, old hashes still work.
    """
    # A random salt per user means two people with the same password get
    # different hashes, so attackers cannot use precomputed "rainbow tables".
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), PASSWORD_HASH_ITERATIONS
    )
    return f"{HASH_ALGORITHM}${PASSWORD_HASH_ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Return True if `password` matches `stored_hash` (made by hash_password)."""
    try:
        algorithm, iterations, salt, expected_hex = stored_hash.split("$")
    except ValueError:
        return False  # a broken hash must never count as a match
    if algorithm != HASH_ALGORITHM:
        return False

    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iterations)
    )
    # compare_digest takes the same time no matter where the two strings differ,
    # so an attacker cannot learn the hash by timing many login attempts.
    return hmac.compare_digest(digest.hex(), expected_hex)
