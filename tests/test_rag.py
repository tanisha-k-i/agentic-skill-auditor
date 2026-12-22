from app import rag


def test_embedding_is_normalised_and_deterministic():
    vector = rag.embed("python sql python")
    assert abs(sum(value * value for value in vector) - 1.0) < 1e-6
    assert rag.embed("python sql") == rag.embed("python sql")


def test_vector_store_ranks_relevant_sentence_first():
    store = rag.InMemoryVectorStore()
    store.add(["We are a bakery in Pune.", "You will use Python and scikit-learn daily.", "Lunch is provided."])
    hits = store.search("Python machine learning", k=3)
    assert hits
    assert "Python" in hits[0]["text"]


def test_answer_returns_citations():
    result = rag.answer("You must know Python. We offer lunch.", "Python")
    assert result["mode"] == "extractive"
    assert result["citations"]
    assert "Python" in result["answer"]


def test_hit_rate_counts_relevant_retrieval():
    cases = [
        {"id": "a", "description": "You must know Python.", "skill": "Python", "relevant": "Python"},
        {"id": "b", "description": "We are a bakery.", "skill": "Python", "relevant": "Python"},
    ]
    report = rag.retrieval_hit_rate(cases, k=3)
    assert report["hit_rate"] == 0.5
    assert report["failures"] == ["b"]
