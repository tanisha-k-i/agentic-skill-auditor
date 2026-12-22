import json
from pathlib import Path

from app import rag

cases = json.loads((Path(__file__).parent / "rag_cases.json").read_text())
report = rag.retrieval_hit_rate(cases, k=3)
print(json.dumps(report, indent=2))
