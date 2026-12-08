"""
create_users.py - Create data/users.json with the 4 demo users.

Run it once (re-running is safe; it overwrites the file with fresh hashes):
    python create_users.py

Only password HASHES are saved in users.json. The plain passwords below exist
so you can log in to the demo. Never keep real passwords in source code.
"""

import json

from auth import hash_password, verify_password
from config import USERS_FILE

# One user per group, so each permission level can be tested.
DEMO_USERS = [
    {
        "username": "alice",
        "password": "alice123",
        "full_name": "Alice Moreno",
        "job_title": "Software Engineer",
        "groups": ["all_employees"],
    },
    {
        "username": "henry",
        "password": "henry123",
        "full_name": "Henry Okafor",
        "job_title": "HR Business Partner",
        "groups": ["all_employees", "hr"],
    },
    {
        "username": "fiona",
        "password": "fiona123",
        "full_name": "Fiona Park",
        "job_title": "Financial Analyst",
        "groups": ["all_employees", "finance"],
    },
    {
        "username": "marcus",
        "password": "marcus123",
        "full_name": "Marcus Lee",
        "job_title": "Engineering Manager",
        "groups": ["all_employees", "managers"],
    },
]


def build_users() -> dict:
    """Hash each demo password and return the dict that goes into users.json."""
    users = {}
    for demo in DEMO_USERS:
        print(f"Hashing password for {demo['username']}...")
        password_hash = hash_password(demo["password"])

        # Self-test: if this ever fails, hash_password and verify_password disagree.
        if not verify_password(demo["password"], password_hash):
            raise RuntimeError(f"Password self-test failed for {demo['username']}")

        users[demo["username"]] = {
            "full_name": demo["full_name"],
            "job_title": demo["job_title"],
            "groups": demo["groups"],
            "password_hash": password_hash,
        }
    return users


def main() -> None:
    """Write users.json and print the demo logins."""
    users = build_users()
    USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(USERS_FILE, "w", encoding="utf-8") as file:
        json.dump(users, file, indent=2)

    print(f"\nSaved {len(users)} users to {USERS_FILE}\n")
    print(f"{'USERNAME':<10} {'PASSWORD':<11} GROUPS")
    print("-" * 50)
    for demo in DEMO_USERS:
        print(f"{demo['username']:<10} {demo['password']:<11} {', '.join(demo['groups'])}")


if __name__ == "__main__":
    main()
