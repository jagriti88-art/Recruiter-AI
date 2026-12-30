"""Job-related matching with tenant-local cached vectors and FAISS retrieval."""
import hashlib
import re
from functools import lru_cache
import numpy as np
import faiss
from .config import ENGINE_MODE
from src.embeddings import MODEL_ID, load_embedding_model

SKILLS = sorted(set("""
Python|SQL|PostgreSQL|Docker|AWS|PyTorch|Transformers|NLP|Model Evaluation|TypeScript|React|Node.js|REST APIs|Java|Spring Boot|Kafka|Kubernetes|Microservices|Pandas|Airflow|dbt|Data Warehousing|Go|Terraform|Observability|scikit-learn|Feature Engineering|MLflow|Statistics|JavaScript|Vue|CSS|Accessibility|Web Performance|C#|.NET|Azure|SQL Server|CI/CD|FastAPI|Redis|Elasticsearch|System Design|HTML|C++|R|Spark|GCP|GraphQL|Git|Linux|Rust|Django|Flask|Figma|Selenium|Playwright|Snowflake|BigQuery|Power BI|Tableau|Excel|Salesforce|Communication|Project Management|Product Management|Marketing|Accounting
""".strip().split("|")), key=lambda s: (-len(s), s.lower()))


def contains(text, term):
    return bool(re.search(r"(?<![\w])" + re.escape(term) + r"(?![\w])", text, re.I))


def extract_skills(text):
    return [skill for skill in SKILLS if contains(text, skill)]


@lru_cache(maxsize=1)
def model():
    return load_embedding_model()


def vector(text):
    if ENGINE_MODE == "lexical":
        return None
    if ENGINE_MODE != "sentence":
        raise RuntimeError("Unknown MATCH_ENGINE")
    values = np.asarray(model().encode([text], convert_to_numpy=True, normalize_embeddings=True), dtype="float32")[0]
    return values


def candidate_text(candidate, skills):
    # Remove known identity fields before encoding free text.
    text = "\n".join([candidate.headline, candidate.summary, "Skills: " + ", ".join(skills)])
    for field in ("name", "email", "location"):
        value = getattr(candidate, field, "")
        if value:
            text = re.sub(re.escape(value), " ", text, flags=re.I)
    text = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|https?://\S+", " ", text)
    return text


def experience_requirement(text):
    match = re.search(r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)\s*(?:years|yrs)", text, re.I)
    if match:
        return float(match[1]), float(match[2])
    match = re.search(r"(?:at least\s+)?(\d+(?:\.\d+)?)\+?\s*(?:years|yrs)", text, re.I)
    return (float(match[1]), None) if match else None


def rank(db, job, candidates, skills_by_id):
    requested = extract_skills(job.description)
    requirement = experience_requirement(job.description)
    vectors = []
    if ENGINE_MODE == "sentence" and candidates:
        pending = []
        for candidate in candidates:
            text = candidate_text(candidate, skills_by_id[candidate.id])
            key = hashlib.sha256((MODEL_ID + "\0" + text).encode()).hexdigest()
            if candidate.embedding_key != key or candidate.embedding is None:
                pending.append((candidate, text, key))
        if pending:
            encoded = model().encode([item[1] for item in pending], convert_to_numpy=True, normalize_embeddings=True)
            for (candidate, _, key), embedding in zip(pending, encoded):
                candidate.embedding = np.asarray(embedding, dtype="float32").tolist()
                candidate.embedding_key = key
        vectors = [candidate.embedding for candidate in candidates]
        matrix = np.asarray(vectors, dtype="float32")
        index = faiss.IndexFlatIP(matrix.shape[1])
        index.add(matrix)
        query = vector(job.title + "\n" + job.description)
        scores, positions = index.search(query.reshape(1, -1), len(candidates))
        semantic = {candidates[int(i)].id: max(0.0, min(1.0, float(s))) for s, i in zip(scores[0], positions[0]) if i >= 0}
    else:
        semantic = {}
    results = []
    for candidate in candidates:
        listed = skills_by_id[candidate.id]
        matched = [s for s in requested if s.casefold() in {x.casefold() for x in listed}]
        missing = [s for s in requested if s not in matched]
        criteria = {}
        if candidate.id in semantic:
            criteria["semantic"] = {"score": round(semantic[candidate.id], 4), "evidence": "Similarity of role and profile text"}
        if requested:
            criteria["skills"] = {"score": len(matched) / len(requested), "evidence": matched, "missing": missing}
        if requirement:
            low, high = requirement
            years = candidate.experience
            criteria["experience"] = {"score": None if years is None else float(years >= low and (high is None or years <= high)),
                                      "evidence": "Not provided" if years is None else f"{years:g} years"}
        if job.location and job.location.casefold() != "remote":
            criteria["location"] = {"score": None if not candidate.location else float(job.location.casefold() in candidate.location.casefold()),
                                   "evidence": candidate.location or "Not provided"}
        weights = {"semantic": .55, "skills": .30, "experience": .10, "location": .05}
        # Unknown applicable criteria remain in the denominator and are explicitly surfaced.
        weight = sum(weights[k] for k in criteria)
        score = sum(weights[k] * (v["score"] or 0) for k, v in criteria.items()) / weight if weight else 0
        results.append({"candidate_id": candidate.id, "score": round(score, 4), "criteria": criteria})
    return sorted(results, key=lambda r: (-r["score"], r["candidate_id"]))
