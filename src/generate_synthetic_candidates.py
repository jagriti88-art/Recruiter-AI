"""Create a deterministic local dataset of fictional candidate profiles."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


SKILL_SETS = [
    ["Python", "SQL", "PostgreSQL", "Docker", "AWS"],
    ["Python", "PyTorch", "Transformers", "NLP", "Model Evaluation"],
    ["TypeScript", "React", "Node.js", "REST APIs", "PostgreSQL"],
    ["Java", "Spring Boot", "Kafka", "Kubernetes", "Microservices"],
    ["Python", "Pandas", "Airflow", "dbt", "Data Warehousing"],
    ["Go", "Kubernetes", "Terraform", "AWS", "Observability"],
    ["Python", "scikit-learn", "Feature Engineering", "MLflow", "Statistics"],
    ["JavaScript", "Vue", "CSS", "Accessibility", "Web Performance"],
    ["C#", ".NET", "Azure", "SQL Server", "CI/CD"],
    ["Python", "FastAPI", "Redis", "Elasticsearch", "System Design"],
]
ROLES = [
    "Software Engineer", "Backend Engineer", "Frontend Engineer", "Data Engineer",
    "Machine Learning Engineer", "Platform Engineer", "QA Automation Engineer",
    "Analytics Engineer", "Cloud Engineer", "Applied Scientist",
]
LOCATIONS = ["Toronto, Canada", "Austin, USA", "Dublin, Ireland", "Oslo, Norway", "Wellington, New Zealand", "Remote"]
COMPANIES = ["Northstar Workshop (fictional)", "Juniper Harbor Labs (fictional)", "Copper Kite Systems (fictional)", "Mosaic Orchard Tech (fictional)", "Blue Fern Software (fictional)"]


def build_candidates(count: int = 60) -> list[dict[str, Any]]:
    if count < 50:
        raise ValueError("The synthetic demo dataset must contain at least 50 profiles.")
    candidates = []
    for number in range(1, count + 1):
        role_index = (number - 1) % len(ROLES)
        skills = SKILL_SETS[(number - 1) % len(SKILL_SETS)]
        years = round(1.0 + ((number * 7) % 140) / 10, 1)
        role = ROLES[role_index]
        candidates.append({
            "candidate_id": f"SYN-{number:04d}",
            "profile": {
                "anonymized_name": f"Fictional Candidate {number:03d}",
                "headline": f"{role} | {', '.join(skills[:3])}",
                "summary": (
                    f"Fictional {role.lower()} with {years} years of experience. "
                    f"Has worked on projects involving {', '.join(skills[:4])}. "
                    "Interested in collaborative product engineering and practical, maintainable systems."
                ),
                "location": LOCATIONS[(number - 1) % len(LOCATIONS)],
                "current_title": role,
                "current_company": COMPANIES[(number - 1) % len(COMPANIES)],
                "years_of_experience": years,
            },
            "skills": [{"name": name, "proficiency": ["intermediate", "advanced", "expert"][(number + idx) % 3]} for idx, name in enumerate(skills)],
            "career_history": [{
                "title": role,
                "company": COMPANIES[(number - 1) % len(COMPANIES)],
                "start_date": "2021-01-01",
                "end_date": None,
                "duration_months": max(12, int(years * 12)),
                "is_current": True,
                "description": f"Delivered fictional projects using {', '.join(skills)}.",
            }],
        })
    return candidates


def write_candidates(path: str | Path, count: int = 60) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(build_candidates(count), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/synthetic_candidates.json")
    parser.add_argument("--count", type=int, default=60)
    args = parser.parse_args()
    print(f"Generated {len(build_candidates(args.count))} fictional profiles at {write_candidates(args.out, args.count)}")


if __name__ == "__main__":
    main()
