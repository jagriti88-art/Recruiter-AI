"""Tenant-scoped recruiting workflow, reporting and workspace preferences."""
import csv
import io
import json
from datetime import datetime, timezone, timedelta
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, func, delete
from sqlalchemy.orm import Session
from .access import scoped, rows
from .db import get_db
from .models import Organization, User, Job, Candidate, Application, Shortlist, Note, Activity, Match, Comparison, Skill, Resume
from .schemas import Stage, ApplicationInput, NoteInput
from .security import current_user, writer, owner, audit
from .engine import scoring_weights, SCORING_VERSION
from .entitlements import PLANS, entitlements

router = APIRouter()
STAGES = ["applied", "screening", "shortlisted", "interview", "offer", "hired", "rejected"]


def event(db, user, candidate_id, kind, job_id=None, detail=None):
    db.add(Activity(org_id=user.org_id, candidate_id=candidate_id, job_id=job_id,
                    actor_id=user.id, kind=kind, detail=detail or {}))


def application(db, user, job_id, candidate_id):
    return db.scalar(select(Application).where(Application.org_id == user.org_id,
                     Application.job_id == job_id, Application.candidate_id == candidate_id))


def change_stage(db, user, item, stage):
    previous = item.stage
    if previous == stage:
        return
    item.stage = stage
    if stage == "shortlisted":
        saved = db.scalar(select(Shortlist).where(Shortlist.org_id == user.org_id,
                          Shortlist.job_id == item.job_id, Shortlist.candidate_id == item.candidate_id))
        if not saved:
            db.add(Shortlist(org_id=user.org_id, job_id=item.job_id, candidate_id=item.candidate_id))
            event(db, user, item.candidate_id, "candidate.shortlisted", item.job_id)
    if stage == "rejected":
        db.execute(delete(Shortlist).where(Shortlist.org_id == user.org_id, Shortlist.job_id == item.job_id,
                                           Shortlist.candidate_id == item.candidate_id))
    kind = {"hired": "candidate.hired", "rejected": "candidate.rejected",
            "screening": "candidate.screened"}.get(stage, "stage.changed")
    event(db, user, item.candidate_id, kind, item.job_id, {"from": previous, "to": stage})
    audit(db, user, "stage.changed", item.candidate_id)


def ensure_application(db, user, job_id, candidate_id):
    item = application(db, user, job_id, candidate_id)
    if not item:
        item = Application(org_id=user.org_id, job_id=job_id, candidate_id=candidate_id, stage="applied", tags=[])
        db.add(item)
        db.flush()
        event(db, user, candidate_id, "application.created", job_id)
    return item


def application_view(item):
    return {"id": item.id, "job_id": item.job_id, "candidate_id": item.candidate_id,
            "stage": item.stage, "tags": item.tags, "created_at": item.created_at}


@router.get("/applications")
def list_applications(job_id: str = "", candidate_id: str = "", user=Depends(current_user), db: Session = Depends(get_db)):
    query = select(Application).where(Application.org_id == user.org_id)
    if job_id:
        scoped(db, Job, user, job_id)
        query = query.where(Application.job_id == job_id)
    if candidate_id:
        scoped(db, Candidate, user, candidate_id)
        query = query.where(Application.candidate_id == candidate_id)
    names = dict(db.execute(select(Candidate.id, Candidate.name).where(Candidate.org_id == user.org_id)).all())
    return [{**application_view(a), "candidate_name": names.get(a.candidate_id, "Unknown")} for a in db.scalars(query)]


