"""Tools the agent can call. Each returns plain data so decisions stay auditable."""
from __future__ import annotations

import re

from . import matching, retrieval


def list_skills() -> list[str]:
    return list(matching.load_skills())


def sentences(description: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", description or "") if s.strip()]


def evidence_terms(skill: str) -> list[str]:
    terms = [skill]
    for alias, target in matching.SYNONYMS.items():
        if matching.normalise(target) == matching.normalise(skill):
            terms.append(alias)
    return terms


def retrieve_evidence(description: str, skill: str, expanded: bool = False) -> list[str]:
    """Return JD sentences that mention a skill (or its tag-side synonyms)."""
    terms = evidence_terms(skill)
    if expanded and " " in skill:
        terms += [word for word in re.split(r"[\s/]+", skill.lower()) if len(word) > 3]
    hits = []
    for sentence in sentences(description):
        low = sentence.lower()
        if any(matching._contains(low, term) for term in terms):
            hits.append(sentence)
    return hits[: 5 if expanded else 3]


def judge_tags(description: str, tags: list[str]) -> dict:
    return matching.evaluate(description, tags)


def semantic_evidence(description: str, skill: str, top_k: int = 3) -> list[str]:
    """Vector-search the JD sentences for a skill using TF-IDF cosine similarity."""
    docs = sentences(description)
    if not docs:
        return []
    index = retrieval.build(docs)
    return [hit["text"] for hit in retrieval.search(index, skill, top_k=top_k)]
