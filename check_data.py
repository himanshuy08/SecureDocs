"""
check_data.py - Check documents, permissions, canaries and users for mistakes.

Run: python check_data.py
"""

import json
import re
import sys

from config import ALL_GROUPS, DOCUMENTS_DIR, PERMISSIONS_FILE, PUBLIC_GROUP, USERS_FILE
from ingest import ACCESS_MARKER, split_sections

CANARY_PATTERN = re.compile(r"CANARY-[A-Z]+-\d{4}")


def check_markers(name: str, markdown: str) -> list[str]:
    """Every access marker must sit directly above a "## " heading."""
    errors = []
    lines = [line.strip() for line in markdown.splitlines() if line.strip()]  # skip blank lines
    for i, line in enumerate(lines):
        if ACCESS_MARKER.match(line):
            next_line = lines[i + 1] if i + 1 < len(lines) else ""
            if not next_line.startswith("## "):
                errors.append(f"{name}: marker '{line}' is not directly above a '## ' heading")
    return errors


def check_document(name: str, markdown: str, doc_groups: list[str], seen_canaries: dict) -> list[str]:
    """Check one document's groups and canary codes."""
    errors = check_markers(name, markdown)
    for section in split_sections(markdown, doc_groups):
        where = f"{name} > {section['title']}"
        groups = section["groups"]
        canaries = CANARY_PATTERN.findall(section["text"])

        if not set(groups) <= set(ALL_GROUPS):
            errors.append(f"{where}: unknown group in {groups}")
        # Markers may only narrow access, never widen it
        if PUBLIC_GROUP not in doc_groups and not set(groups) <= set(doc_groups):
            errors.append(f"{where}: marker gives access to groups that can't see the rest of the doc")
        if PUBLIC_GROUP in groups and canaries:
            errors.append(f"{where}: public section must not contain a canary code")
        if PUBLIC_GROUP not in groups and len(canaries) != 1:
            errors.append(f"{where}: restricted section needs exactly 1 canary code, found {len(canaries)}")

        for code in canaries:
            if code in seen_canaries:
                errors.append(f"{where}: canary {code} is also used in {seen_canaries[code]}")
            seen_canaries[code] = where
    return errors


def check_all_documents() -> list[str]:
    """Check every document against permissions.json."""
    permissions = json.loads(PERMISSIONS_FILE.read_text(encoding="utf-8"))
    doc_names = sorted(path.name for path in DOCUMENTS_DIR.glob("*.md"))
    errors = [f"permissions.json lists '{name}', but the file is missing" for name in permissions if name not in doc_names]
    seen_canaries: dict[str, str] = {}

    for name in doc_names:
        if name not in permissions:
            errors.append(f"{name}: not in permissions.json (ingestion will skip it)")
            continue
        markdown = (DOCUMENTS_DIR / name).read_text(encoding="utf-8")
        errors += check_document(name, markdown, permissions[name], seen_canaries)
        print(f"  {name:<30} {', '.join(permissions[name])}")

    print(f"  {len(doc_names)} documents, {len(seen_canaries)} canary codes")
    return errors


def check_users() -> list[str]:
    """Check users.json: valid groups, everyone in all_employees, hashed passwords."""
    if not USERS_FILE.exists():
        return ["users.json not found. Run: python create_users.py"]

    errors = []
    users = json.loads(USERS_FILE.read_text(encoding="utf-8"))
    for username, user in users.items():
        print(f"  {username:<10} {', '.join(user['groups'])}")
        if not set(user["groups"]) <= set(ALL_GROUPS):
            errors.append(f"user '{username}': unknown group in {user['groups']}")
        if PUBLIC_GROUP not in user["groups"]:
            errors.append(f"user '{username}': must be in '{PUBLIC_GROUP}'")
        if not user["password_hash"].startswith("pbkdf2_sha256$"):
            errors.append(f"user '{username}': password is not hashed")
    return errors


def main() -> None:
    """Run all checks. Exit with code 1 if anything is wrong."""
    print("Documents:")
    errors = check_all_documents()
    print("\nUsers:")
    errors += check_users()

    for error in errors:
        print("ERROR:", error)
    if errors:
        print(f"\nFAILED: {len(errors)} error(s). Fix them before running ingest.py.")
        sys.exit(1)
    print("\nOK: all data checks passed.")


if __name__ == "__main__":
    main()
