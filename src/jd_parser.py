"""Compatibility adapter for job requirement extraction."""
from backend.app.engine import extract_skills, experience_requirement


def extract_jd_features(jd_text):
    experience = experience_requirement(jd_text)
    return {"skills": extract_skills(jd_text), "experience": experience}
