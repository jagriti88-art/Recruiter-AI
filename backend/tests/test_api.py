import json
import secrets
from io import BytesIO
from types import SimpleNamespace
import numpy as np
import pytest
from docx import Document
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from backend.app.db import Base, get_db
from backend.app.main import app
from backend.app import engine as matching

PASSWORD = secrets.token_urlsafe(24)


@pytest.fixture
def client(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    @event.listens_for(engine, "connect")
    def foreign_keys(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    def override():
        with sessions() as db:
            yield db
    app.dependency_overrides[get_db] = override
    monkeypatch.setattr(matching, "ENGINE_MODE", "lexical")
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    engine.dispose()


def register(client, email="owner@example.test"):
    r = client.post("/auth/register", json={"email": email, "password": PASSWORD, "name": "Test Owner", "organization": "Test Workspace"})
    assert r.status_code == 201, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_auth_tenant_isolation_and_roles(client):
    a = register(client)
    b = register(client, "other@example.test")
    assert client.get("/jobs").status_code == 401
    assert client.post("/auth/login", json={"email": "owner@example.test", "password": PASSWORD}).status_code == 200
    assert client.post("/auth/login", json={"email": "owner@example.test", "password": secrets.token_urlsafe(24)}).status_code == 401
    job = client.post("/jobs", headers=a, json={"title": "Engineer", "description": "Python and SQL, 3 years experience"}).json()
    candidate = client.post("/candidates", headers=a, json={"name": "Fictional Person", "skills": ["Python"]}).json()
    assert client.get("/jobs", headers=b).json() == []
    assert client.get("/candidates/" + candidate["id"], headers=b).status_code == 404
    assert client.post("/jobs/" + job["id"] + "/match", headers=b).status_code == 404
    assert client.post("/shortlists", headers=b, json={"job_id": job["id"], "candidate_id": candidate["id"]}).status_code == 404
    member = client.post("/members", headers=a, json={"email": "viewer@example.test", "password": PASSWORD, "name": "Viewer", "role": "viewer"})
    assert member.status_code == 201
    token = client.post("/auth/login", json={"email": "viewer@example.test", "password": PASSWORD}).json()["token"]
    viewer = {"Authorization": "Bearer " + token}
    assert client.get("/jobs", headers=viewer).status_code == 200
    assert client.post("/jobs", headers=viewer, json={"title": "x", "description": "long enough text"}).status_code == 403
    assert client.post("/members", headers=viewer, json={"email": "x@example.test", "password": PASSWORD, "name": "x"}).status_code == 403


def test_password_change_revokes_old_token(client):
    auth = register(client)
    result = client.post("/account/password", headers=auth, json={
        "current_password": PASSWORD, "new_password": secrets.token_urlsafe(24)})
    assert result.status_code == 200
    assert client.get("/account", headers=auth).status_code == 401
    new_auth = {"Authorization": "Bearer " + result.json()["token"]}
    assert client.get("/account", headers=new_auth).status_code == 200


def test_docx_preview_review_and_matching(client):
    auth = register(client)
    doc = Document()
    for line in ["Fictional Person", "person@example.test", "Python SQL Docker", "5 years of professional experience"]:
        doc.add_paragraph(line)
    buf = BytesIO()
    doc.save(buf)
    content = buf.getvalue()
    preview = client.post("/resumes/preview", headers=auth, files={"file": ("resume.docx", content)})
    assert preview.status_code == 200, preview.text
    data = preview.json()
    assert "Python" in data["candidate"]["skills"]
    assert data["candidate"]["experience"] == 5
    data["candidate"]["name"] = "Reviewed Person"
    upload = client.post("/resumes", headers=auth, files={"file": ("resume.docx", content)},
                         data={"profile": json.dumps(data["candidate"])})
    assert upload.status_code == 201, upload.text
    cid = upload.json()["id"]
    assert upload.json()["name"] == "Reviewed Person"
    other = client.post("/candidates", headers=auth, json={"name": "Other", "skills": ["Java"]}).json()["id"]
    job = client.post("/jobs", headers=auth, json={"title": "Backend", "description": "Python SQL Docker, 3-7 years experience", "location": "Toronto"}).json()["id"]
    result = client.post("/jobs/" + job + "/match", headers=auth)
    assert result.status_code == 200, result.text
    assert result.json()[0]["candidate_id"] == cid
    assert result.json()[0]["criteria"]["skills"]["score"] == 1
    assert result.json()[0]["criteria"]["location"]["score"] is None
    assert client.post("/shortlists", headers=auth, json={"job_id": job, "candidate_id": cid}).status_code == 201
    comparison = client.get(f"/jobs/{job}/compare", headers=auth, params={"candidates": cid + "," + other})
    assert comparison.status_code == 200
    assert comparison.json()[0]["match"]["score"] > comparison.json()[1]["match"]["score"]
    assert client.get("/analytics", headers=auth).json()["shortlists"] == 1
    assert client.post("/search", headers=auth, json={"query": "Python SQL"}).status_code == 200
    assert client.delete("/candidates/" + cid, headers=auth).status_code == 204
    assert client.get("/shortlists", headers=auth).json() == []


def test_reject_invalid_upload(client):
    auth = register(client)
    assert client.post("/resumes/preview", headers=auth, files={"file": ("bad.pdf", b"not a pdf")}).status_code == 422
    assert client.post("/resumes/preview", headers=auth, files={"file": ("big.docx", b"x" * (5*1024*1024+1))}).status_code == 400
    assert client.post("/resumes/preview", headers=auth, files={"file": ("bad.exe", b"abc")}).status_code == 422
    assert client.post("/resumes/preview", headers=auth, files={"file": ("big.pdf", b"x" * (7*1024*1024))}).status_code == 413


def test_pdf_preview(client):
    from pypdf import PdfWriter
    from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 50 700 Td (Fictional Person - Python SQL) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    buf = BytesIO()
    writer.write(buf)
    result = client.post("/resumes/preview", headers=register(client), files={"file": ("resume.pdf", buf.getvalue())})
    assert result.status_code == 200, result.text
    assert "Python" in result.json()["candidate"]["skills"]


def test_synthetic_demo(client):
    auth = register(client)
    seeded = client.post("/demo/seed", headers=auth)
    assert seeded.status_code == 201
    assert len(client.get("/candidates", headers=auth).json()) == 60
    assert client.post("/demo/seed", headers=auth).status_code == 409
    matches = client.post("/jobs/" + seeded.json()["job_id"] + "/match", headers=auth)
    assert matches.status_code == 200
    assert len(matches.json()) == 60


def test_faiss_cache_and_missing_evidence(monkeypatch):
    class Fake:
        calls = 0
        def encode(self, texts, **kwargs):
            self.calls += 1
            return np.array([[1., 0.] if "python" in t.lower() else [0., 1.] for t in texts], dtype="float32")
    fake = Fake()
    monkeypatch.setattr(matching, "ENGINE_MODE", "sentence")
    monkeypatch.setattr(matching, "model", lambda: fake)
    a = SimpleNamespace(id="a", headline="Python", summary="", experience=None, location="", embedding=None, embedding_key=None)
    b = SimpleNamespace(id="b", headline="Java", summary="", experience=4, location="", embedding=None, embedding_key=None)
    job = SimpleNamespace(title="Engineer", description="Python, 3-5 years", location="")
    skills = {"a": ["Python"], "b": ["Java"]}
    first = matching.rank(None, job, [a,b], skills)
    assert first[0]["candidate_id"] == "a"
    assert first[0]["criteria"]["experience"]["score"] is None
    assert fake.calls == 2
    matching.rank(None, job, [a,b], skills)
    assert fake.calls == 3


def test_workflow_isolation_notes_and_exports(client):
    a, b = register(client), register(client, "other@example.test")
    job = client.post("/jobs", headers=a, json={"title": "Backend", "description": "Python and SQL required",
        "requirements": {"required_skills": ["Python", "PostgreSQL"], "preferred_skills": ["React"],
                         "min_experience": 2}}).json()["id"]
    candidate = client.post("/candidates", headers=a, json={"name": "=Fictional", "skills": ["Python", "Postgres"],
                                                            "experience": 3}).json()["id"]
    payload = {"job_id": job, "candidate_id": candidate}
    app_result = client.post("/applications", headers=a, json=payload)
    assert app_result.status_code == 201, app_result.text
    aid = app_result.json()["id"]
    assert client.post("/applications", headers=a, json=payload).status_code == 409
    assert client.put("/applications/" + aid, headers=b, json={"stage": "hired"}).status_code == 404
    assert client.put("/applications/" + aid, headers=a, json={"stage": "shortlisted", "tags": ["Backend"]}).status_code == 200
    assert len(client.get("/shortlists", headers=a).json()) == 1
    assert client.get("/shortlist-details", headers=a, params={"job_id": job}).json()[0]["tags"] == ["Backend"]
    note = client.post(f"/candidates/{candidate}/notes", headers=a, json={"body": "Review experience"}).json()["id"]
    assert client.get(f"/candidates/{candidate}/notes", headers=b).status_code == 404
    assert client.put("/notes/" + note, headers=b, json={"body": "No"}).status_code == 404
    assert client.put("/notes/" + note, headers=a, json={"body": "Reviewed"}).status_code == 200
    assert client.delete("/notes/" + note, headers=a).status_code == 204
    assert client.get(f"/candidates/{candidate}/activity", headers=a).status_code == 200
    export = client.get("/reports/shortlist.csv", headers=a)
    assert export.status_code == 200 and "'=Fictional" in export.text
    assert "=Fictional" not in client.get("/reports/shortlist.csv", headers=b).text
    assert client.put("/applications/" + aid, headers=a, json={"stage": "hired"}).status_code == 200
    assert client.get("/insights", headers=a).json()["hired"] == 1
    assert client.delete("/candidates/" + candidate, headers=a).status_code == 204
    assert client.get("/shortlists", headers=a).json() == []


def test_scoring_comparison_and_search(client):
    a = register(client)
    job = client.post("/jobs", headers=a, json={"title": "Engineer", "description": "Python PostgreSQL",
        "requirements": {"required_skills": ["Python", "PostgreSQL"], "preferred_skills": ["React"],
                         "min_experience": 4, "qualifications": ["AWS certification"]}}).json()["id"]
    c1 = client.post("/candidates", headers=a, json={"name": "A", "skills": ["Python", "Postgres", "React.js"],
        "experience": 4, "details": {"qualifications": ["AWS certification"]}}).json()["id"]
    c2 = client.post("/candidates", headers=a, json={"name": "B", "skills": []}).json()["id"]
    result = client.post(f"/jobs/{job}/match", headers=a)
    assert result.status_code == 200, result.text
    matches = {m["candidate_id"]: m for m in result.json()}
    assert matches[c1]["score"] == 1
    assert matches[c1]["scoring_version"].startswith("recruit-v2")
    assert matches[c2]["criteria"]["skills"]["score"] is None
    assert matches[c2]["score_available"] is False
    assert client.put(f"/jobs/{job}/matches/{c1}/override", headers=a,
                      json={"decision": "hold", "reason": "Verify experience"}).status_code == 200
    assert client.post(f"/jobs/{job}/match", headers=a).status_code == 200
    assert client.get(f"/jobs/{job}/matches", headers=a).json()[0]["override"]["decision"] == "hold"
    saved = client.post(f"/jobs/{job}/comparisons", headers=a, json={"candidate_ids": [c1, c2]})
    assert saved.status_code == 201, saved.text
    assert len(client.get(f"/jobs/{job}/comparisons", headers=a).json()) == 1
    assert client.post(f"/candidates/{c1}/match-jobs", headers=a).status_code == 200
    page = client.get("/candidate-page", headers=a, params={"skills": "PostgreSQL", "min_experience": 2}).json()
    assert page["total"] == 1 and page["items"][0]["id"] == c1
    assert client.get("/candidate-page", headers=a, params={"limit": 0}).status_code == 422
    interpreted = client.post("/search/interpret", headers=a, json={"query": "Python and PostgreSQL, at least 2 years"}).json()
    assert interpreted["min_experience"] == 2 and "Python" in interpreted["skills"]
    assert client.put("/workspace/preferences", headers=a, json={"scoring_weights": {"skills": -1}}).status_code == 422


def test_batch_preview_duplicates_and_workspace_deletion(client):
    a, b = register(client), register(client, "other@example.test")
    files = [b"Fictional One\none@example.test\nPython SQL", b"Fictional Two\ntwo@example.test\nJava",
             b"\x00bad"]
    results = [client.post("/resumes/preview", headers=a, files={"file": (f"{i}.txt", value)})
               for i, value in enumerate(files)]
    assert [r.status_code for r in results] == [200, 200, 422]
    ids = []
    for i, result in enumerate(results[:2]):
        response = client.post("/resumes", headers=a, files={"file": (f"{i}.txt", files[i])},
                               data={"profile": json.dumps(result.json()["candidate"])})
        assert response.status_code == 201, response.text
        ids.append(response.json()["resumes"][0]["id"])
    duplicate = client.post("/resumes/preview", headers=a, files={"file": ("again.txt", files[0])}).json()
    assert duplicate["duplicates"]["exact_resume_id"] == ids[0]
    assert client.post("/resumes", headers=a, files={"file": ("again.txt", files[0])},
                       data={"profile": json.dumps(duplicate["candidate"])}).status_code == 409
    assert client.get("/resumes/" + ids[0] + "/content", headers=b).status_code == 404
    assert client.get("/resumes/" + ids[0] + "/content", headers=a).content == files[0]
    assert client.delete("/resumes/" + ids[0], headers=a).status_code == 204
    assert client.request("DELETE", "/workspace", headers=a, json={"confirmation": "wrong"}).status_code == 400
    assert client.request("DELETE", "/workspace", headers=a, json={"confirmation": "Test Workspace"}).status_code == 204
    assert client.get("/account", headers=a).status_code == 401
    assert client.get("/account", headers=b).status_code == 200


def test_sensitive_identity_does_not_change_semantic_input():
    a = SimpleNamespace(name="Alice", email="alice@example.test", location="Toronto", headline="",
                        summary="Python services. I am female.", details={})
    b = SimpleNamespace(name="Bob", email="bob@example.test", location="London", headline="",
                        summary="Python services. I am male.", details={})
    assert matching.candidate_text(a, ["Python"]) == matching.candidate_text(b, ["Python"])


def test_member_management_preferences_and_draft(client):
    a, b = register(client), register(client, "other@example.test")
    member = client.post("/members", headers=a, json={"email": "member@example.test", "name": "Member",
                                                     "password": PASSWORD, "role": "recruiter"}).json()
    token = client.post("/auth/login", json={"email": "member@example.test", "password": PASSWORD}).json()["token"]
    auth = {"Authorization": "Bearer " + token}
    assert client.put("/members/" + member["id"], headers=b, json={"role": "viewer"}).status_code == 404
    assert client.put("/members/" + member["id"], headers=a, json={"role": "viewer"}).status_code == 200
    assert client.post("/jobs", headers=auth, json={"title": "Role", "description": "Long enough description"}).status_code == 403
    assert client.get("/workspace/audit", headers=auth).status_code == 403
    assert client.delete("/members/" + member["id"], headers=a).status_code == 204
    assert client.get("/account", headers=auth).status_code == 401
    draft = client.post("/jobs/draft", headers=a, json={"title": "Backend", "responsibilities": "Build APIs",
        "requirements": {"required_skills": ["Python"], "qualifications": ["AWS certification"]}})
    assert draft.status_code == 200 and "\n" in draft.json()["description"]
    assert draft.json()["status"] == "draft"
    prefs = client.put("/workspace/preferences", headers=a, json={"scoring_weights": {"skills": 0.5}, "retention_days": 365})
    assert prefs.status_code == 200 and prefs.json()["retention_days"] == 365
    assert prefs.json()["plan"] == "trial" and not prefs.json()["billing_active"]


def test_sensitive_requirements_are_rejected_and_unknown_evidence_is_unscored(client, monkeypatch):
    a = register(client)
    rejected = client.post("/jobs", headers=a, json={"title": "Engineer", "description": "Python development",
                                                     "requirements": {"required_skills": ["female"]}})
    assert rejected.status_code == 422
    class Fake:
        def encode(self, *args, **kwargs):
            raise AssertionError("No evidence should be encoded")
    monkeypatch.setattr(matching, "ENGINE_MODE", "sentence")
    monkeypatch.setattr(matching, "model", lambda: Fake())
    candidate = SimpleNamespace(id="c", name="", email="", location="", summary="I am female.",
                                experience=None, details={}, embedding=None, embedding_key=None)
    job = SimpleNamespace(title="Engineer", description="Python", location="", requirements={})
    result = matching.rank(None, job, [candidate], {"c": ["female"]})[0]
    assert result["score_available"] is False and result["criteria"]["skills"]["score"] is None
