"""Agentic Skill-Tag Auditor API."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from . import agent, db, matching, rag, schemas


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(
    title="Agentic Skill-Tag Auditor",
    version="1.0.0",
    description=(
        "A LangGraph agent that plans, retrieves JD evidence, critiques skill tags and refines "
        "once before returning a verdict with a full trace."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "*").split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/skills", response_model=list[str])
def skills() -> list[str]:
    return list(matching.load_skills())


@app.post("/audit", response_model=schemas.AuditRecord, status_code=201)
def audit(payload: schemas.AuditRequest) -> dict:
    run = agent.run_audit(payload.description, payload.tags)
    return db.create_audit(payload.description, payload.tags, run)


@app.post("/rag")
def rag_answer(payload: schemas.RagRequest) -> dict:
    return rag.answer(payload.description, payload.skill)


@app.get("/audits", response_model=list[schemas.AuditRecord])
def list_audits(limit: int = Query(20, ge=1, le=100)) -> list[dict]:
    return db.list_audits(limit)


@app.get("/audits/{audit_id}", response_model=schemas.AuditRecord)
def get_audit(audit_id: int) -> dict:
    record = db.get_audit(audit_id)
    if not record:
        raise HTTPException(status_code=404, detail="Audit not found")
    return record
