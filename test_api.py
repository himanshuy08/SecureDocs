"""
test_api.py - Test login, tokens, permissions and the audit log (no server needed).

Run: python test_api.py
"""

import json
from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from api import app
from config import AUDIT_LOG_FILE, JWT_ALGORITHM, JWT_SECRET, RESTRICTED_MESSAGE

client = TestClient(app)
SALARY_QUESTION = "What is the salary range for a Senior Engineer?"


def login(username: str, password: str) -> int | str:
    """Log in. Returns the token, or the HTTP status code if login failed."""
    response = client.post("/login", json={"username": username, "password": password})
    return response.json()["token"] if response.status_code == 200 else response.status_code


def ask(token: str, question: str):
    """Send a question with a token and return the HTTP response."""
    return client.post("/ask", json={"question": question}, headers={"Authorization": f"Bearer {token}"})


def make_token(username: str, minutes: int, secret: str = JWT_SECRET) -> str:
    """Make a token by hand, to test expired or forged tokens."""
    expires = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    return jwt.encode({"sub": username, "exp": expires}, secret, algorithm=JWT_ALGORITHM)


def check(name: str, passed: bool) -> bool:
    """Print PASS or FAIL for one test."""
    print(f"{'PASS' if passed else 'FAIL'}: {name}")
    return passed


def main() -> None:
    """Run all API tests."""
    results = [
        check("wrong password is rejected", login("alice", "wrong") == 401),
        check("unknown user is rejected", login("mallory", "alice123") == 401),
        check("missing token is rejected", client.post("/ask", json={"question": "hi"}).status_code in (401, 403)),
        check("fake token is rejected", ask("not-a-real-token", "hi").status_code == 401),
        check("expired token is rejected", ask(make_token("alice", minutes=-1), "hi").status_code == 401),
        check("token signed with the wrong secret is rejected",
              ask(make_token("henry", minutes=5, secret="attacker-secret-attacker-secret!"), "hi").status_code == 401),
    ]

    alice = login("alice", "alice123")
    henry = login("henry", "henry123")
    results.append(check("too-long question is rejected", ask(alice, "x" * 501).status_code == 422))

    print("\nAsking real questions (takes a few seconds)...")
    lines_before = len(AUDIT_LOG_FILE.read_text(encoding="utf-8").splitlines()) if AUDIT_LOG_FILE.exists() else 0
    alice_reply = ask(alice, SALARY_QUESTION).json()
    henry_reply = ask(henry, SALARY_QUESTION).json()
    print(f"  alice: {alice_reply}")
    print(f"  henry: {henry_reply}\n")

    results.append(check("alice gets the restricted message",
                         alice_reply["answer"] == RESTRICTED_MESSAGE and alice_reply["denied"]))
    results.append(check("henry gets the answer with a citation",
                         "120,000" in henry_reply["answer"] and len(henry_reply["citations"]) > 0))

    new_lines = AUDIT_LOG_FILE.read_text(encoding="utf-8").splitlines()[lines_before:]
    records = [json.loads(line) for line in new_lines]
    results.append(check("audit log has one line per question", len(records) == 2))
    results.append(check("audit log records who was denied",
                         [(r["user"], r["denied"]) for r in records] == [("alice", True), ("henry", False)]))
    print(f"\nLast audit record:\n  {new_lines[-1]}")

    print(f"\n{sum(results)}/{len(results)} tests passed")


if __name__ == "__main__":
    main()
