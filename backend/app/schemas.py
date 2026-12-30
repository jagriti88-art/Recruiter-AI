from typing import Literal
from pydantic import BaseModel, Field, field_validator
from .sensitive import contains_sensitive


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=12, max_length=128)

    @field_validator("email")
    @classmethod
    def email_valid(cls, value):
        value = value.strip().lower()
        import re
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid email address")
        return value


class Register(Credentials):
    name: str = Field(min_length=1, max_length=120)
    organization: str = Field(min_length=1, max_length=160)


class Member(Credentials):
    name: str = Field(min_length=1, max_length=120)
    role: Literal["recruiter", "viewer"] = "recruiter"


class JobRequirements(BaseModel):
    required_skills: list[str] = Field(default_factory=list, max_length=100)
    preferred_skills: list[str] = Field(default_factory=list, max_length=100)
    min_experience: float | None = Field(default=None, ge=0, le=80)
    qualifications: list[str] = Field(default_factory=list, max_length=50)
    arrangement: Literal["remote", "hybrid", "onsite", "unspecified"] = "unspecified"
    employment_type: Literal["full-time", "part-time", "contract", "internship", "unspecified"] = "unspecified"

    @field_validator("required_skills", "preferred_skills", "qualifications")
    @classmethod
    def job_related_only(cls, values):
        if any(contains_sensitive(value) for value in values):
            raise ValueError("Use job-related skills and qualifications without sensitive characteristics")
        return values


class WorkEntry(BaseModel):
    title: str = Field(default="", max_length=160)
    company: str = Field(default="", max_length=160)
    dates: str = Field(default="", max_length=100)
    responsibilities: str = Field(default="", max_length=3000)


class CandidateDetails(BaseModel):
    work: list[WorkEntry] = Field(default_factory=list, max_length=50)
    education: list[str] = Field(default_factory=list, max_length=50)
    qualifications: list[str] = Field(default_factory=list, max_length=50)
    projects: list[str] = Field(default_factory=list, max_length=50)


class JobInput(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=10, max_length=30000)
    location: str = Field(default="", max_length=120)
    status: Literal["open", "closed", "draft"] = "open"
    requirements: JobRequirements | None = None


class CandidateInput(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    headline: str = Field(default="", max_length=160)
    email: str = Field(default="", max_length=254)
    location: str = Field(default="", max_length=120)
    experience: float | None = Field(default=None, ge=0, le=80)
    summary: str = Field(default="", max_length=30000)
    skills: list[str] = Field(default_factory=list, max_length=100)
    details: CandidateDetails | None = None

    @field_validator("skills")
    @classmethod
    def clean_skills(cls, value):
        if any(len(s.strip()) > 80 for s in value):
            raise ValueError("Skill names must be at most 80 characters")
        unique = {}
        for skill in value:
            if skill.strip():
                unique.setdefault(skill.strip().casefold(), skill.strip())
        return list(unique.values())


class Pair(BaseModel):
    job_id: str
    candidate_id: str


class ProfileUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    organization: str | None = Field(default=None, min_length=1, max_length=160)


class SearchInput(BaseModel):
    query: str = Field(min_length=2, max_length=5000)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


Stage = Literal["applied", "screening", "shortlisted", "interview", "offer", "hired", "rejected"]


class ApplicationInput(BaseModel):
    job_id: str
    candidate_id: str
    stage: Stage = "applied"
    tags: list[str] = Field(default_factory=list, max_length=30)


class NoteInput(BaseModel):
    body: str = Field(min_length=1, max_length=5000)
