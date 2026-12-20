from app import agent, matching

SKILLS = matching.load_skills()
FIRST = "Python" if "Python" in SKILLS else SKILLS[0]
SECOND = "Machine Learning" if "Machine Learning" in SKILLS else next(s for s in SKILLS if s != FIRST)


def test_run_returns_verdict_and_trace():
    result = agent.run_audit(f"You must know {FIRST}.", [FIRST])
    assert set(result["verdict"]) >= {"precision", "required_recall", "missing_required"}
    steps = [entry["step"] for entry in result["trace"]]
    assert steps[0] == "plan"
    assert "retrieve" in steps
    assert "critique" in steps
    assert steps[-1] == "finalize"


def test_refines_when_required_skill_is_missing():
    result = agent.run_audit(f"You must know {FIRST} and {SECOND}.", [FIRST])
    steps = [entry["step"] for entry in result["trace"]]
    assert SECOND in result["verdict"]["missing_required"]
    assert "refine" in steps
    assert result["iterations"] >= 2


def test_no_refine_when_all_required_covered():
    result = agent.run_audit(f"You must know {FIRST}.", [FIRST])
    steps = [entry["step"] for entry in result["trace"]]
    assert "refine" not in steps
