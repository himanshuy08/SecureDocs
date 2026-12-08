"""config.py - All settings for SecureDocs in one place."""

import os
from pathlib import Path

# --- Paths ---
PROJECT_DIR = Path(__file__).resolve().parent  # works from any folder
DATA_DIR = PROJECT_DIR / "data"
DOCUMENTS_DIR = DATA_DIR / "documents"
USERS_FILE = DATA_DIR / "users.json"
PERMISSIONS_FILE = DATA_DIR / "permissions.json"
CHROMA_DIR = PROJECT_DIR / "chroma_db"
AUDIT_LOG_FILE = PROJECT_DIR / "logs" / "audit.jsonl"
EVAL_DIR = PROJECT_DIR / "eval"

# --- Groups ---
ALL_GROUPS = ["all_employees", "hr", "finance", "managers"]
PUBLIC_GROUP = "all_employees"  # every user is in this group

# --- Ollama models (Phase 2) ---
OLLAMA_HOST = "http://localhost:11434"
OLLAMA_TIMEOUT_SECONDS = 180  # first call is slow while the model loads
LLM_MODEL = "qwen3:4b-instruct-2507-q4_K_M"  # no-thinking build: much faster
EMBED_MODEL = "nomic-embed-text"
NUM_CTX = 4096  # small context to fit a 4 GB GPU
LLM_TEMPERATURE = 0.1  # low = more factual answers
EMBED_BATCH_SIZE = 8  # small batches save memory
DOCUMENT_PREFIX = "search_document: "  # nomic-embed-text needs these prefixes
QUERY_PREFIX = "search_query: "

# --- Chunking (Phase 2) ---
CHUNK_MAX_WORDS = 350  # only longer sections get split
COLLECTION_NAME = "securedocs"

# --- Retrieval (Phase 3) ---
VECTOR_CANDIDATES = 10
BM25_CANDIDATES = 10
RRF_K = 60  # standard value for rank fusion
RERANK_CANDIDATES = 10  # best merged chunks that the reranker re-scores
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
RERANKER_DEVICE = "cpu"  # keep the GPU free for the LLM
TOP_K = 4  # chunks sent to the LLM

# --- Grounding (Phase 4) ---
RELEVANCE_THRESHOLD = 3.0  # reranker score; picked from 24 test questions
MAX_GROUNDING_RETRIES = 1
NO_ANSWER_MESSAGE = "I don't have enough information to answer that."
RESTRICTED_MESSAGE = "This information is restricted for your role."

# --- Auth and API (Phase 5) ---
PASSWORD_HASH_ITERATIONS = 600_000  # OWASP recommendation
JWT_SECRET = os.environ.get("SECUREDOCS_JWT_SECRET", "local-demo-secret-change-me-before-sharing")  # fallback is for demos only
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = 60
API_HOST = "127.0.0.1"
API_PORT = 8000
API_URL = f"http://{API_HOST}:{API_PORT}"
MAX_QUESTION_CHARS = 500  # long questions could overflow the LLM context

# --- Evaluation (Phase 7) ---
EVAL_HIT_K = 5  # for Hit@5 and MRR
