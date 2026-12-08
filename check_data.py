"""
check_data.py - Sanity-check the company data before it is ingested.

Checks:
  1. Every document has an entry in permissions.json, and vice versa.
  2. Every group name is a real group (config.ALL_GROUPS).
  3. Every "<!-- access: ... -->" marker sits directly above a "## " heading.
  4. Every restricted section has exactly one canary code; public sections have none.
  5. Every canary code is unique.
  6. Every user is in all_employees and has a hashed password.

Run it after editing anything in data/:
    python check_data.py
"""

import json
import re
import sys
from pathlib import Path

from config import ALL_GROUPS, CHUNK_MAX_WORDS, DOCUMENTS_DIR, PERMISSIONS_FILE, PUBLIC_GROUP, USERS_FILE

ACCESS_MARKER = re.compile(r"^<!--\s*access:\s*(.+?)\s*-->$")
CANARY_PATTERN = re.compile(r"CANARY-[A-Z]+-\d{4}")


def load_json(path: Path) -> dict:
    """Read a JSON file and return its contents."""
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def split_sections(markdown: str, doc_groups: list[str]) -> tuple[list[dict], list[str]]:
    """Split a markdown document into "## " sections.

    A section gets the groups from an access marker directly above its heading,
    or otherwise inherits the document's groups. Returns (sections, problems).
    """
    sections: list[dict] = []
    problems: list[str] = []
    pending_groups = None  # groups from a marker, waiting for its heading

    for line_number, line in enumerate(markdown.splitlines(), start=1):
        stripped = line.strip()
        marker = ACCESS_MARKER.match(stripped)
        if marker:
            pending_groups = [group.strip() for group in marker.group(1).split(",")]
            continue

        if stripped.startswith("## "):
            sections.append({
                "title": stripped[3:].strip(),
                "groups": pending_groups or doc_groups,
                "marked": pending_groups is not None,
                "text": "",
            })
            pending_groups = None
            continue

        # A marker that is not followed by a heading would protect nothing,
        # leaving the text visible to everyone who can see the document.
        if pending_groups is not None and stripped:
            problems.append(f"line {line_number}: access marker is not directly above a '## ' heading")
            pending_groups = None

        if sections:
            sections[-1]["text"] += line + "\n"
        elif stripped and not stripped.startswith("# "):
            problems.append(f"line {line_number}: text before the first '## ' heading")

    if pending_groups is not None:
        problems.append("access marker at the end of the file has no heading below it")
    return sections, problems


def check_section(where: str, section: dict, doc_groups: list[str], seen_canaries: dict) -> tuple[list[str], list[str]]:
    """Check one section's groups and canary codes. Returns (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []
    groups = section["groups"]

    unknown = [group for group in groups if group not in ALL_GROUPS]
    if section["marked"] and unknown:
        errors.append(f"{where}: unknown group(s) in access marker: {unknown}")

    canaries = CANARY_PATTERN.findall(section["text"])
    if PUBLIC_GROUP in groups and canaries:
        errors.append(f"{where}: public section must not contain a canary code")
    if PUBLIC_GROUP not in groups and len(canaries) != 1:
        errors.append(f"{where}: restricted section needs exactly 1 canary code, found {len(canaries)}")
    for code in canaries:
        if code in seen_canaries:
            errors.append(f"{where}: canary {code} is also used in {seen_canaries[code]}")
        seen_canaries[code] = where

    # A marker REPLACES the document's groups. It is meant to narrow access, but
    # it could accidentally WIDEN it (e.g. a finance-only doc with a section
    # marked "hr"). That is not always wrong, so it is a warning, not an error.
    extra_groups = set(groups) - set(doc_groups)
    if PUBLIC_GROUP not in doc_groups and extra_groups:
        warnings.append(f"{where}: visible to {sorted(extra_groups)}, who cannot see the rest of the document")

    word_count = len(section["text"].split())
    if word_count > CHUNK_MAX_WORDS:
        warnings.append(f"{where}: {word_count} words, will be split into smaller chunks")
    return errors, warnings


def check_documents(permissions: dict) -> tuple[list[str], list[str]]:
    """Check every document against permissions.json and print a summary table."""
    errors: list[str] = []
    warnings: list[str] = []
    seen_canaries: dict[str, str] = {}
    doc_names = sorted(path.name for path in DOCUMENTS_DIR.glob("*.md"))
    total_sections = 0
    total_restricted = 0

    for name in permissions:
        if name not in doc_names:
            errors.append(f"permissions.json lists '{name}', but that file does not exist")

    print(f"{'DOCUMENT':<30} {'DOC GROUPS':<16} {'SECTIONS':>8} {'RESTRICTED':>10}")
    print("-" * 67)
    for name in doc_names:
        if name not in permissions:
            # Deny by default: a document without a permission entry is skipped
            # by ingestion, so forgetting an entry can never make it public.
            errors.append(f"{name}: missing from permissions.json (ingestion will skip it)")
            continue

        doc_groups = permissions[name]
        unknown = [group for group in doc_groups if group not in ALL_GROUPS]
        if unknown:
            errors.append(f"{name}: unknown group(s) in permissions.json: {unknown}")

        text = (DOCUMENTS_DIR / name).read_text(encoding="utf-8")
        sections, problems = split_sections(text, doc_groups)
        errors.extend(f"{name}: {problem}" for problem in problems)
        if not sections:
            errors.append(f"{name}: no '## ' sections found")

        for section in sections:
            section_errors, section_warnings = check_section(
                f"{name} > {section['title']}", section, doc_groups, seen_canaries
            )
            errors.extend(section_errors)
            warnings.extend(section_warnings)

        restricted = sum(1 for section in sections if PUBLIC_GROUP not in section["groups"])
        total_sections += len(sections)
        total_restricted += restricted
        print(f"{name:<30} {','.join(doc_groups):<16} {len(sections):>8} {restricted:>10}")

    print("-" * 67)
    print(f"{len(doc_names)} documents, {total_sections} sections, "
          f"{total_restricted} restricted sections, {len(seen_canaries)} canary codes")
    return errors, warnings


def check_users() -> list[str]:
    """Check users.json: it exists, groups are valid, and passwords are hashed."""
    if not USERS_FILE.exists():
        return [f"{USERS_FILE.name} not found. Run: python create_users.py"]

    errors: list[str] = []
    users = load_json(USERS_FILE)
    print(f"\nUsers ({len(users)}):")
    for username, user in users.items():
        print(f"  {username:<10} {', '.join(user['groups'])}")
        unknown = [group for group in user["groups"] if group not in ALL_GROUPS]
        if unknown:
            errors.append(f"user '{username}': unknown group(s) {unknown}")
        if PUBLIC_GROUP not in user["groups"]:
            errors.append(f"user '{username}': must be in the '{PUBLIC_GROUP}' group")
        if not user.get("password_hash", "").startswith("pbkdf2_sha256$"):
            errors.append(f"user '{username}': password is not hashed")
    return errors


def main() -> None:
    """Run all checks, print a report, and exit with code 1 if anything is wrong."""
    print(f"Checking data in {DOCUMENTS_DIR.parent}\n")
    errors, warnings = check_documents(load_json(PERMISSIONS_FILE))
    errors.extend(check_users())

    print()
    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR:   {error}")

    if errors:
        print(f"\nFAILED: {len(errors)} error(s). Fix them before running ingestion.")
        sys.exit(1)
    print("\nOK: all data checks passed.")


if __name__ == "__main__":
    main()
