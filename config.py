"""
config.py - All SecureDocs settings in one place.

Every other file imports its settings from here, so you never have to hunt
through the code to change a model name, a path or a threshold.
Settings for later phases are already listed so you can see the whole picture.
"""

import os
from pathlib import Path

# =============================================================================
# Paths
# =============================================================================
# Build paths from this file's location, so the scripts work no matter which
# folder you start them from.
PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
DOCUMENTS_DIR = DATA_DIR / "documents"
USERS_FILE = DATA_DIR / "users.json"
PERMISSIONS_FILE = DATA_DIR / "permissions.json"
CHROMA_DIR = PROJECT_DIR / "chroma_db"  # created by ingest.py
AUDIT_LOG_FILE = PROJECT_DIR / "logs" / "audit.jsonl"
EVAL_DIR = PROJECT_DIR / "eval"

# =============================================================================
# Groups
# =============================================================================
# Every user is in "all_employees". The other groups unlock restricted content.
ALL_GROUPS = ["all_employees", "hr", "finance", "managers"]
PUBLIC_GROUP = "all_employees"

# =============================================================================
# Ollama models (Phase 2)
# =============================================================================
OLLAMA_HOST = "http://localhost:11434"
LLM_MODEL = "qwen3:4b"
EMBED_MODEL = "nomic-embed-text"
NUM_CTX = 4096  # context window in tokens; small enough for a 4 GB GPU
LLM_TEMPERATURE = 0.1  # low temperature = more factual, less creative answers
EMBED_BATCH_SIZE = 8  # embed a few chunks at a time to keep memory use low

# nomic-embed-text was trained with these task prefixes. Documents and
# questions need DIFFERENT prefixes, otherwise search quality drops.
DOCUMENT_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "

# =============================================================================
# Chunking (Phase 2)
# =============================================================================
# One chunk per "## " section. Sections are never merged, because each one can
# have different permissions. Only sections longer than this are split, so that
# 4 chunks + prompt + answer still fit in the 4096-token context window.
CHUNK_MAX_WORDS = 350
COLLECTION_NAME = "securedocs"

# =============================================================================
# Retrieval (Phase 3)
# =============================================================================
VECTOR_CANDIDATES = 10  # chunks taken from vector (meaning-based) search
BM25_CANDIDATES = 10  # chunks taken from keyword (BM25) search
RRF_K = 60  # standard constant for reciprocal rank fusion
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
RERANKER_DEVICE = "cpu"  # keep the 4 GB GPU free for the LLM
TOP_K = 4  # number of chunks sent to the LLM

# =============================================================================
# Grounding and restricted check (Phase 4)
# =============================================================================
# Reranker scores below this mean "not relevant". Tuned in Phase 4.
RELEVANCE_THRESHOLD = 0.0
MAX_GROUNDING_RETRIES = 1
NO_ANSWER_MESSAGE = "I don't have enough information to answer that."
RESTRICTED_MESSAGE = "This information is restricted for your role."

# =============================================================================
# Auth and API (Phase 5)
# =============================================================================
# 600,000 rounds is the OWASP recommendation for PBKDF2-SHA256. More rounds make
# each guess slower for an attacker who steals users.json.
PASSWORD_HASH_ITERATIONS = 600_000

# Read the secret from an environment variable so a real secret never lands in
# git. The fallback value is ONLY for local demos.
JWT_SECRET = os.environ.get("SECUREDOCS_JWT_SECRET", "local-demo-secret-change-me-before-sharing")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = 60
API_HOST = "127.0.0.1"
API_PORT = 8000
API_URL = f"http://{API_HOST}:{API_PORT}"

# =============================================================================
# Evaluation (Phase 7)
# =============================================================================
EVAL_HIT_K = 5  # Hit@5 and MRR are measured on the top 5 retrieved chunks
