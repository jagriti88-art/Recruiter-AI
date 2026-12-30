import json
import logging
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy import select, delete, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .config import ORIGINS, MAX_UPLOAD, ENGINE_MODE
from .db import get_db
from .models import Organization, User, Job, Candidate, Skill, Resume, Match, Shortlist, Audit
from .schemas import Register, Credentials, Member, JobInput, CandidateInput, Pair, ProfileUpdate, SearchInput, PasswordChange
from .security import current_user, owner, writer, hasher, verify_password, token_for, audit
from .resumes import parse_resume
from .engine import rank
from .upload_limits import UploadLimitMiddleware

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("promptly")
app = FastAPI(title="Promptly Recruiter AI", version="1.0.0",
              description="Recruiter decision support. Scores require human review.")
app.add_middleware(UploadLimitMiddleware)
app.add_middleware(CORSMiddleware, allow_origins=ORIGINS, allow_credentials=False,
                   allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["Authorization", "Content-Type"])


@app.middleware("http")
async def request_log(request, call_next):
    start = time.monotonic()
    response = await call_next(request)
    log.info(json.dumps({"event": "request", "method": request.method, "path": request.url.path,
                         "status": response.status_code, "duration_ms": round((time.monotonic()-start)*1000)}))
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.exception_handler(IntegrityError)
async def integrity_error(request, exc):
    return JSONResponse(status_code=409, content={"detail": "A conflicting record already exists"})


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Validation inputs may contain passwords or resume data.
    errors = [{"field": ".".join(str(p) for p in e["loc"]), "message": e["msg"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": "Check the submitted fields", "errors": errors})


def scoped(db, model, user, id):
    item = db.scalar(select(model).where(model.id == id, model.org_id == user.org_id))
    if item is None:
        raise HTTPException(404, "Record not found")
    return item


def rows(db, model, user):
    return list(db.scalars(select(model).where(model.org_id == user.org_id)))


def user_view(db, user):
    org = db.get(Organization, user.org_id)
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role,
            "organization": org.name, "organization_id": org.id}


def job_view(job):
    return {"id": job.id, "title": job.title, "description": job.description, "location": job.location,
            "status": job.status, "created_at": job.created_at}


def candidate_view(db, candidate, user):
    skills = list(db.scalars(select(Skill.name).where(Skill.org_id == user.org_id, Skill.candidate_id == candidate.id)))
    resumes = list(db.scalars(select(Resume).where(Resume.org_id == user.org_id, Resume.candidate_id == candidate.id)))
    return {"id": candidate.id, "name": candidate.name, "headline": candidate.headline, "email": candidate.email,
            "location": candidate.location, "experience": candidate.experience, "summary": candidate.summary,
            "skills": sorted(skills), "resumes": [{"id": r.id, "filename": r.filename, "confidence": r.confidence} for r in resumes],
            "created_at": candidate.created_at}


def create_candidate(db, user, data):
    fields = data.model_dump()
    skills = fields.pop("skills")
    candidate = Candidate(org_id=user.org_id, **fields)
    db.add(candidate)
    db.flush()
    db.add_all([Skill(org_id=user.org_id, candidate_id=candidate.id, name=s) for s in skills])
    audit(db, user, "candidate.created", candidate.id)
    return candidate


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ok", "match_engine": ENGINE_MODE}


@app.post("/auth/register", status_code=201)
def register(data: Register, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == data.email)):
        raise HTTPException(409, "Email already registered")
    org = Organization(name=data.organization.strip())
    db.add(org)
    db.flush()
    user = User(org_id=org.id, name=data.name.strip(), email=data.email,
                password_hash=hasher.hash(data.password), role="owner")
    db.add(user)
    db.flush()
    audit(db, user, "account.registered", user.id)
    db.commit()
    return {"token": token_for(user), "user": user_view(db, user)}


@app.post("/auth/login")
def login(data: Credentials, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email))
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {"token": token_for(user), "user": user_view(db, user)}


