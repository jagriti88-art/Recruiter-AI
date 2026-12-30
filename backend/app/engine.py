"""Job-related matching with tenant-local cached vectors and FAISS retrieval."""
import hashlib
import json
import os
import re
from functools import lru_cache
import numpy as np
import faiss
from .config import ENGINE_MODE
from .sensitive import contains_sensitive, remove_sensitive_sentences
from src.embeddings import MODEL_ID, load_embedding_model

SKILLS = sorted(set("""
Python|SQL|PostgreSQL|Docker|AWS|PyTorch|Transformers|NLP|Model Evaluation|TypeScript|React|Node.js|REST APIs|Java|Spring Boot|Kafka|Kubernetes|Microservices|Pandas|Airflow|dbt|Data Warehousing|Go|Terraform|Observability|scikit-learn|Feature Engineering|MLflow|Statistics|JavaScript|Vue|CSS|Accessibility|Web Performance|C#|.NET|Azure|SQL Server|CI/CD|FastAPI|Redis|Elasticsearch|System Design|HTML|C++|R|Spark|GCP|GraphQL|Git|Linux|Rust|Django|Flask|Figma|Selenium|Playwright|Snowflake|BigQuery|Power BI|Tableau|Excel|Salesforce|Communication|Project Management|Product Management|Marketing|Accounting
""".strip().split("|")), key=lambda s: (-len(s), s.lower()))


def contains(text, term):
    return bool(re.search(r"(?<![\w])" + re.escape(term) + r"(?![\w])", text, re.I))


def extract_skills(text):
    return [skill for skill in SKILLS if any(contains(text, term) for term in [skill, *ALIASES.get(skill, [])])]


ALIASES = {"React": ["React.js", "ReactJS"], "PostgreSQL": ["Postgres"],
           "Machine Learning": ["ML"], "NLP": ["Natural Language Processing"]}
SKILLS.append("Machine Learning")


def canonical_skill(value):
    value = value.strip().casefold()
    for skill in SKILLS:
        if value in [s.casefold() for s in [skill, *ALIASES.get(skill, [])]]:
            return skill.casefold()
    return value


DEFAULT_WEIGHTS = {"skills": .40, "experience": .25, "semantic": .25, "qualifications": .10}
SCORING_VERSION = "recruit-v2"


def scoring_weights(settings=None):
    configured = (settings or {}).get("scoring_weights") or json.loads(os.getenv("SCORING_WEIGHTS") or "{}")
    if not isinstance(configured, dict) or set(configured) - set(DEFAULT_WEIGHTS):
        raise ValueError("Invalid scoring weights")
    weights = {**DEFAULT_WEIGHTS, **configured}
    if any(not isinstance(v, (int, float)) or not 0 <= v <= 100 for v in weights.values()) or not sum(weights.values()):
        raise ValueError("Scoring weights must be nonnegative with a positive total")
    return weights


def scoring_version(weights):
    digest = hashlib.sha256(json.dumps(weights, sort_keys=True).encode()).hexdigest()[:8]
    return SCORING_VERSION + "-" + digest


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
    # Use work evidence and controlled skills. Exclude identity and institution fields.
    details = getattr(candidate, "details", None) or {}
    work = details.get("work") or []
    evidence = [w.get("responsibilities", "") for w in work]
    if not evidence:
        evidence = [getattr(candidate, "summary", "")]
    parts = [remove_sensitive_sentences(item) for item in evidence]
    controlled = [s for s in skills if canonical_skill(s) in {canonical_skill(k) for k in SKILLS}]
    text = "\n".join([*(["Skills: " + ", ".join(controlled)] if controlled else []), *parts])
    for field in ("name", "email", "location"):
        value = getattr(candidate, field, "")
        if value:
            text = re.sub(r"(?<!\w)" + re.escape(value) + r"(?!\w)", " ", text, flags=re.I)
    for entry in work:
        if entry.get("company"):
            text = re.sub(re.escape(entry["company"]), " ", text, flags=re.I)
    for value in details.get("education") or []:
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


