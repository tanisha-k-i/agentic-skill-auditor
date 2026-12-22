"""Request and response models."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class AuditRequest(BaseModel):
    description: str = Field(min_length=1, description="Job description text")
    tags: list[str] = Field(default_factory=list, description="Skill tags produced by the model")


class RagRequest(BaseModel):
    description: str = Field(min_length=1, description="Job description text")
    skill: str = Field(min_length=1, description="Skill to look for evidence of")


class AuditRecord(BaseModel):
    id: int
    description: str
    tags: list[str]
    verdict: dict[str, Any]
    trace: list[dict[str, Any]]
    iterations: int
    created_at: str
