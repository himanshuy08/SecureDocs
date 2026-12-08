"""
llm.py - All Ollama calls: chat, JSON chat and embeddings.

Test: python llm.py
"""

import json

import ollama
from tqdm import tqdm

from config import (
    DOCUMENT_PREFIX, EMBED_BATCH_SIZE, EMBED_MODEL, LLM_MODEL, LLM_TEMPERATURE,
    NUM_CTX, OLLAMA_HOST, OLLAMA_TIMEOUT_SECONDS, QUERY_PREFIX,
)

client = ollama.Client(host=OLLAMA_HOST, timeout=OLLAMA_TIMEOUT_SECONDS)


def check_ollama() -> bool:
    """Return True if Ollama is running and both models are downloaded."""
    try:
        installed = [model.model for model in client.list().models]
    except ConnectionError:
        print("ERROR: Ollama is not running. Start the Ollama app and try again.")
        return False

    for model in (LLM_MODEL, EMBED_MODEL):
        if not any(name.startswith(model) for name in installed):
            print(f"ERROR: Model '{model}' is missing. Run: ollama pull {model}")
            return False
    return True


def call_llm(prompt: str, json_mode: bool = False) -> str:
    """Send a prompt to the LLM and return its answer."""
    response = client.chat(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        think=False,  # turn off qwen3's slow "thinking" mode
        format="json" if json_mode else None,
        options={"num_ctx": NUM_CTX, "temperature": LLM_TEMPERATURE},
    )
    answer = response.message.content
    # Some qwen3 builds still "think"; keep only the text after the last </think>
    return answer.split("</think>")[-1].strip()


def call_llm_json(prompt: str) -> dict | None:
    """Ask the LLM for a JSON object. Returns None if the reply isn't valid JSON."""
    answer = call_llm(prompt, json_mode=True)
    try:
        result = json.loads(answer)
    except json.JSONDecodeError:
        result = None

    if not isinstance(result, dict):
        print(f"WARNING: LLM did not return a JSON object: {answer[:200]}")
        return None
    return result


def embed_documents(texts: list[str]) -> list[list[float]]:
    """Embed document chunks in small batches, with a progress bar."""
    embeddings = []
    for start in tqdm(range(0, len(texts), EMBED_BATCH_SIZE), desc="Embedding"):
        batch = [DOCUMENT_PREFIX + text for text in texts[start:start + EMBED_BATCH_SIZE]]
        embeddings += client.embed(model=EMBED_MODEL, input=batch).embeddings
    return embeddings


def embed_query(question: str) -> list[float]:
    """Embed one question."""
    return client.embed(model=EMBED_MODEL, input=[QUERY_PREFIX + question]).embeddings[0]


if __name__ == "__main__":
    # Quick self-test
    if check_ollama():
        print("Answer:", call_llm("In one sentence, what is a vector database?"))
        print("JSON:", call_llm_json('Is the sky blue? Reply as JSON: {"is_blue": true or false}'))
        print("Embedding size:", len(embed_query("How many vacation days do I get?")))
