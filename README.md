# Agentic Skill-Tag Auditor

A **LangGraph agent** with a FastAPI backend and a Next.js/TypeScript UI that audits the skill tags a model attaches to a job description.

Wrong tags send students to roles they cannot do; missed tags hide roles they could do. This project turns a manual 50-JD audit into a repeatable agent run with a full trace.

## How the agent works

```text
plan ──► retrieve ──► critique ──► refine ──► critique ──► finalize
                         │                                    ▲
                         └──────────── no missing ────────────┘
```

| Node | What it does | Tool |
|---|---|---|
| `plan` | Splits the JD's skills into required, nice-to-have and context-only | `asked_skills` |
| `retrieve` | Pulls the JD sentences that mention each skill | `retrieve_evidence` |
| `critique` | Judges every tag, notes unknown / not-asked / missing, decides whether to loop | `judge_tags` |
| `refine` | Re-retrieves evidence for missing required skills with expanded terms | `retrieve_evidence(expanded)` |
| `finalize` | Seals the verdict and the trace | — |

State is a typed `AuditState`; the `trace` field uses an append reducer, so every node contributes its step to one ordered log. The loop is bounded at two critiques.

## API

| Method | Path | Returns |
|---|---|---|
| GET | `/health` | Service status |
| GET | `/skills` | The controlled skill list (54) |
| POST | `/audit` | Runs the agent, saves the run, returns verdict + trace |
| POST | `/rag` | Retrieves evidence for a skill and answers with citations |
| GET | `/audits` | Recent runs |
| GET | `/audits/{id}` | One run with its trace |

## Run it

```bash
# backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# frontend (second terminal)
cd web
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

Docker for the backend:

```bash
docker build -t agentic-skill-auditor .
docker run -p 8000:8000 agentic-skill-auditor
```

## Tests

```bash
pytest -q
```

18 tests: graph routing and refinement, tools, TF-IDF retrieval, hashed-embedding RAG with citations, API round-trip and persistence.

## Example

```bash
curl -s localhost:8000/audit -H 'content-type: application/json' -d '{
  "description": "Required: Python and SQL. Nice to have: Docker.",
  "tags": ["python", "excel"]
}'
```

Then read `verdict.precision`, `verdict.required_recall`, `verdict.missing_required` and the `trace` array.

## Design decisions

- **Deterministic by default.** No LLM key is needed to run or test it; the graph is the agentic skeleton and an LLM node can be dropped into `plan`/`critique` behind an env-configured client.
- **Trace as a first-class output.** Every step is append-only and returned to the UI, so a verdict can be audited.
- **Bounded autonomy.** The refine loop runs at most once more, so the agent cannot spin.
- **Evidence before judgement.** Each skill is retrieved from the JD before a verdict is computed.
- **Vector retrieval, no service required.** `app/retrieval.py` is a small TF-IDF cosine index used by the refine step. It is the seam where a neural embedding model and a vector database such as Qdrant can be swapped in.
- **RAG with citations.** `app/rag.py` embeds JD sentences with deterministic hashed vectors, retrieves the top-k in an in-memory store, and answers extractively with citations; an LLM is used only when `OPENAI_API_KEY` is set. `eval/run_rag_eval.py` measures retrieval hit-rate (6/6 at k=3).

## Limitations

- Understanding is heuristic (cue words, controlled vocabulary), not semantic.
- No neural embeddings or vector database yet; retrieval is TF-IDF cosine (`app/retrieval.py`).
- No auth or rate limiting.
- The Next.js app is shipped as source and has not been built in CI.

## Structure

```text
app/
  agent.py     # LangGraph state graph
  tools.py     # tool functions
  matching.py  # canonicalisation + metrics
  db.py        # SQLite persistence
  main.py      # FastAPI routes
web/           # Next.js + TypeScript UI
tests/         # pytest
data/skills.json
```

## Deploy

**Backend (Render):** the repo ships a `render.yaml` blueprint. In Render: New → Blueprint → connect this GitHub repo → Apply. It builds the Dockerfile, health-checks `/health`, and gives you a public URL.

**Frontend (Vercel):** deploy the `web` directory as a Next.js project, set `NEXT_PUBLIC_API_URL` to the Render URL, then redeploy.

## Author

Tanisha Kumari - [Portfolio](https://tanisha-k-i.github.io/personal-portfolio/) · [GitHub](https://github.com/tanisha-k-i) · [LinkedIn](https://www.linkedin.com/in/tanisha045)
