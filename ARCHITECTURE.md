# Architecture

## Components

- React and TypeScript use the FastAPI REST API. The workspace includes a paginated directory, job editor, resume review queue, pipeline, comparison, shortlists, reports and settings.
- SQLAlchemy persists tenant-scoped records in PostgreSQL under Compose or SQLite for local development. Alembic runs before the API starts. The workflow migration backfills existing shortlists as applications.
- Resume parsing runs locally with pypdf and python-docx. A database storage adapter retains original bytes and SHA-256 hashes privately. Existing resumes uploaded before the migration may have only extracted text.
- The matching engine uses a pinned MiniLM model and an organization-local FAISS index. Candidate embeddings are cached using the model revision and normalized evidence text. The lexical mode omits semantic scoring.
- Subscription entitlements have a local plan catalog. All catalog plans currently share features and no billing provider is connected.

## Scoring

Default relative weights are skills 40, experience 25, semantic similarity 25 and qualifications 10. Configure `SCORING_WEIGHTS` as JSON or use workspace preferences. Workspace settings take precedence. Available criteria are normalized to their total weight. Required and preferred skills split the skill weight 80/20 when both exist. Controlled aliases are defined in `backend/app/engine.py`. Qualifications use exact case-insensitive matching. Location is informational and has no scoring weight.

Experience uses the candidate's stated total years and requires recruiter verification of relevance. Semantic similarity is a text signal, not proof of competence. Missing evidence is excluded from the denominator; if no weighted evidence exists the result is marked unavailable. Stable candidate IDs break ties. Each result stores a version containing the weight configuration hash. Recruiter review records a decision and reason without automatically changing the pipeline.

## Data and operations

Every tenant query is scoped to the authenticated organization. Applications hold stage and tags per job/candidate pair. Notes, activity, audits and comparison snapshots are stored separately. Deleting a candidate removes dependent records and snapshots containing that candidate. The retention CLI supports reviewed deletion by creation date. See SECURITY.md for boundaries and deployment risks.

