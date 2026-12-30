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
