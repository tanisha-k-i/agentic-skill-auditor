"""A small LangGraph agent that plans, uses tools, critiques its own verdict and refines once."""
from operator import add
from typing import Annotated, Any, Dict, List, TypedDict

from langgraph.graph import END, StateGraph

from . import matching, tools


class AuditState(TypedDict, total=False):
    description: str
    tags: List[str]
    skills: List[str]
    required: List[str]
    nice_to_have: List[str]
    evidence: Dict[str, List[str]]
    notes: List[str]
    iterations: int
    needs_more: bool
    verdict: Dict[str, Any]
    trace: Annotated[List[Dict[str, Any]], add]


def plan_node(state: AuditState) -> dict:
    asked = matching.asked_skills(state["description"], tuple(state["skills"]))
    return {
        "required": asked["required"],
        "nice_to_have": asked["nice_to_have"],
        "iterations": 0,
        "trace": [{"step": "plan", "required": asked["required"], "nice_to_have": asked["nice_to_have"]}],
    }


def retrieve_node(state: AuditState) -> dict:
    evidence = {}
    for skill in state.get("required", []) + state.get("nice_to_have", []):
        evidence[skill] = tools.retrieve_evidence(state["description"], skill)
    return {
        "evidence": evidence,
        "trace": [
            {
                "step": "retrieve",
                "skills": list(evidence),
                "sentences": sum(len(v) for v in evidence.values()),
            }
        ],
    }


def critique_node(state: AuditState) -> dict:
    verdict = matching.evaluate(state["description"], state["tags"], tuple(state["skills"]))
    notes = []
    if verdict["unknown_tags"]:
        notes.append("unknown tags: " + ", ".join(verdict["unknown_tags"]))
    if verdict["wrong_not_asked"]:
        notes.append("in list but not asked: " + ", ".join(verdict["wrong_not_asked"]))
    if verdict["missing_required"]:
        notes.append("missing required: " + ", ".join(verdict["missing_required"]))
    iterations = state.get("iterations", 0) + 1
    needs_more = bool(verdict["missing_required"]) and iterations < 2
    return {
        "verdict": verdict,
        "notes": notes,
        "iterations": iterations,
        "needs_more": needs_more,
        "trace": [
            {
                "step": "critique",
                "iteration": iterations,
                "precision": verdict["precision"],
                "required_recall": verdict["required_recall"],
                "issues": len(notes),
                "needs_more": needs_more,
            }
        ],
    }


def refine_node(state: AuditState) -> dict:
    expanded = {}
    vector_hits = 0
    for skill in state["verdict"]["missing_required"]:
        keyword_hits = tools.retrieve_evidence(state["description"], skill, expanded=True)
        semantic_hits = tools.semantic_evidence(state["description"], skill)
        vector_hits += len(semantic_hits)
        expanded[skill] = list(dict.fromkeys(keyword_hits + semantic_hits))
    evidence = dict(state.get("evidence", {}))
    evidence.update(expanded)
    return {
        "evidence": evidence,
        "trace": [
            {
                "step": "refine",
                "expanded": list(expanded),
                "sentences": sum(len(v) for v in expanded.values()),
                "vector_hits": vector_hits,
            }
        ],
    }


def finalize_node(state: AuditState) -> dict:
    verdict = state["verdict"]
    return {
        "trace": [
            {
                "step": "finalize",
                "precision": verdict.get("precision"),
                "required_recall": verdict.get("required_recall"),
            }
        ]
    }


def _route_after_critique(state: AuditState) -> str:
    return "refine" if state.get("needs_more") else "finalize"


def build_graph():
    builder = StateGraph(AuditState)
    builder.add_node("plan", plan_node)
    builder.add_node("retrieve", retrieve_node)
    builder.add_node("critique", critique_node)
    builder.add_node("refine", refine_node)
    builder.add_node("finalize", finalize_node)
    builder.set_entry_point("plan")
    builder.add_edge("plan", "retrieve")
    builder.add_edge("retrieve", "critique")
    builder.add_conditional_edges(
        "critique", _route_after_critique, {"refine": "refine", "finalize": "finalize"}
    )
    builder.add_edge("refine", "critique")
    builder.add_edge("finalize", END)
    return builder.compile()


GRAPH = build_graph()


def run_audit(description: str, tags: list[str]) -> dict:
    state = {
        "description": description,
        "tags": tags,
        "skills": list(matching.load_skills()),
        "trace": [],
    }
    result = GRAPH.invoke(state)
    return {
        "verdict": result["verdict"],
        "trace": result["trace"],
        "iterations": result["iterations"],
    }
