"use client";

import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type Verdict = {
  tag_count: number;
  correct: string[];
  wrong_not_asked: string[];
  unknown_tags: string[];
  required: string[];
  nice_to_have: string[];
  missing_required: string[];
  precision: number | null;
  required_recall: number | null;
};

type TraceEntry = Record<string, unknown> & { step: string };

type AuditRecord = {
  id: number;
  description: string;
  tags: string[];
  verdict: Verdict;
  trace: TraceEntry[];
  iterations: number;
  created_at: string;
};

const EXAMPLE = `Required: Python and SQL. You will use scikit-learn daily.
Nice to have: Docker and Kubernetes.`;

export default function Home() {
  const [description, setDescription] = useState(EXAMPLE);
  const [tags, setTags] = useState("python, excel, kubernetes");
  const [record, setRecord] = useState<AuditRecord | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function runAudit() {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API}/audit`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          description,
          tags: tags
            .split(",")
            .map((tag) => tag.trim())
            .filter(Boolean)
        })
      });
      if (!response.ok) throw new Error(`API returned ${response.status}`);
      setRecord((await response.json()) as AuditRecord);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  const verdict = record?.verdict;

  return (
    <main>
      <header className="hero">
        <p className="eyebrow">LangGraph · FastAPI · Next.js</p>
        <h1>Agentic Skill-Tag Auditor</h1>
        <p className="lead">
          Paste a job description and the tags a model produced. The agent plans, pulls evidence from the
          description, critiques its own verdict, and refines once before answering.
        </p>
      </header>

      <section className="panel">
        <label htmlFor="jd">Job description</label>
        <textarea id="jd" rows={7} value={description} onChange={(event) => setDescription(event.target.value)} />
        <label htmlFor="tags">Model tags (comma separated)</label>
        <input id="tags" value={tags} onChange={(event) => setTags(event.target.value)} />
        <button onClick={runAudit} disabled={loading || !description.trim()}>
          {loading ? "Agent running…" : "Run audit"}
        </button>
        {error && <p className="error">{error}</p>}
      </section>

      {verdict && record && (
        <>
          <section className="metrics">
            <article>
              <strong>{verdict.precision === null ? "–" : `${Math.round(verdict.precision * 100)}%`}</strong>
              <span>tag precision</span>
            </article>
            <article>
              <strong>{verdict.required_recall === null ? "–" : `${Math.round(verdict.required_recall * 100)}%`}</strong>
              <span>required recall</span>
            </article>
            <article>
              <strong>{record.iterations}</strong>
              <span>agent iterations</span>
            </article>
            <article>
              <strong>{verdict.missing_required.length}</strong>
              <span>missing required</span>
            </article>
          </section>

          <section className="panel">
            <h2>Verdict</h2>
            <div className="groups">
              <Group title="Correct" items={verdict.correct} tone="good" />
              <Group title="Wrong (not asked)" items={verdict.wrong_not_asked} tone="bad" />
              <Group title="Not in skill list" items={verdict.unknown_tags} tone="bad" />
              <Group title="Missing required" items={verdict.missing_required} tone="warn" />
            </div>
          </section>

          <section className="panel">
            <h2>Agent trace</h2>
            <ol className="timeline">
              {record.trace.map((entry, index) => (
                <li key={index}>
                  <span className="step">{entry.step}</span>
                  <code>{JSON.stringify(entry)}</code>
                </li>
              ))}
            </ol>
          </section>
        </>
      )}
    </main>
  );
}

function Group({ title, items, tone }: { title: string; items: string[]; tone: "good" | "bad" | "warn" }) {
  return (
    <div className={`group ${tone}`}>
      <h3>{title}</h3>
      {items.length === 0 ? (
        <p className="muted">none</p>
      ) : (
        items.map((item) => (
          <span key={item} className="pill">
            {item}
          </span>
        ))
      )}
    </div>
  );
}
