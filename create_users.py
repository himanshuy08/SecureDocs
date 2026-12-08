"""
create_users.py - Create data/users.json with 4 demo users.

Run: python create_users.py
"""

import json

from auth import hash_password
from config import USERS_FILE

# Demo passwords only. users.json stores just the hashes.
DEMO_USERS = [
    {"username": "alice", "password": "alice123", "full_name": "Alice Moreno",
     "job_title": "Software Engineer", "groups": ["all_employees"]},
    {"username": "henry", "password": "henry123", "full_name": "Henry Okafor",
     "job_title": "HR Business Partner", "groups": ["all_employees", "hr"]},
    {"username": "fiona", "password": "fiona123", "full_name": "Fiona Park",
     "job_title": "Financial Analyst", "groups": ["all_employees", "finance"]},
    {"username": "marcus", "password": "marcus123", "full_name": "Marcus Lee",
     "job_title": "Engineering Manager", "groups": ["all_employees", "managers"]},
]


def main() -> None:
    """Hash the demo passwords and save users.json."""
    users = {}
    for user in DEMO_USERS:
        print(f"  {user['username']} / {user['password']} -> {', '.join(user['groups'])}")
        users[user["username"]] = {
            "full_name": user["full_name"],
            "job_title": user["job_title"],
            "groups": user["groups"],
            "password_hash": hash_password(user["password"]),
        }

    USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")
    print(f"Saved {len(users)} users to {USERS_FILE}")


if __name__ == "__main__":
    main()
