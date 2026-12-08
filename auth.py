"""auth.py - Password hashing. JWT login tokens are added in Phase 5."""

import hashlib
import hmac
import secrets

from config import PASSWORD_HASH_ITERATIONS

HASH_ALGORITHM = "pbkdf2_sha256"


def hash_password(password: str) -> str:
    """Hash a password. Returns "pbkdf2_sha256$<iterations>$<salt>$<hash>"."""
    salt = secrets.token_hex(16)  # random salt: same password, different hash
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), PASSWORD_HASH_ITERATIONS
    )
    return f"{HASH_ALGORITHM}${PASSWORD_HASH_ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Return True if the password matches the stored hash."""
    try:
        algorithm, iterations, salt, expected_hex = stored_hash.split("$")
    except ValueError:
        return False  # a broken hash never matches
    if algorithm != HASH_ALGORITHM:
        return False

    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iterations)
    )
    return hmac.compare_digest(digest.hex(), expected_hex)  # safe against timing attacks