def rank(db, job, candidates, skills_by_id, settings=None):
    requirements = getattr(job, "requirements", None) or {}
    required = requirements.get("required_skills", extract_skills(job.description))
    preferred = requirements.get("preferred_skills") or []
    required = [s for s in required if not contains_sensitive(s)]
    preferred = [s for s in preferred if not contains_sensitive(s)]
    requirement = experience_requirement(job.description)
    minimum = requirements.get("min_experience")
    if minimum is None and requirement:
        minimum = requirement[0]
    qualifications = [s for s in (requirements.get("qualifications") or []) if not contains_sensitive(s)]
    weights = scoring_weights(settings)
    version = scoring_version(weights)
    vectors = []
    if ENGINE_MODE == "sentence" and candidates:
        pending = []
        eligible = []
        for candidate in candidates:
            text = candidate_text(candidate, skills_by_id[candidate.id])
            if not text.strip():
                continue
            eligible.append(candidate)
            key = hashlib.sha256((MODEL_ID + "\0" + text).encode()).hexdigest()
            if candidate.embedding_key != key or candidate.embedding is None:
                pending.append((candidate, text, key))
        if pending:
            encoded = model().encode([item[1] for item in pending], convert_to_numpy=True, normalize_embeddings=True)
            for (candidate, _, key), embedding in zip(pending, encoded):
                candidate.embedding = np.asarray(embedding, dtype="float32").tolist()
                candidate.embedding_key = key
        semantic = {}
        if eligible:
            matrix = np.asarray([c.embedding for c in eligible], dtype="float32")
            index = faiss.IndexFlatIP(matrix.shape[1])
            index.add(matrix)
            query = vector(remove_sensitive_sentences(job.title + "\n" + job.description) or "Job role")
            scores, positions = index.search(query.reshape(1, -1), len(eligible))
            semantic = {eligible[int(i)].id: max(0.0, min(1.0, float(s))) for s, i in zip(scores[0], positions[0]) if i >= 0}
    else:
        semantic = {}
    results = []
    for candidate in candidates:
        listed = skills_by_id[candidate.id]
        known = {canonical_skill(x) for x in listed if not contains_sensitive(x)}
        matched = [s for s in required if canonical_skill(s) in known]
        missing = [s for s in required if s not in matched]
        preferred_match = [s for s in preferred if canonical_skill(s) in known]
        criteria = {}
        if candidate.id in semantic:
            criteria["semantic"] = {"score": round(semantic[candidate.id], 4), "evidence": "Similarity of role and profile text"}
        if required:
            criteria["skills"] = {"score": len(matched) / len(required) if known else None, "evidence": matched, "missing": missing}
        if preferred:
            criteria["preferred"] = {"score": len(preferred_match) / len(preferred) if known else None,
                                     "evidence": preferred_match, "missing": [s for s in preferred if s not in preferred_match]}
        if minimum is not None:
            years = candidate.experience
            work = (getattr(candidate, "details", None) or {}).get("work") or []
            required_keys = {canonical_skill(s) for s in required}
            excerpts = [w.get("responsibilities", "")[:250] for w in work
                        if required_keys.intersection(canonical_skill(s) for s in extract_skills(w.get("responsibilities", "")))][:3]
            evidence = "Stated experience not provided" if years is None else f"{years:g} years total experience; minimum {minimum:g}"
            evidence += "; verify job relevance"
            if excerpts:
                evidence += ". Work evidence: " + " | ".join(excerpts)
            criteria["experience"] = {"score": None if years is None else min(1.0, years / minimum) if minimum else 1.0,
                                      "evidence": evidence}
        if qualifications:
            details = getattr(candidate, "details", None) or {}
            listed_qualifications = [q for q in (details.get("qualifications") or []) + (details.get("education") or [])
                                     if not contains_sensitive(q)]
            known_qualifications = {s.strip().casefold() for s in listed_qualifications}
            found = [q for q in qualifications if q.strip().casefold() in known_qualifications]
            criteria["qualifications"] = {"score": len(found) / len(qualifications) if listed_qualifications else None,
                                          "evidence": found, "missing": [q for q in qualifications if q not in found]}
        if job.location and job.location.casefold() != "remote":
            criteria["location"] = {"score": None if not candidate.location else float(job.location.casefold() in candidate.location.casefold()),
                                   "evidence": candidate.location or "Not provided"}
        effective = dict(weights)
        if required and preferred:
            effective["skills"], effective["preferred"] = weights["skills"] * .8, weights["skills"] * .2
        elif preferred:
            effective["preferred"] = weights["skills"]
        # Unknown evidence is excluded from the denominator. Location is informational.
        known_criteria = [(effective.get(k, 0), v["score"]) for k, v in criteria.items() if v["score"] is not None]
        weight = sum(w for w, _ in known_criteria)
        score = sum(w * s for w, s in known_criteria) / weight if weight else 0
        results.append({"candidate_id": candidate.id, "score": round(score, 4), "criteria": criteria,
                        "scoring_version": version, "score_available": bool(weight)})
    return sorted(results, key=lambda r: (-r["score"], r["candidate_id"]))
