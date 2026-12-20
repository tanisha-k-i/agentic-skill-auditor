from app import tools


def test_list_skills_is_not_empty():
    assert len(tools.list_skills()) == 54


def test_retrieve_evidence_finds_mention():
    hits = tools.retrieve_evidence("You will use Python daily. We offer lunch.", "Python")
    assert any("Python" in hit for hit in hits)
    assert all("lunch" not in hit for hit in hits)


def test_retrieve_evidence_returns_empty_for_unmentioned_skill():
    assert tools.retrieve_evidence("We are a bakery.", "Kubernetes") == []


def test_expanded_retrieval_widens_terms():
    narrow = tools.retrieve_evidence("Experience with machine systems is useful.", "Machine Learning")
    expanded = tools.retrieve_evidence("Experience with machine systems is useful.", "Machine Learning", expanded=True)
    assert len(expanded) >= len(narrow)
