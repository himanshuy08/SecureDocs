"""
api.py - The web API: POST /login and POST /ask.

Run:  python api.py
Docs: http://127.0.0.1:8000/docs
"""

import os

import uvicorn
from fastapi import Body, Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from audit import log_question
from auth import authenticate, create_token, load_users, read_token
from config import API_HOST, API_PORT, MAX_QUESTION_CHARS
from grounding_graph import answer_question
from llm import check_ollama
from retrieval import get_reranker

app = FastAPI(title="SecureDocs API")
bearer = HTTPBearer()  # reads the "Authorization: Bearer <token>" header


def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> dict:
    """Turn the request's token into a user. Groups come from users.json, never the token."""
    username = read_token(credentials.credentials)
    user = load_users().get(username) if username else None
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token. Please log in again.")
    return {"username": username, "groups": user["groups"]}


def cited_sources(result: dict) -> list[str]:
    """List the sources the answer actually cites, e.g. 'Leave Policy > Annual Leave'."""
    labels = [f"{chunk['doc_title']} > {chunk['section']}" for chunk in result["chunks"]]
    return [label for label in labels if f"[{label}]" in result["answer"]]


@app.get("/health")
def health() -> dict:
    """Simple check that the API is running."""
    return {"status": "ok"}


@app.post("/login")
def login(username: str = Body(), password: str = Body()) -> dict:
    """Check the username and password; return a token and the user's groups."""
    user = authenticate(username, password)
    if user is None:
        print(f"Failed login for '{username}'")
        raise HTTPException(status_code=401, detail="Wrong username or password")
    return {"token": create_token(username), "username": username,
            "full_name": user["full_name"], "groups": user["groups"]}


@app.post("/ask")
def ask(
    question: str = Body(embed=True, min_length=1, max_length=MAX_QUESTION_CHARS),
    user: dict = Depends(current_user),
) -> dict:
    """Answer a question using only documents the user may see, and log it."""
    print(f"{user['username']} asks: {question}")
    try:
        result = answer_question(question, user["groups"])
    except ConnectionError:
        raise HTTPException(status_code=503, detail="Ollama is not running. Start it and try again.")

    log_question(user["username"], user["groups"], question,
                 [chunk["id"] for chunk in result["chunks"]], result["answer"], result["denied"])
    return {"answer": result["answer"], "citations": cited_sources(result),
            "denied": result["denied"], "grounded": result["grounded"]}


if __name__ == "__main__":
    if "SECUREDOCS_JWT_SECRET" not in os.environ:
        print("WARNING: using the demo JWT secret. Set SECUREDOCS_JWT_SECRET for real use.")
    check_ollama()
    get_reranker()  # load now so the first question is fast
    uvicorn.run(app, host=API_HOST, port=API_PORT)
