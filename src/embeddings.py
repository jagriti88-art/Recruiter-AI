"""Embedding model loading and candidate text preparation."""

from __future__ import annotations

import os
from typing import Any

MODEL_NAME = os.getenv("PROMPTLY_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
DEFAULT_REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
MODEL_REVISION = os.getenv("PROMPTLY_EMBEDDING_REVISION") or (DEFAULT_REVISION if MODEL_NAME == "sentence-transformers/all-MiniLM-L6-v2" else "")
MODEL_ID = MODEL_NAME + "@" + (MODEL_REVISION or "default")


def candidate_to_text(candidate: dict[str, Any]) -> str:
    profile = candidate.get("profile") or {}
    skills = candidate.get("skills") or []
    history = candidate.get("career_history") or []
    skill_names = [skill.get("name", "") for skill in skills if isinstance(skill, dict) and skill.get("name")]
    jobs = [
        " ".join(str(job.get(key, "")) for key in ("title", "description"))
        for job in history if isinstance(job, dict)
    ]
    fields = [
        profile.get("headline", ""), profile.get("current_title", ""),
        profile.get("summary", ""), "Skills: " + ", ".join(skill_names),
        "Career history: " + " ".join(jobs),
    ]
    return "\n".join(str(value) for value in fields if value)


def load_embedding_model():
    # Import only when needed so data utilities and tests have no model side effects.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME, revision=MODEL_REVISION or None)
