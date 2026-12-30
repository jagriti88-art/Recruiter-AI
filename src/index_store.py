"""Safe, reproducible FAISS and NumPy artifact generation (no pickle files)."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import faiss
import numpy as np

from src.embeddings import MODEL_ID, candidate_to_text


def _dataset_hash(candidates: list[dict[str, Any]]) -> str:
    serialized = json.dumps(candidates, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(serialized).hexdigest()


def ensure_index(candidates: list[dict[str, Any]], model, model_name: str = MODEL_ID,
                 artifact_dir: str | Path = "models", force: bool = False):
    directory = Path(artifact_dir)
    directory.mkdir(parents=True, exist_ok=True)
    index_path = directory / "candidate_index.faiss"
    embedding_path = directory / "candidate_embeddings.npy"
    metadata_path = directory / "candidate_index.json"
    fingerprint = _dataset_hash(candidates)

    if not force and all(path.is_file() for path in (index_path, embedding_path, metadata_path)):
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            embeddings = np.load(embedding_path, allow_pickle=False)
            if (metadata.get("dataset_sha256") == fingerprint and metadata.get("model_name") == model_name
                    and embeddings.ndim == 2 and embeddings.shape[0] == len(candidates)):
                return faiss.read_index(str(index_path)), embeddings.astype("float32", copy=False)
        except (OSError, ValueError, RuntimeError, json.JSONDecodeError):
            pass

    texts = [candidate_to_text(candidate) for candidate in candidates]
    embeddings = np.asarray(model.encode(texts, convert_to_numpy=True, normalize_embeddings=True), dtype="float32")
    if embeddings.ndim != 2 or embeddings.shape[0] != len(candidates):
        raise ValueError("Embedding model returned an invalid matrix shape.")
    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    temp_index = index_path.with_suffix(".faiss.tmp")
    temp_embeddings = embedding_path.with_suffix(".npy.tmp")
    temp_metadata = metadata_path.with_suffix(".json.tmp")
    faiss.write_index(index, str(temp_index))
    with temp_embeddings.open("wb") as target:
        np.save(target, embeddings, allow_pickle=False)
    temp_metadata.write_text(json.dumps({"model_name": model_name, "dataset_sha256": fingerprint}, indent=2) + "\n", encoding="utf-8")
    os.replace(temp_index, index_path)
    os.replace(temp_embeddings, embedding_path)
    os.replace(temp_metadata, metadata_path)
    return index, embeddings