@router.get("/shortlist-details")
def shortlist_details(job_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    scoped(db, Job, user, job_id)
    query = (select(Application, Candidate.name)
             .join(Shortlist, (Shortlist.job_id == Application.job_id) &
                   (Shortlist.candidate_id == Application.candidate_id))
             .join(Candidate, Candidate.id == Application.candidate_id)
             .where(Application.org_id == user.org_id, Shortlist.org_id == user.org_id,
                    Candidate.org_id == user.org_id, Application.job_id == job_id))
    return [{**application_view(a), "candidate_name": name} for a, name in db.execute(query)]


@router.post("/applications", status_code=201)
def add_application(data: ApplicationInput, user=Depends(writer), db: Session = Depends(get_db)):
    scoped(db, Job, user, data.job_id)
    scoped(db, Candidate, user, data.candidate_id)
    if application(db, user, data.job_id, data.candidate_id):
        raise HTTPException(409, "This candidate is already in the pipeline")
    item = ensure_application(db, user, data.job_id, data.candidate_id)
    change_stage(db, user, item, data.stage)
    item.tags = clean_tags(data.tags)
    db.commit()
    return application_view(item)


def clean_tags(tags):
    return list(dict.fromkeys(t.strip()[:60] for t in tags if t.strip()))[:30]


class ApplicationUpdate(BaseModel):
    stage: Stage
    tags: list[str] = Field(default_factory=list, max_length=30)


@router.put("/applications/{id}")
def update_application(id: str, data: ApplicationUpdate, user=Depends(writer), db: Session = Depends(get_db)):
    item = scoped(db, Application, user, id)
    change_stage(db, user, item, data.stage)
    item.tags = clean_tags(data.tags)
    db.commit()
    return application_view(item)


@router.get("/candidates/{id}/notes")
def list_notes(id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    scoped(db, Candidate, user, id)
    return [{"id": n.id, "body": n.body, "author_id": n.author_id, "created_at": n.created_at}
            for n in db.scalars(select(Note).where(Note.org_id == user.org_id, Note.candidate_id == id)
                                .order_by(Note.created_at.desc()))]


@router.post("/candidates/{id}/notes", status_code=201)
def add_note(id: str, data: NoteInput, user=Depends(writer), db: Session = Depends(get_db)):
    scoped(db, Candidate, user, id)
    note = Note(org_id=user.org_id, candidate_id=id, author_id=user.id, body=data.body)
    db.add(note)
    event(db, user, id, "note.added")
    audit(db, user, "note.created", id)
    db.commit()
    return {"id": note.id}


@router.put("/notes/{id}")
def edit_note(id: str, data: NoteInput, user=Depends(writer), db: Session = Depends(get_db)):
    note = scoped(db, Note, user, id)
    if note.author_id != user.id and user.role != "owner":
        raise HTTPException(403, "Only the author or an owner can edit this note")
    note.body = data.body
    audit(db, user, "note.updated", note.candidate_id)
    db.commit()
    return {"id": note.id}


@router.delete("/notes/{id}", status_code=204)
def delete_note(id: str, user=Depends(writer), db: Session = Depends(get_db)):
    note = scoped(db, Note, user, id)
    if note.author_id != user.id and user.role != "owner":
        raise HTTPException(403, "Only the author or an owner can delete this note")
    audit(db, user, "note.deleted", note.candidate_id)
    db.delete(note)
    db.commit()


@router.get("/candidates/{id}/activity")
def activity(id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    scoped(db, Candidate, user, id)
    return [{"id": a.id, "kind": a.kind, "job_id": a.job_id, "actor_id": a.actor_id,
             "detail": a.detail, "created_at": a.created_at} for a in db.scalars(
             select(Activity).where(Activity.org_id == user.org_id, Activity.candidate_id == id)
             .order_by(Activity.created_at.desc(), Activity.id.desc()))]


class OverrideInput(BaseModel):
    decision: Literal["reviewed", "advance", "hold", "decline"]
    reason: str = Field(min_length=3, max_length=2000)


@router.put("/jobs/{job_id}/matches/{candidate_id}/override")
def override_match(job_id: str, candidate_id: str, data: OverrideInput, user=Depends(writer), db: Session = Depends(get_db)):
    scoped(db, Job, user, job_id)
    scoped(db, Candidate, user, candidate_id)
    match = db.scalar(select(Match).where(Match.org_id == user.org_id, Match.job_id == job_id,
                                           Match.candidate_id == candidate_id))
    if not match:
        raise HTTPException(404, "Compute a match first")
    match.override = {**data.model_dump(), "actor_id": user.id, "version": match.scoring_version,
                      "at": datetime.now(timezone.utc).isoformat()}
    event(db, user, candidate_id, "match.reviewed", job_id, {"decision": data.decision, "version": match.scoring_version})
    audit(db, user, "match.overridden", candidate_id)
    db.commit()
    return match.override


class Preferences(BaseModel):
    scoring_weights: dict[str, float] = Field(default_factory=dict)
    retention_days: int | None = Field(default=None, ge=1, le=36500)
    stage_order: list[str] = Field(default_factory=lambda: list(STAGES))
    email_notifications: bool = False

    @field_validator("stage_order")
    @classmethod
    def valid_order(cls, value):
        if len(value) != len(STAGES) or set(value) != set(STAGES):
            raise ValueError("Include each stage exactly once")
        return value


@router.get("/workspace/preferences")
def preferences(user=Depends(current_user), db: Session = Depends(get_db)):
    settings = db.get(Organization, user.org_id).settings or {}
    return {**Preferences().model_dump(), **settings, "effective_weights": scoring_weights(settings),
            "plans": list(PLANS), **entitlements(settings)}


@router.put("/workspace/preferences")
def update_preferences(data: Preferences, user=Depends(owner), db: Session = Depends(get_db)):
    try:
        scoring_weights(data.model_dump())
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if data.email_notifications:
        raise HTTPException(422, "Email delivery is not configured")
    db.get(Organization, user.org_id).settings = data.model_dump()
    audit(db, user, "workspace.preferences_updated")
    db.commit()
    return preferences(user, db)


@router.get("/insights")
def insights(start: str = "", end: str = "", user=Depends(current_user), db: Session = Depends(get_db)):
    try:
        low = datetime.fromisoformat(start).replace(tzinfo=timezone.utc) if start else None
        high = datetime.fromisoformat(end).replace(tzinfo=timezone.utc) + timedelta(days=1) if end else None
    except ValueError:
        raise HTTPException(422, "Use ISO dates")
    if low and high and low >= high:
        raise HTTPException(422, "Invalid date range")
    query = select(Application).where(Application.org_id == user.org_id)
    if low:
        query = query.where(Application.created_at >= low)
    if high:
        query = query.where(Application.created_at < high)
    apps = list(db.scalars(query))
    counts = {stage: sum(a.stage == stage for a in apps) for stage in STAGES}
    reached = {(a.job_id, a.candidate_id): {a.stage} for a in apps}
    for activity in db.scalars(select(Activity).where(Activity.org_id == user.org_id)):
        key = (activity.job_id, activity.candidate_id)
        stage = (activity.detail or {}).get("to")
        if key in reached and stage in STAGES:
            reached[key].add(stage)
    def conversion(previous, following):
        eligible = [stages for stages in reached.values() if previous in stages]
        return sum(following in stages for stages in eligible) / len(eligible) if eligible else None
    jobs = rows(db, Job, user)
    per_job = [{"id": j.id, "title": j.title, "applications": sum(a.job_id == j.id for a in apps),
                "stages": {s: sum(a.job_id == j.id and a.stage == s for a in apps) for s in STAGES}} for j in jobs]
    ids = {a.candidate_id for a in apps}
    skill_counts = {}
    for skill in rows(db, Skill, user):
        if skill.candidate_id in ids:
            skill_counts[skill.name] = skill_counts.get(skill.name, 0) + 1
    missing = {}
    for m in rows(db, Match, user):
        for skill in m.criteria.get("skills", {}).get("missing", []):
            missing[skill] = missing.get(skill, 0) + 1
    valid_matches = [m.score for m in rows(db, Match, user) if m.score_available]
    recent = list(db.scalars(select(Activity).where(Activity.org_id == user.org_id)
                              .order_by(Activity.created_at.desc()).limit(12)))
    return {"candidates": db.scalar(select(func.count()).select_from(Candidate).where(Candidate.org_id == user.org_id)),
            "resumes": db.scalar(select(func.count()).select_from(Resume).where(Resume.org_id == user.org_id)),
            "matches": len(valid_matches), "active_jobs": sum(j.status == "open" for j in jobs),
            "screened": sum(counts[s] for s in STAGES if s != "applied"),
            "shortlisted": counts["shortlisted"], "interview": counts["interview"], "hired": counts["hired"],
            "average_match": sum(valid_matches)/len(valid_matches) if valid_matches else None,
            "stages": counts, "jobs": per_job, "applications": len(apps),
            "shortlist_rate": conversion("screening", "shortlisted"),
            "interview_rate": conversion("shortlisted", "interview"),
            "hiring_rate": conversion("interview", "hired"),
            "common_skills": sorted(skill_counts.items(), key=lambda x: (-x[1], x[0]))[:10],
            "missing_skills": sorted(missing.items(), key=lambda x: (-x[1], x[0]))[:10],
            "recent": [{"kind": a.kind, "candidate_id": a.candidate_id, "job_id": a.job_id,
                        "created_at": a.created_at} for a in recent]}


def csv_cell(value):
    value = str(value if value is not None else "")
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else value


@router.get("/reports/{kind}.csv")
def export_report(kind: Literal["shortlist", "pipeline"], user=Depends(current_user), db: Session = Depends(get_db)):
    out = io.StringIO(newline="")
    writer_csv = csv.writer(out)
    writer_csv.writerow(["job", "candidate", "email", "stage", "tags"])
    query = select(Application, Job.title, Candidate.name, Candidate.email).join(Job, Application.job_id == Job.id)\
        .join(Candidate, Application.candidate_id == Candidate.id).where(Application.org_id == user.org_id,
        Job.org_id == user.org_id, Candidate.org_id == user.org_id)
    if kind == "shortlist":
        query = query.where(Application.candidate_id.in_(select(Shortlist.candidate_id).where(
            Shortlist.org_id == user.org_id, Shortlist.job_id == Application.job_id)))
    for item, job, name, email in db.execute(query):
        writer_csv.writerow([csv_cell(v) for v in (job, name, email, item.stage, ", ".join(item.tags or []))])
    return Response(out.getvalue(), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={kind}.csv",
                                                                    "Cache-Control": "no-store"})


class ComparisonInput(BaseModel):
    candidate_ids: list[str] = Field(min_length=2, max_length=4)


@router.post("/jobs/{job_id}/comparisons", status_code=201)
def save_comparison(job_id: str, data: ComparisonInput, user=Depends(writer), db: Session = Depends(get_db)):
    scoped(db, Job, user, job_id)
    ids = list(dict.fromkeys(data.candidate_ids))
    if len(ids) < 2:
        raise HTTPException(400, "Select distinct candidates")
    snapshot = {}
    for cid in ids:
        scoped(db, Candidate, user, cid)
        m = db.scalar(select(Match).where(Match.org_id == user.org_id, Match.job_id == job_id, Match.candidate_id == cid))
        snapshot[cid] = None if not m else {"score": m.score, "score_available": m.score_available,
                                            "criteria": m.criteria, "version": m.scoring_version}
    item = Comparison(org_id=user.org_id, job_id=job_id, author_id=user.id, candidate_ids=ids, snapshot=snapshot)
    db.add(item)
    audit(db, user, "comparison.saved", job_id)
    db.commit()
    return {"id": item.id, "candidate_ids": ids, "snapshot": snapshot}


@router.get("/jobs/{job_id}/comparisons")
def list_comparisons(job_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    scoped(db, Job, user, job_id)
    return [{"id": c.id, "candidate_ids": c.candidate_ids, "snapshot": c.snapshot, "created_at": c.created_at}
            for c in db.scalars(select(Comparison).where(Comparison.org_id == user.org_id, Comparison.job_id == job_id))]


@router.get("/candidates/{id}/job-matches")
def candidate_matches(id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    scoped(db, Candidate, user, id)
    return [{"job_id": m.job_id, "score": m.score, "score_available": m.score_available,
             "criteria": m.criteria, "scoring_version": m.scoring_version} for m in db.scalars(
             select(Match).where(Match.org_id == user.org_id, Match.candidate_id == id).order_by(Match.score.desc()))]


@router.post("/candidates/{id}/match-jobs")
def match_open_jobs(id: str, user=Depends(writer), db: Session = Depends(get_db)):
    from .engine import rank
    candidate = scoped(db, Candidate, user, id)
    skills = list(db.scalars(select(Skill.name).where(Skill.org_id == user.org_id, Skill.candidate_id == id)))
    jobs = list(db.scalars(select(Job).where(Job.org_id == user.org_id, Job.status == "open")))
    settings = db.get(Organization, user.org_id).settings
    try:
        results = [(job, rank(db, job, [candidate], {id: skills}, settings)[0]) for job in jobs]
    except Exception as exc:
        raise HTTPException(503, "Matching engine unavailable") from exc
    for job, result in results:
        match = db.scalar(select(Match).where(Match.org_id == user.org_id, Match.job_id == job.id,
                                              Match.candidate_id == id))
        if not match:
            match = Match(org_id=user.org_id, job_id=job.id, candidate_id=id)
            db.add(match)
        for key in ("score", "criteria", "scoring_version", "score_available"):
            setattr(match, key, result[key])
        event(db, user, id, "ranking.generated", job.id, {"version": result["scoring_version"]})
    audit(db, user, "matches.computed", id)
    db.commit()
    return {"jobs": len(results)}


class NoticeInput(BaseModel):
    version: str = Field(min_length=1, max_length=100)
    source: str = Field(min_length=1, max_length=200)


@router.post("/candidates/{id}/notice", status_code=201)
def record_notice(id: str, data: NoticeInput, user=Depends(writer), db: Session = Depends(get_db)):
    scoped(db, Candidate, user, id)
    event(db, user, id, "notice.recorded", detail=data.model_dump())
    audit(db, user, "notice.recorded", id)
    db.commit()
    return {"recorded": True}


class WorkspaceDeletion(BaseModel):
    confirmation: str = Field(min_length=1, max_length=160)


@router.delete("/workspace", status_code=204)
def delete_workspace(data: WorkspaceDeletion, user=Depends(owner), db: Session = Depends(get_db)):
    org = db.get(Organization, user.org_id)
    if data.confirmation != org.name:
        raise HTTPException(400, "Organization name does not match")
    db.delete(org)
    db.commit()


class MemberRole(BaseModel):
    role: Literal["recruiter", "viewer"]


@router.put("/members/{id}")
def update_member(id: str, data: MemberRole, user=Depends(owner), db: Session = Depends(get_db)):
    member = scoped(db, User, user, id)
    if member.role == "owner":
        raise HTTPException(400, "The owner role cannot be changed here")
    member.role = data.role
    audit(db, user, "member.role_updated", id)
    db.commit()
    return {"id": member.id, "name": member.name, "email": member.email, "role": member.role}


@router.delete("/members/{id}", status_code=204)
def remove_member(id: str, user=Depends(owner), db: Session = Depends(get_db)):
    member = scoped(db, User, user, id)
    if member.role == "owner":
        raise HTTPException(400, "The owner cannot be removed here")
    audit(db, user, "member.deleted", id)
    db.delete(member)
    db.commit()


@router.get("/workspace/audit")
def workspace_audit(user=Depends(owner), db: Session = Depends(get_db)):
    from .models import Audit
    return [{"action": a.action, "resource_id": a.resource_id, "actor_id": a.actor_id, "created_at": a.created_at}
            for a in db.scalars(select(Audit).where(Audit.org_id == user.org_id)
                                .order_by(Audit.created_at.desc()).limit(100))]


@router.post("/search/interpret")
def interpret_search(data: dict, user=Depends(current_user)):
    from .engine import extract_skills, experience_requirement
    query = data.get("query", "")
    if not isinstance(query, str) or not 2 <= len(query) <= 5000:
        raise HTTPException(422, "Enter a query of 2 to 5000 characters")
    experience = experience_requirement(query)
    return {"skills": extract_skills(query), "min_experience": experience[0] if experience else None,
            "uninterpreted_text": query}


@router.post("/jobs/draft")
def draft_job(data: dict, user=Depends(writer)):
    from .schemas import JobRequirements
    title = str(data.get("title", "")).strip()[:160]
    responsibilities = str(data.get("responsibilities", "")).strip()[:10000]
    if not title or not responsibilities:
        raise HTTPException(422, "Title and responsibilities are required")
    try:
        req = JobRequirements.model_validate(data.get("requirements", {}))
    except ValueError:
        raise HTTPException(422, "Invalid requirements")
    location = str(data.get("location", ""))[:120]
    description = "\n".join([title, "", "Responsibilities", responsibilities, "", "Required skills",
                             ", ".join(req.required_skills) or "To be reviewed", "Preferred skills",
                             ", ".join(req.preferred_skills) or "To be reviewed", "Minimum experience",
                             str(req.min_experience) if req.min_experience is not None else "To be reviewed",
                             "Qualifications", ", ".join(req.qualifications) or "To be reviewed",
                             "Location", location or "To be reviewed", "Work arrangement", req.arrangement,
                             "Employment type", req.employment_type])
    return {"title": title, "description": description, "location": location, "requirements": req.model_dump(), "status": "draft"}

