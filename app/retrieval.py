"""A dependency-free TF-IDF vector index.

Retrieval is vector search (cosine similarity over TF-IDF vectors) without an external
service. The `build`/`search` pair is the seam where a neural embedding model and a
vector database such as Qdrant can be swapped in.
"""
from __future__ import annotations

import math
import re
from collections import Counter

_TOKEN = re.compile(r"[a-z0-9+#.]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall((text or "").lower())


def build(documents: list[str]) -> dict:
    """Index documents as normalised TF-IDF vectors."""
    tokenised = [tokenize(doc) for doc in documents]
    document_frequency: Counter = Counter()
    for doc in tokenised:
        document_frequency.update(set(doc))
    total = len(tokenised)
    idf = {term: math.log((1 + total) / (1 + count)) + 1 for term, count in document_frequency.items()}

    vectors = []
    for doc in tokenised:
        counts = Counter(doc)
        vector = {term: (1 + math.log(count)) * idf.get(term, 1.0) for term, count in counts.items()}
        norm = math.sqrt(sum(value * value for value in vector.values())) or 1.0
        vectors.append({term: value / norm for term, value in vector.items()})

    return {"idf": idf, "vectors": vectors, "documents": documents}


def search(index: dict, query: str, top_k: int = 3) -> list[dict]:
    """Return the documents most similar to the query, with cosine scores."""
    counts = Counter(tokenize(query))
    if not counts:
        return []
    idf = index["idf"]
    vector = {term: (1 + math.log(count)) * idf.get(term, 1.0) for term, count in counts.items()}
    norm = math.sqrt(sum(value * value for value in vector.values())) or 1.0
    vector = {term: value / norm for term, value in vector.items()}

    scored = []
    for doc_vector, document in zip(index["vectors"], index["documents"]):
        score = sum(weight * doc_vector.get(term, 0.0) for term, weight in vector.items())
        if score > 0:
            scored.append((score, document))

    scored.sort(key=lambda item: (-item[0], item[1]))
    return [{"score": round(score, 4), "text": text} for score, text in scored[:top_k]]
