"""Verify a running local Compose stack with a temporary synthetic workspace."""
import json
import secrets
import uuid
import httpx


def main():
    name = "Verification " + str(uuid.uuid4())
    with httpx.Client(base_url="http://localhost:8080/api", timeout=240) as client:
        response = client.post("/auth/register", json={
            "name": "Synthetic verifier", "organization": name,
            "email": str(uuid.uuid4()) + "@example.test", "password": secrets.token_urlsafe(32)})
        response.raise_for_status()
        client.headers["Authorization"] = "Bearer " + response.json()["token"]
        try:
            def request(method, path, **kwargs):
                r = client.request(method, path, **kwargs)
                r.raise_for_status()
                return r
            job = request("POST", "/jobs", json={"title": "Backend", "description": "Python and SQL development",
                "requirements": {"required_skills": ["Python", "SQL"], "min_experience": 2}}).json()["id"]
            content = b"Synthetic Person\nsynthetic@example.test\nPython SQL\n3 years of professional experience"
            preview = request("POST", "/resumes/preview", files={"file": ("synthetic.txt", content)}).json()
            candidate = request("POST", "/resumes", files={"file": ("synthetic.txt", content)},
                                data={"profile": json.dumps(preview["candidate"])}).json()["id"]
            request("POST", "/candidates", json={"name": "Second Synthetic", "skills": ["SQL"]})
            app = request("POST", "/applications", json={"job_id": job, "candidate_id": candidate}).json()["id"]
            request("PUT", "/applications/" + app, json={"stage": "shortlisted", "tags": ["verification"]})
            request("POST", "/candidates/" + candidate + "/notes", json={"body": "Synthetic verification note"})
            matches = request("POST", "/jobs/" + job + "/match").json()
            assert len(matches) == 2
            request("POST", "/jobs/" + job + "/comparisons", json={"candidate_ids": [m["candidate_id"] for m in matches]})
            assert "Synthetic Person" in request("GET", "/reports/shortlist.csv").text
            assert request("GET", "/insights").json()["shortlisted"] == 1
            print("Live proxy, registration, upload, pipeline, notes, matching, comparison and CSV passed.")
        finally:
            cleanup = client.request("DELETE", "/workspace", json={"confirmation": name})
            cleanup.raise_for_status()
            print("Temporary verification workspace removed.")


if __name__ == "__main__":
    main()