@app.get("/account")
def account(user=Depends(current_user), db: Session = Depends(get_db)):
    return user_view(db, user)


@app.put("/account")
def update_account(data: ProfileUpdate, user=Depends(current_user), db: Session = Depends(get_db)):
    if data.organization and user.role != "owner":
        raise HTTPException(403, "Only owners can change workspace settings")
    user.name = data.name.strip()
    if data.organization:
        db.get(Organization, user.org_id).name = data.organization.strip()
    audit(db, user, "account.updated", user.id)
    db.commit()
    return user_view(db, user)


@app.post("/account/password")
def change_password(data: PasswordChange, user=Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect")
    user.password_hash = hasher.hash(data.new_password)
    audit(db, user, "account.password_changed", user.id)
    db.commit()
    return {"token": token_for(user)}


@app.get("/members")
def members(user=Depends(owner), db: Session = Depends(get_db)):
    return [{"id": u.id, "name": u.name, "email": u.email, "role": u.role} for u in rows(db, User, user)]


@app.post("/members", status_code=201)
def add_member(data: Member, user=Depends(owner), db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == data.email)):
        raise HTTPException(409, "Email already registered")
    member = User(org_id=user.org_id, name=data.name, email=data.email, role=data.role, password_hash=hasher.hash(data.password))
    db.add(member)
    db.flush()
    audit(db, user, "member.created", member.id)
    db.commit()
    return {"id": member.id, "name": member.name, "email": member.email, "role": member.role}


@app.get("/jobs")
def list_jobs(user=Depends(current_user), db: Session = Depends(get_db)):
    return [job_view(j) for j in rows(db, Job, user)]


@app.post("/jobs", status_code=201)
def create_job(data: JobInput, user=Depends(writer), db: Session = Depends(get_db)):
    job = Job(org_id=user.org_id, **data.model_dump())
    db.add(job)
    db.flush()
    audit(db, user, "job.created", job.id)
    db.commit()
    return job_view(job)


@app.put("/jobs/{id}")
def update_job(id: str, data: JobInput, user=Depends(writer), db: Session = Depends(get_db)):
    job = scoped(db, Job, user, id)
    for key, value in data.model_dump().items():
        setattr(job, key, value)
    db.execute(delete(Match).where(Match.org_id == user.org_id, Match.job_id == id))
    audit(db, user, "job.updated", id)
    db.commit()
    return job_view(job)


@app.delete("/jobs/{id}", status_code=204)
def delete_job(id: str, user=Depends(writer), db: Session = Depends(get_db)):
    db.delete(scoped(db, Job, user, id))
    audit(db, user, "job.deleted", id)
    db.commit()


@app.get("/candidates")
def list_candidates(q: str = "", user=Depends(current_user), db: Session = Depends(get_db)):
    result = [candidate_view(db, c, user) for c in rows(db, Candidate, user)]
    query = q.casefold().strip()
    if query:
        result = [c for c in result if query in " ".join([c["name"], c["headline"], c["location"], *c["skills"]]).casefold()]
    return result


