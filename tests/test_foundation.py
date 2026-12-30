import json

import numpy as np
import pytest

from src.candidate_data import load_candidates
from src.final_ranker import CandidateRanker
from src.generate_synthetic_candidates import build_candidates, write_candidates
from src.index_store import ensure_index


class FakeModel:
    def encode(self, texts, convert_to_numpy=True, normalize_embeddings=True):
        vectors = []
        for text in texts:
            # Stable two dimensional vectors from role words for deterministic tests.
            value = text.casefold()
            vector = np.array([1.0, 0.0] if "python" in value else [0.0, 1.0], dtype=np.float32)
            if normalize_embeddings:
                vector /= np.linalg.norm(vector)
            vectors.append(vector)
        return np.vstack(vectors)


def test_generator_produces_at_least_50_fictional_profiles(tmp_path):
    path = write_candidates(tmp_path / "candidates.json", 50)
    candidates = load_candidates(path)
    assert len(candidates) == 50
    assert all(item["profile"]["anonymized_name"].startswith("Fictional Candidate") for item in candidates)
    assert len({item["candidate_id"] for item in candidates}) == 50


def test_loader_normalizes_missing_optional_fields(tmp_path):
    path = tmp_path / "partial.json"
    path.write_text(json.dumps([{"candidate_id": "SYN-X", "profile": {}}]), encoding="utf-8")
    candidate = load_candidates(path)[0]
    assert candidate["skills"] == []
    assert candidate["career_history"] == []
    assert candidate["profile"]["years_of_experience"] is None


def test_embedding_generation_and_index_reuse(tmp_path):
    candidates = build_candidates(50)
    model = FakeModel()
    index, embeddings = ensure_index(candidates, model, model_name="fake-model", artifact_dir=tmp_path)
    assert index.ntotal == 50
    assert embeddings.shape == (50, 2)
    reused_index, reused_embeddings = ensure_index(candidates, None, model_name="fake-model", artifact_dir=tmp_path)
    assert reused_index.ntotal == 50
    np.testing.assert_array_equal(embeddings, reused_embeddings)


def test_ranking_is_deterministic_and_tolerates_missing_fields():
    candidates = [
        {"candidate_id": "SYN-B", "profile": {}, "skills": []},
        {"candidate_id": "SYN-A", "profile": {"years_of_experience": 5}, "skills": [{"name": "Python"}]},
    ]
    model = FakeModel()
    index, embeddings = ensure_index(candidates, model, model_name="fake-model", artifact_dir="models/test-artifacts", force=True)
    ranker = CandidateRanker(candidates, model, index)
    ranker.embeddings = embeddings
    results = ranker.rank("Python engineer, 3-7 years", top_k=10)
    assert [row["candidate_id"] for row in results] == ["SYN-A", "SYN-B"]
    assert results[0]["matched_skills"] == ["Python"]
    assert "Experience falls within" in results[0]["reason"]
    assert results[1]["experience"] is None
    assert "not provided" in results[1]["reason"].lower() or "Semantic similarity" in results[1]["reason"]


def test_empty_query_is_rejected():
    candidates = build_candidates(50)
    model = FakeModel()
    index, embeddings = ensure_index(candidates, model, model_name="fake-model", artifact_dir="models/test-artifacts-2", force=True)
    ranker = CandidateRanker(candidates, model, index)
    ranker.embeddings = embeddings
    with pytest.raises(ValueError, match="job description"):
        ranker.rank("  ")
