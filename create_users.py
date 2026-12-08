"""
create_users.py - Create data/users.json with 4 demo users.

Run: python create_users.py
"""

import json

from auth import hash_password, verify_password
from config import USERS_FILE

# Demo passwords only. users.json stores just the hashes.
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
    """Hash each demo password and build the users dict."""
    users = {}
    for demo in DEMO_USERS:
        print(f"Hashing password for {demo['username']}...")
        password_hash = hash_password(demo["password"])

        if not verify_password(demo["password"], password_hash):  # self-test
            raise RuntimeError(f"Password self-test failed for {demo['username']}")

        users[demo["username"]] = {
            "full_name": demo["full_name"],
            "job_title": demo["job_title"],
            "groups": demo["groups"],
            "password_hash": password_hash,
        }
    return users


def main() -> None:
    """Save users.json and print the demo logins."""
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
