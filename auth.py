"""
auth.py - Users, passwords (PBKDF2 hashes) and login tokens (JWT).

Run: python auth.py   (creates data/users.json with the demo users)
"""

import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone

import jwt

from config import JWT_ALGORITHM, JWT_EXPIRE_MINUTES, JWT_SECRET, PASSWORD_HASH_ITERATIONS, USERS_FILE

HASH_ALGORITHM = "pbkdf2_sha256"

# Demo users, one per group: username -> (password, full name, job title, groups).
# Only the password hashes are saved. Never put real passwords in code.
DEMO_USERS = {
    "alice": ("alice123", "Alice Moreno", "Software Engineer", ["all_employees"]),
    "henry": ("henry123", "Henry Okafor", "HR Business Partner", ["all_employees", "hr"]),
    "fiona": ("fiona123", "Fiona Park", "Financial Analyst", ["all_employees", "finance"]),
    "marcus": ("marcus123", "Marcus Lee", "Engineering Manager", ["all_employees", "managers"]),
}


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


def load_users() -> dict:
    """Read users.json (re-read each time, so changes apply at once)."""
    return json.loads(USERS_FILE.read_text(encoding="utf-8"))


def authenticate(username: str, password: str) -> dict | None:
    """Return the user if the username and password are right, else None."""
    user = load_users().get(username)
    if user is None or not verify_password(password, user["password_hash"]):
        return None
    return user


def create_token(username: str) -> str:
    """Make a signed JWT with the username and an expiry time (no groups inside)."""
    expires = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES)
    return jwt.encode({"sub": username, "exp": expires}, JWT_SECRET, algorithm=JWT_ALGORITHM)


def read_token(token: str) -> str | None:
    """Return the username from a valid token, or None if it is fake or expired."""
    try:
        payload = jwt.decode(
            token, JWT_SECRET,
            algorithms=[JWT_ALGORITHM],  # fixed list blocks "alg: none" tricks
            options={"require": ["sub", "exp"]},  # tokens must expire
        )
        return payload["sub"]
    except jwt.InvalidTokenError:
        return None


def create_demo_users() -> None:
    """Hash the demo passwords and save data/users.json."""
    users = {}
    for username, (password, full_name, job_title, groups) in DEMO_USERS.items():
        print(f"  {username} / {password} -> {', '.join(groups)}")
        users[username] = {"full_name": full_name, "job_title": job_title, "groups": groups,
                           "password_hash": hash_password(password)}
    USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")
    print(f"Saved {len(users)} users to {USERS_FILE}")


if __name__ == "__main__":
    create_demo_users()
