"""Candidate data loading and validation for the local demo."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DEFAULT_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "synthetic_candidates.json"


def validate_candidate(candidate: Any, position: int = 0) -> dict[str, Any]:
    if not isinstance(candidate, dict):
        raise ValueError(f"Candidate at position {position} must be an object.")
    candidate_id = candidate.get("candidate_id")
    profile = candidate.get("profile")
    if not isinstance(candidate_id, str) or not candidate_id.strip():
        raise ValueError(f"Candidate at position {position} is missing candidate_id.")
    if not isinstance(profile, dict):
        raise ValueError(f"Candidate {candidate_id} is missing a profile object.")

    # Normalize optional and inconsistent fields into safe, predictable shapes.
    normalized = dict(candidate)
    normalized_profile = dict(profile)
    normalized_profile.setdefault("anonymized_name", candidate_id)
    normalized_profile.setdefault("headline", "Candidate profile")
    normalized_profile.setdefault("summary", "")
    normalized_profile.setdefault("location", "Not provided")
    normalized_profile.setdefault("current_title", "Not provided")
    normalized_profile.setdefault("current_company", "Not provided")
    normalized_profile.setdefault("years_of_experience", None)
    normalized["profile"] = normalized_profile
    normalized["skills"] = candidate.get("skills") if isinstance(candidate.get("skills"), list) else []
    normalized["career_history"] = candidate.get("career_history") if isinstance(candidate.get("career_history"), list) else []
    return normalized


def load_candidates(path: str | Path = DEFAULT_DATA_PATH) -> list[dict[str, Any]]:
    data_path = Path(path)
    with data_path.open("r", encoding="utf-8") as source:
        records = json.load(source)
    if not isinstance(records, list) or not records:
        raise ValueError(f"Candidate file must contain a non-empty JSON array: {data_path}")
    candidates = [validate_candidate(record, position) for position, record in enumerate(records)]
    ids = [record["candidate_id"] for record in candidates]
    if len(ids) != len(set(ids)):
        raise ValueError("Candidate IDs must be unique.")
    return candidates
