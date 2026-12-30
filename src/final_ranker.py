"""Lazy, explainable candidate matching for the local Streamlit demo."""

from __future__ import annotations

import re
from typing import Any

from src.candidate_data import DEFAULT_DATA_PATH, load_candidates
from src.embeddings import MODEL_ID, load_embedding_model
from src.index_store import ensure_index


def _skill_terms(candidates: list[dict[str, Any]]) -> list[str]:
    terms = {skill.get("name", "").strip() for candidate in candidates
             for skill in candidate.get("skills", []) if isinstance(skill, dict) and skill.get("name", "").strip()}
    return sorted(terms, key=lambda term: (-len(term), term.casefold()))


def _requested_experience(jd_text: str) -> tuple[float, float] | None:
    patterns = [r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)\s*(?:years|yrs)",
                r"at least\s+(\d+(?:\.\d+)?)\s*(?:years|yrs)"]
    match = re.search(patterns[0], jd_text, flags=re.IGNORECASE)
    if match:
        return float(match.group(1)), float(match.group(2))
    match = re.search(patterns[1], jd_text, flags=re.IGNORECASE)
    if match:
        return float(match.group(1)), float("inf")
    return None


class CandidateRanker:
    def __init__(self, candidates: list[dict[str, Any]], model, index):
        self.candidates = candidates
        self.model = model
        self.index = index
        self.skills = _skill_terms(candidates)

    def rank(self, jd_text: str, top_k: int = 10) -> list[dict[str, Any]]:
        if not isinstance(jd_text, str) or not jd_text.strip():
            raise ValueError("Enter a job description before searching.")
        if not isinstance(top_k, int) or top_k < 1:
            raise ValueError("top_k must be a positive integer.")
        query = self.model.encode([jd_text.strip()], convert_to_numpy=True, normalize_embeddings=True)
        # Retrieve the full small demo pool, then apply transparent criterion scoring.
        _, indices = self.index.search(query.astype("float32"), len(self.candidates))
        requested = [term for term in self.skills
                     if re.search(r"(?<![\w])" + re.escape(term) + r"(?![\w])", jd_text, flags=re.IGNORECASE)]
        experience_range = _requested_experience(jd_text)
        results = []
        for raw_index in indices[0]:
            candidate = self.candidates[int(raw_index)]
            profile = candidate.get("profile") or {}
            candidate_skills = {item.get("name", "").casefold() for item in candidate.get("skills", []) if isinstance(item, dict)}
            matched = [term for term in requested if term.casefold() in candidate_skills]
            skill_score = len(matched) / len(requested) if requested else None
            semantic_score = float(query[0] @ self._embedding_at(int(raw_index)))
            experience = profile.get("years_of_experience")
            experience_match = None
            if experience_range is not None and isinstance(experience, (int, float)):
                experience_match = float(experience_range[0] <= experience <= experience_range[1])
            # Report the semantic score when JD criteria are absent. Otherwise combine only
            # the explicit criteria that were actually recognized in the JD.
            if skill_score is None and experience_match is None:
                final_score = semantic_score
            else:
                components = [(semantic_score, 0.75)]
                if skill_score is not None:
                    components.append((skill_score, 0.20))
                if experience_match is not None:
                    components.append((experience_match, 0.05))
                weight = sum(item[1] for item in components)
                final_score = sum(score * part for score, part in components) / weight
            result = {
                "candidate_id": candidate["candidate_id"],
                "name": profile.get("anonymized_name", candidate["candidate_id"]),
                "headline": profile.get("headline", "Candidate profile"),
                "current_title": profile.get("current_title", "Not provided"),
                "company": profile.get("current_company", "Not provided"),
                "experience": experience,
                "location": profile.get("location", "Not provided"),
                "skills": [item.get("name", "") for item in candidate.get("skills", []) if isinstance(item, dict) and item.get("name")],
                "semantic": round(semantic_score, 4),
                "rule": round(skill_score, 4) if skill_score is not None else None,
                "matched_skills": matched,
                "requested_skills": requested,
                "experience_match": experience_match,
                "final": round(float(final_score), 4),
            }
            result["reason"] = explain_match(result)
            results.append(result)
        results.sort(key=lambda row: (-row["final"], row["candidate_id"]))
        return results[:min(top_k, len(results))]

    def _embedding_at(self, position: int):
        # FAISS is the source of retrieval order. This helper computes cosine against the
        # cached normalized matrix attached by the service factory.
        return self.embeddings[position]


def explain_match(candidate: dict[str, Any]) -> str:
    parts = [f"Semantic similarity: {candidate['semantic']:.2f}."]
    if candidate.get("requested_skills"):
        if candidate.get("matched_skills"):
            parts.append("Matched listed skills: " + ", ".join(candidate["matched_skills"]) + ".")
        else:
            parts.append("No requested skills recognized from this profile's listed skills.")
    if candidate.get("experience_match") is not None:
        parts.append("Experience falls within the stated range." if candidate["experience_match"] else "Experience falls outside the stated range.")
    return " ".join(parts) + " Review the profile and source information before making any decision."


def create_ranker(data_path=DEFAULT_DATA_PATH, artifact_dir="models", force_rebuild=False, model=None):
    candidates = load_candidates(data_path)
    model = model or load_embedding_model()
    index, embeddings = ensure_index(candidates, model, MODEL_ID, artifact_dir, force_rebuild)
    ranker = CandidateRanker(candidates, model, index)
    ranker.embeddings = embeddings
    return ranker


_default_ranker = None


def rank_candidates(jd_text: str, top_k: int = 10):
    """Backward-compatible entry point; initializes model and artifacts on first call."""
    global _default_ranker
    if _default_ranker is None:
        _default_ranker = create_ranker()
    return _default_ranker.rank(jd_text, top_k)
