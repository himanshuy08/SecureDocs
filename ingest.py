"""
ingest.py - Check the documents, split them into chunks and save them in ChromaDB.

Run: python ingest.py
"""

import json
import re
import sys

import chromadb

from config import (
    ALL_GROUPS, CHROMA_DIR, CHUNK_MAX_WORDS, COLLECTION_NAME, DOCUMENTS_DIR, PERMISSIONS_FILE, PUBLIC_GROUP,
)
from llm import check_ollama, embed_documents

ACCESS_MARKER = re.compile(r"<!--\s*access:\s*(.+?)\s*-->")
CANARY_PATTERN = re.compile(r"CANARY-[A-Z]+-\d{4}")


def get_client() -> chromadb.ClientAPI:
    """Open the local ChromaDB database."""
    return chromadb.PersistentClient(
        path=str(CHROMA_DIR),
        settings=chromadb.Settings(anonymized_telemetry=False),  # keep everything on this PC
    )


def get_collection() -> chromadb.Collection:
    """Open the saved collection (used by retrieval.py)."""
    return get_client().get_collection(COLLECTION_NAME)


def read_documents() -> dict[str, tuple[str, list[str]]]:
    """Read every document listed in permissions.json: {name: (markdown, groups)}."""
    permissions = json.loads(PERMISSIONS_FILE.read_text(encoding="utf-8"))
    documents = {}
    for path in sorted(DOCUMENTS_DIR.glob("*.md")):
        if path.name not in permissions:
            print(f"WARNING: Skipping {path.name}: not in permissions.json")  # deny by default
            continue
        documents[path.name] = (path.read_text(encoding="utf-8"), permissions[path.name])
    return documents


def split_sections(markdown: str, doc_groups: list[str]) -> list[dict]:
    """Split a document into "## " sections, each with the groups allowed to see it."""
    sections = []
    marker_groups = None  # set by an access marker, used by the next heading
    for line in markdown.splitlines():
        marker = ACCESS_MARKER.match(line.strip())
        if marker:
            marker_groups = [group.strip() for group in marker.group(1).split(",")]
        elif line.startswith("## "):
            # A marker replaces the doc's groups; no marker = use the doc's groups
            sections.append({"title": line[3:].strip(), "groups": marker_groups or doc_groups, "text": ""})
            marker_groups = None
        elif sections:
            sections[-1]["text"] += line + "\n"
    return sections


def check_document(name: str, markdown: str, doc_groups: list[str], seen_canaries: set) -> list[str]:
    """Find mistakes in one document that could leak or hide content."""
    errors = []
    lines = [line.strip() for line in markdown.splitlines() if line.strip()]
    for line, next_line in zip(lines, lines[1:] + [""]):
        if ACCESS_MARKER.match(line) and not next_line.startswith("## "):
            errors.append(f"{name}: marker '{line}' is not directly above a '## ' heading")

    for section in split_sections(markdown, doc_groups):
        where = f"{name} > {section['title']}"
        groups = section["groups"]
        canaries = CANARY_PATTERN.findall(section["text"])
        if not set(groups) <= set(ALL_GROUPS):
            errors.append(f"{where}: unknown group in {groups}")
        if PUBLIC_GROUP not in doc_groups and not set(groups) <= set(doc_groups):
            errors.append(f"{where}: a marker may only narrow access, never widen it")
        if PUBLIC_GROUP in groups and canaries:
            errors.append(f"{where}: public section must not have a canary code")
        if PUBLIC_GROUP not in groups and len(canaries) != 1:
            errors.append(f"{where}: restricted section needs exactly 1 canary code")
        if seen_canaries & set(canaries):
            errors.append(f"{where}: canary code {canaries} is used twice")
        seen_canaries.update(canaries)
    return errors


def split_long_text(text: str) -> list[str]:
    """Cut text into pieces of at most CHUNK_MAX_WORDS words."""
    words = text.split()
    if len(words) <= CHUNK_MAX_WORDS:
        return [text.strip()]
    return [" ".join(words[i:i + CHUNK_MAX_WORDS]) for i in range(0, len(words), CHUNK_MAX_WORDS)]


def make_chunks(doc_name: str, markdown: str, doc_groups: list[str]) -> list[dict]:
    """Turn one document into chunks, each with an id, text and metadata."""
    doc_title = markdown.splitlines()[0].lstrip("#").strip()  # first line is "# Title"
    chunks = []
    for section in split_sections(markdown, doc_groups):
        for piece in split_long_text(section["text"]):
            metadata = {"doc_name": doc_name, "doc_title": doc_title, "section": section["title"]}
            # One True/False field per group: ChromaDB can't reliably filter lists, but booleans work
            for group in ALL_GROUPS:
                metadata[f"allow_{group}"] = group in section["groups"]

            chunks.append({
                "id": f"{doc_name.removesuffix('.md')}-{len(chunks) + 1}",
                "text": f"{doc_title} > {section['title']}\n{piece}",  # titles help search
                "metadata": metadata,
            })
    return chunks


def save_chunks(chunks: list[dict]) -> None:
    """Embed the chunks and save them in a fresh ChromaDB collection."""
    embeddings = embed_documents([chunk["text"] for chunk in chunks])

    client = get_client()
    # Rebuild from scratch so deleted docs or old permissions never linger
    if COLLECTION_NAME in [collection.name for collection in client.list_collections()]:
        client.delete_collection(COLLECTION_NAME)
    collection = client.create_collection(COLLECTION_NAME, configuration={"hnsw": {"space": "cosine"}})

    collection.add(
        ids=[chunk["id"] for chunk in chunks],
        documents=[chunk["text"] for chunk in chunks],
        embeddings=embeddings,
        metadatas=[chunk["metadata"] for chunk in chunks],
    )
    print(f"Saved {collection.count()} chunks to {CHROMA_DIR}")


def main() -> None:
    """Check the documents, then build the search database."""
    documents = read_documents()
    errors = []
    seen_canaries: set[str] = set()
    for name, (markdown, groups) in documents.items():
        errors += check_document(name, markdown, groups, seen_canaries)
    if errors:
        for error in errors:
            print("ERROR:", error)
        sys.exit("Fix the data errors above before ingesting.")
    print(f"Checked {len(documents)} documents: no errors, {len(seen_canaries)} canary codes")

    if not check_ollama():
        sys.exit(1)
    chunks = []
    for name, (markdown, groups) in documents.items():
        chunks += make_chunks(name, markdown, groups)
    print(f"Split the documents into {len(chunks)} chunks")
    save_chunks(chunks)

    print("\nChunks per group (a user sees all_employees + their own groups):")
    for group in ALL_GROUPS:
        count = sum(1 for chunk in chunks if chunk["metadata"][f"allow_{group}"])
        print(f"  allow_{group:<14} {count}")


if __name__ == "__main__":
    main()