@app.get("/candidates/{id}")
def get_candidate(id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    return candidate_view(db, scoped(db, Candidate, user, id), user)


@app.post("/search")
def semantic_search(data: SearchInput, user=Depends(current_user), db: Session = Depends(get_db)):
    from types import SimpleNamespace
    candidates = rows(db, Candidate, user)
    skills = {c.id: [] for c in candidates}
    for skill in rows(db, Skill, user):
        if skill.candidate_id in skills:
            skills[skill.candidate_id].append(skill.name)
    query = SimpleNamespace(title="Candidate search", description=data.query, location="")
    try:
        results = rank(db, query, candidates, skills)
    except Exception as exc:
        raise HTTPException(503, "Matching engine unavailable. Check the model or configure MATCH_ENGINE=lexical.") from exc
    db.commit()
    by_id = {c.id: c for c in candidates}
    return [{**r, "candidate": candidate_view(db, by_id[r["candidate_id"]], user)} for r in results]


@app.post("/candidates", status_code=201)
def add_candidate(data: CandidateInput, user=Depends(writer), db: Session = Depends(get_db)):
    candidate = create_candidate(db, user, data)
    db.commit()
    return candidate_view(db, candidate, user)


@app.put("/candidates/{id}")
def update_candidate(id: str, data: CandidateInput, user=Depends(writer), db: Session = Depends(get_db)):
    candidate = scoped(db, Candidate, user, id)
    fields = data.model_dump()
    skills = fields.pop("skills")
    for key, value in fields.items():
        setattr(candidate, key, value)
    candidate.embedding_key = None
    candidate.embedding = None
    db.execute(delete(Skill).where(Skill.org_id == user.org_id, Skill.candidate_id == id))
    db.execute(delete(Match).where(Match.org_id == user.org_id, Match.candidate_id == id))
    db.add_all([Skill(org_id=user.org_id, candidate_id=id, name=s) for s in skills])
    audit(db, user, "candidate.updated", id)
    db.commit()
    return candidate_view(db, candidate, user)


@app.delete("/candidates/{id}", status_code=204)
def delete_candidate(id: str, user=Depends(writer), db: Session = Depends(get_db)):
    db.delete(scoped(db, Candidate, user, id))
    audit(db, user, "candidate.deleted", id)
    db.commit()


async def read_upload(file):
    data = await file.read(MAX_UPLOAD + 1)
    return parse_resume(file.filename, data)


@app.post("/resumes/preview")
async def preview_resume(file: UploadFile = File(...), user=Depends(writer)):
    filename, text, confidence, extracted = await read_upload(file)
    return {"filename": filename, "confidence": confidence, "candidate": extracted}


@app.post("/resumes", status_code=201)
async def upload_resume(file: UploadFile = File(...), profile: str = Form(...),
                        user=Depends(writer), db: Session = Depends(get_db)):
    filename, text, confidence, _ = await read_upload(file)
    try:
        data = CandidateInput.model_validate_json(profile)
    except ValueError:
        raise HTTPException(422, "Invalid reviewed candidate profile")
    candidate = create_candidate(db, user, data)
    db.add(Resume(org_id=user.org_id, candidate_id=candidate.id, filename=filename, text=text, confidence=confidence))
    audit(db, user, "resume.uploaded", candidate.id)
    db.commit()
    return candidate_view(db, candidate, user)


def run_matches(db, user, job):
    candidates = rows(db, Candidate, user)
    skills = {c.id: [] for c in candidates}
    for skill in rows(db, Skill, user):
        if skill.candidate_id in skills:
            skills[skill.candidate_id].append(skill.name)
    try:
        ranked = rank(db, job, candidates, skills)
    except Exception as exc:
        log.error(json.dumps({"event": "matching_failed", "error_type": type(exc).__name__}))
        raise HTTPException(503, "Matching engine unavailable. Check model installation or configure MATCH_ENGINE=lexical.") from exc
    db.execute(delete(Match).where(Match.org_id == user.org_id, Match.job_id == job.id))
    for result in ranked:
        db.add(Match(org_id=user.org_id, job_id=job.id, **result))
    audit(db, user, "matches.computed", job.id)
    db.commit()
    return ranked


@app.post("/jobs/{id}/match")
def match_job(id: str, user=Depends(writer), db: Session = Depends(get_db)):
    job = scoped(db, Job, user, id)
    ranked = run_matches(db, user, job)
    candidates = {c.id: c for c in rows(db, Candidate, user)}
    return [{**r, "candidate": candidate_view(db, candidates[r["candidate_id"]], user)} for r in ranked]


@app.get("/jobs/{id}/matches")
def get_matches(id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    scoped(db, Job, user, id)
    matches = list(db.scalars(select(Match).where(Match.org_id == user.org_id, Match.job_id == id)))
    return sorted([{"candidate_id": m.candidate_id, "score": m.score, "criteria": m.criteria,
                    "candidate": candidate_view(db, scoped(db, Candidate, user, m.candidate_id), user)}
                   for m in matches], key=lambda r: (-r["score"], r["candidate_id"]))


@app.get("/shortlists")
def list_shortlists(user=Depends(current_user), db: Session = Depends(get_db)):
    return [{"job_id": s.job_id, "candidate_id": s.candidate_id} for s in rows(db, Shortlist, user)]


@app.post("/shortlists", status_code=201)
def save_shortlist(data: Pair, user=Depends(writer), db: Session = Depends(get_db)):
    scoped(db, Job, user, data.job_id)
    scoped(db, Candidate, user, data.candidate_id)
    existing = db.scalar(select(Shortlist).where(Shortlist.org_id == user.org_id, Shortlist.job_id == data.job_id,
                                                 Shortlist.candidate_id == data.candidate_id))
    if not existing:
        db.add(Shortlist(org_id=user.org_id, **data.model_dump()))
        audit(db, user, "shortlist.added", data.candidate_id)
        db.commit()
    return data


@app.delete("/shortlists/{job_id}/{candidate_id}", status_code=204)
def remove_shortlist(job_id: str, candidate_id: str, user=Depends(writer), db: Session = Depends(get_db)):
    scoped(db, Job, user, job_id)
    scoped(db, Candidate, user, candidate_id)
    db.execute(delete(Shortlist).where(Shortlist.org_id == user.org_id, Shortlist.job_id == job_id,
                                       Shortlist.candidate_id == candidate_id))
    audit(db, user, "shortlist.removed", candidate_id)
    db.commit()


@app.get("/jobs/{id}/compare")
def compare(id: str, candidates: str, user=Depends(current_user), db: Session = Depends(get_db)):
    scoped(db, Job, user, id)
    ids = list(dict.fromkeys(candidates.split(",")))
    if not 2 <= len(ids) <= 4:
        raise HTTPException(400, "Select two to four candidates")
    result = []
    for cid in ids:
        candidate = scoped(db, Candidate, user, cid)
        match = db.scalar(select(Match).where(Match.org_id == user.org_id, Match.job_id == id, Match.candidate_id == cid))
        result.append({"candidate": candidate_view(db, candidate, user), "match": None if not match else
                       {"score": match.score, "criteria": match.criteria}})
    return result


@app.get("/analytics")
def analytics(user=Depends(current_user), db: Session = Depends(get_db)):
    def count(model):
        return db.scalar(select(func.count()).select_from(model).where(model.org_id == user.org_id))
    return {"jobs": count(Job), "candidates": count(Candidate), "shortlists": count(Shortlist),
            "matches": count(Match), "resumes": count(Resume),
            "jobs_breakdown": [{"id": j.id, "title": j.title, "shortlisted": db.scalar(select(func.count()).select_from(Shortlist)
            .where(Shortlist.org_id == user.org_id, Shortlist.job_id == j.id))} for j in rows(db, Job, user)]}


@app.post("/demo/seed", status_code=201)
def seed_demo(user=Depends(owner), db: Session = Depends(get_db)):
    if rows(db, Candidate, user) or rows(db, Job, user):
        raise HTTPException(409, "Load demo data into an empty workspace")
    from src.generate_synthetic_candidates import build_candidates
    for item in build_candidates(60):
        p = item["profile"]
        create_candidate(db, user, CandidateInput(name=p["anonymized_name"], headline=p["headline"],
                         location=p["location"], experience=p["years_of_experience"], summary=p["summary"],
                         skills=[s["name"] for s in item["skills"]]))
    job = Job(org_id=user.org_id, title="Backend Engineer", location="Remote", status="open",
              description="Build Python and FastAPI services with PostgreSQL and Docker. We are looking for 3-7 years of experience.")
    db.add(job)
    db.flush()
    audit(db, user, "demo.seeded", job.id)
    db.commit()
    return {"candidates": 60, "job_id": job.id}
