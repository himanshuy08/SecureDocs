"""audit.py - Write one JSON line per question to logs/audit.jsonl."""

import json
import threading
from datetime import datetime, timezone

from config import AUDIT_LOG_FILE

lock = threading.Lock()  # two requests at once must not mix their lines


def log_question(user: str, groups: list[str], question: str, chunk_ids: list[str], answer: str, denied: bool) -> None:
    """Append one audit record."""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user": user,
        "groups": groups,
        "question": question,
        "chunk_ids": chunk_ids,
        "answer": answer,
        "denied": denied,
    }
    AUDIT_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with lock:
        with open(AUDIT_LOG_FILE, "a", encoding="utf-8") as file:
            file.write(json.dumps(record) + "\n")
