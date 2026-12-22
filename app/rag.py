"""Retrieval-augmented evidence lookup with citations.

The retriever uses deterministic hashed embeddings in an in-memory vector store, so the
pipeline runs with no external service. An LLM generation step is used only when an API
key is configured; otherwise the answer is extractive and cites the retrieved sentences.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import urllib.request

from . import tools

DIM = 256
_TOKEN = re.compile(r"[a-z0-9+#.]+")


def embed(text: str) -> list[float]:
    """Hashed bag-of-words embedding, L2 normalised and deterministic across runs."""
    vector = [0.0] * DIM
    for raw in _TOKEN.findall((text or "").lower()):
        token = raw.strip(".")
        if not token:
            continue
        bucket = int(hashlib.md5(token.encode()).hexdigest(), 16) % DIM
        vector[bucket] += 1.0
    norm = math.sqrt(sum(value * value for value in vector))
    return [value / norm for value in vector] if norm else vector


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class InMemoryVectorStore:
    """Tiny cosine-similarity store. Swap for Qdrant/Chroma behind the same two methods."""

    def __init__(self) -> None:
        self.items: list[tuple[str, list[float]]] = []

    def add(self, texts: list[str]) -> None:
        for text in texts:
            self.items.append((text, embed(text)))

    def search(self, query: str, k: int = 3) -> list[dict]:
        q = embed(query)
        scored = [
            {"text": text, "score": round(cosine(q, vector), 4)}
            for text, vector in self.items
        ]
        scored = [hit for hit in scored if hit["score"] > 0]
        scored.sort(key=lambda hit: (-hit["score"], hit["text"]))
        return scored[:k]


def _llm_answer(prompt: str) -> str | None:
    """Optional generation step. Returns None when no API key is configured."""
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        return None
    payload = json.dumps({
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
    }).encode()
    request = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["choices"][0]["message"]["content"]


def answer(description: str, skill: str, k: int = 3) -> dict:
    """Retrieve evidence for a skill and answer with citations."""
    sentences = tools.sentences(description)
    store = InMemoryVectorStore()
    store.add(sentences)
    citations = store.search(skill, k=k)
    if citations:
        extractive = " ".join(citation["text"] for citation in citations)
    else:
        extractive = f"No evidence for {skill} in the description."

    prompt = (
        f"Using only these job-description sentences, answer whether {skill} is required.\n"
        f"Sentences:\n" + "\n".join(f"- {c['text']}" for c in citations) +
        "\nAnswer in one sentence and cite the sentence you used."
    )
    generated = _llm_answer(prompt)
    return {
        "mode": "generated" if generated else "extractive",
        "skill": skill,
        "answer": generated or extractive,
        "citations": citations,
    }


def retrieval_hit_rate(cases: list[dict], k: int = 3) -> dict:
    """Fraction of cases whose relevant sentence appears in the top-k retrieved."""
    hits = 0
    failures = []
    for case in cases:
        store = InMemoryVectorStore()
        store.add(tools.sentences(case["description"]))
        found = any(case["relevant"].lower() in hit["text"].lower() for hit in store.search(case["skill"], k=k))
        if found:
            hits += 1
        else:
            failures.append(case["id"])
    return {
        "k": k,
        "cases": len(cases),
        "hits": hits,
        "hit_rate": round(hits / len(cases), 4) if cases else None,
        "failures": failures,
    }
