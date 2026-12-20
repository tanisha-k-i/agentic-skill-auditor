"""Skill-tag matching: canonicalise model tags and judge them against a job description."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "skills.json"

# Tag-side synonyms only. Descriptions are expected to use the canonical names.
SYNONYMS = {
    "excel": "Microsoft Excel",
    "node": "Node.js",
    "nodejs": "Node.js",
    "js": "JavaScript",
    "postgres": "PostgreSQL",
    "ml": "Machine Learning",
    "api": "REST APIs",
    "apis": "REST APIs",
    "rest api": "REST APIs",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "tf": "TensorFlow",
    "powerbi": "Power BI",
    "power-bi": "Power BI",
    "financial modeling": "Financial Modelling",
    "social media": "Social Media Marketing",
}

_NICE = re.compile(r"\b(a plus|nice to have|bonus|good to have|preferred|ideally)\b", re.I)
_REQUIRED = re.compile(
    r"\b(required|must|knows|comfortable|proficien|strong|familiar|experience with|you will use|hands-on)\b",
    re.I,
)


def normalise(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip().lower())


@lru_cache(maxsize=1)
def load_skills() -> tuple[str, ...]:
    return tuple(json.loads(DATA_PATH.read_text()))


def canonicalise(tag: str, skills: tuple[str, ...]) -> str | None:
    """Map a raw tag to a skill in the controlled list, or None."""
    key = normalise(tag)
    for skill in skills:
        if normalise(skill) == key:
            return skill
    target = SYNONYMS.get(key)
    if target:
        for skill in skills:
            if normalise(skill) == normalise(target):
                return skill
    return None


def _contains(text: str, term: str) -> bool:
    pattern = r"(?<![a-z0-9])" + re.escape(term.lower()) + r"(?![a-z0-9])"
    return re.search(pattern, text) is not None


def _skill_hits(sentence: str, skills: tuple[str, ...]) -> set[str]:
    low = sentence.lower()
    hits = {skill for skill in skills if _contains(low, skill)}
    for alias, target in SYNONYMS.items():
        if _contains(low, alias):
            hits.update(skill for skill in skills if normalise(skill) == normalise(target))
    return hits


def asked_skills(description: str, skills: tuple[str, ...]) -> dict[str, list[str]]:
    """Split mentioned skills into required, nice-to-have and context-only mentions."""
    required: set[str] = set()
    nice: set[str] = set()
    mentioned: set[str] = set()

    for sentence in re.split(r"(?<=[.!?])\s+|\n+", description or ""):
        hits = _skill_hits(sentence, skills)
        if not hits:
            continue
        if _NICE.search(sentence):
            nice.update(hits)
        elif _REQUIRED.search(sentence):
            required.update(hits)
        else:
            mentioned.update(hits)

    nice -= required
    mentioned -= required | nice
    return {
        "required": sorted(required),
        "nice_to_have": sorted(nice),
        "mentioned": sorted(mentioned),
    }


def evaluate(description: str, tags: list[str], skills: tuple[str, ...] | None = None) -> dict:
    """Judge every tag and report precision plus required-skill recall."""
    skills = skills or load_skills()
    asked = asked_skills(description, skills)
    asked_all = set(asked["required"]) | set(asked["nice_to_have"])

    canonical: list[str] = []
    unknown: list[str] = []
    for tag in tags:
        match = canonicalise(tag, skills)
        if match:
            if match not in canonical:
                canonical.append(match)
        else:
            unknown.append(tag)

    correct = [tag for tag in canonical if tag in asked_all]
    wrong_in_list = [tag for tag in canonical if tag not in asked_all]
    covered = set(correct) & set(asked["required"])
    missing = [skill for skill in asked["required"] if skill not in covered]

    total = len(canonical) + len(unknown)
    precision = len(correct) / total if total else None
    recall = len(covered) / len(asked["required"]) if asked["required"] else None

    return {
        "tag_count": len(tags),
        "correct": correct,
        "wrong_not_asked": wrong_in_list,
        "unknown_tags": unknown,
        "required": asked["required"],
        "nice_to_have": asked["nice_to_have"],
        "missing_required": missing,
        "precision": round(precision, 4) if precision is not None else None,
        "required_recall": round(recall, 4) if recall is not None else None,
    }
