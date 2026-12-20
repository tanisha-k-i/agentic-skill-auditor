from app import retrieval


def test_search_ranks_relevant_sentence_first():
    docs = [
        "We are a bakery in Pune.",
        "You will use Python and scikit-learn daily.",
        "Lunch is provided."
    ]
    index = retrieval.build(docs)
    hits = retrieval.search(index, "Python machine learning", top_k=3)
    assert hits
    assert "Python" in hits[0]["text"]


def test_search_returns_empty_without_overlap():
    index = retrieval.build(["We are a bakery."])
    assert retrieval.search(index, "Kubernetes") == []


def test_search_scores_are_sorted():
    docs = ["Python Python Python", "Python once", "Nothing here"]
    hits = retrieval.search(retrieval.build(docs), "Python")
    scores = [hit["score"] for hit in hits]
    assert scores == sorted(scores, reverse=True)
    assert hits[0]["text"] == "Python Python Python"
