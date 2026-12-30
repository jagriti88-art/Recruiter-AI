# Promptly Recruiter AI

**Smarter hiring. Better matches.**

Promptly is a multi-workspace recruiting application for managing job descriptions, reviewing resumes, exploring candidate evidence and maintaining human-reviewed shortlists. Matching is decision support. Recruiters remain responsible for all hiring decisions.

## Architecture

- **Frontend** — React, TypeScript, Tailwind CSS and Vite. The responsive workspace includes an overview, jobs, candidate profiles, search, match evidence, comparison, shortlists, analytics and settings.
- **API** — FastAPI exposes authenticated REST endpoints and interactive documentation at `/docs`. SQLAlchemy stores organizations, users, jobs, candidates, skills, parsed resumes, matches, shortlists and audit events.
- **Database** — PostgreSQL in Compose, with Alembic migrations. Local development defaults to SQLite.
- **Matching** — Sentence Transformers encodes job and profile text. FAISS searches normalized vectors in an organization-local in-memory index. Candidate embeddings are cached in the database using a hash of the model revision and profile text.
- **Storage** — Resume text and reviewed fields are stored in the database. Original PDF and DOCX binaries are not retained.

## Windows setup

Install Python 3.12, Node.js 22.12 or newer, and Git. Internet access is needed for dependency installation and the first model download.

Run from the repository root in PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install torch==2.16.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install -c requirements.lock.txt -r requirements.txt
.\scripts\setup-env.ps1
python -m alembic upgrade head
Set-Location frontend
npm.cmd ci
Set-Location ..
```

The setup script creates a private `.env` with random local secrets and preserves an existing file. If script activation is restricted, use the virtual environment's Python executable directly. Do not commit `.env`.

Start the API in one PowerShell terminal.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --reload --port 8000
```

Start the frontend in a second terminal.

```powershell
Set-Location frontend
npm.cmd run dev
```

Open http://localhost:5173 and create a workspace. On the overview, select **Load synthetic demo** to create 60 fictional profiles and a sample job. Open **Match insights**, select the role and compute matches. Expand evidence, shortlist profiles and select two to four profiles for comparison. Upload a PDF or DOCX from **Candidates** to review extracted fields before saving.

The API documentation is available at http://localhost:8000/docs and health at http://localhost:8000/health.

## Docker Compose

Install and start Docker Desktop with Linux containers. From the repository root run the following commands.

```powershell
.\scripts\setup-env.ps1
docker compose config --quiet
docker compose up --build -d
docker compose ps
docker compose logs -f backend
```

Open http://localhost:8080. Compose starts PostgreSQL, runs migrations before starting the API, and serves the frontend through Nginx. The API is also available on loopback port 8000. The first match downloads the public model into the named model cache volume. Building images and downloading the model require network access.

```powershell
docker compose down
```

Named volumes retain database and model data. Removing volumes deletes persisted data. Back up the database before any volume removal.

## Configuration

Copy `.env.example` to inspect available settings or use the setup script to generate `.env`.

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Defaults to `sqlite:///./promptly.db`. Use a SQLAlchemy PostgreSQL URL for a local PostgreSQL server. |
| `JWT_SECRET` | Random secret of at least 32 characters. Required outside SQLite development. Without it, local development generates an ephemeral secret and sessions expire on restart. |
| `POSTGRES_PASSWORD` | URL-safe Compose database password. The setup script generates a hexadecimal value. |
| `APP_ENV` | Set to `production` to require an explicit secret. |
| `CORS_ORIGINS` | Comma-separated allowed browser origins. |
| `MATCH_ENGINE` | Defaults to `sentence`. Set to `lexical` for an explicitly limited offline fallback. |
| `PROMPTLY_EMBEDDING_MODEL` | Overrides the default Sentence Transformers model. Review its license before use. |
| `PROMPTLY_EMBEDDING_REVISION` | Optional model revision. The default model is pinned to a specific revision. |
| `VITE_API_URL` | Frontend API base URL at build time. Local development defaults to `http://localhost:8000`; the Compose build uses `/api`. |

The lexical fallback uses recognized skill, experience and location criteria and has no semantic similarity component. It is useful when model downloads are unavailable. Set `MATCH_ENGINE=lexical` in `.env` and restart the API or recreate the Compose backend. Model errors return HTTP 503 rather than silently changing scoring behavior.

## Matching and resume processing

The default engine combines semantic similarity, recognized skill coverage, stated experience and an explicitly configured job location. The base weights are 55%, 30%, 10% and 5% respectively. Criteria absent from the job are excluded and the remaining weights are normalized. Applicable criteria with missing candidate information receive zero contribution and show the missing evidence. Remote roles omit location. Scores are heuristics and are not calibrated probabilities.

The skill vocabulary is controlled in `backend/app/engine.py`. Experience extraction recognizes ranges and minimum years. Recruiters should verify requirements and profile evidence. Names, employer prestige, recruiter popularity and GitHub activity are not explicit scoring criteria. Unstructured text can still contain sensitive information or bias. Validate the model and criteria for the intended population before deployment.

Uploads accept text-based PDF and DOCX files up to 5 MB. The parser checks file signatures, limits PDF pages and DOCX archive expansion, and returns an extraction completeness indicator. Scanned PDFs require OCR before upload. The review form allows correction of extracted fields. Candidate deletion cascades to associated resumes, skills, matches and shortlist entries.

## Security and operations

Registration creates an organization and its owner. Owners can create recruiter and viewer accounts with initial passwords. Recruiters can manage recruiting records. Viewers can inspect records and search. API queries scope records to the authenticated organization. Passwords use Argon2, JWTs expire after eight hours, and password changes invalidate earlier tokens. The browser stores the token in session storage. Audit events record key mutations without storing passwords.

For internet-facing deployment, add TLS, managed secret rotation, distributed rate limiting, email verification and password recovery, stronger session controls, database backups, monitoring and incident response. Apply infrastructure upload limits and malware scanning. Establish retention periods and a deletion policy for audit records and backups. The application provides record deletion and audit foundations without an automatic retention scheduler. Assess privacy, employment law, accessibility, bias and security with qualified reviewers before processing real resumes.

An administrator can preview candidate retention for one organization using its `organization_id` from `/account`. The cutoff uses candidate creation time. The second command permanently deletes the matching records and their associated data. Review the preview and backups before applying it.

```powershell
python -m scripts.retention --org-id ORGANIZATION_ID --days 365
python -m scripts.retention --org-id ORGANIZATION_ID --days 365 --apply
```

For Compose, run the same command inside the backend container using `docker compose exec backend python -m scripts.retention` followed by the arguments.

## Tests and verification

```powershell
python -m pytest -q
python -m alembic check
python -m scripts.smoke_test --lexical
python -m scripts.smoke_test
Set-Location frontend
npm.cmd run test
npm.cmd run build
npm.cmd audit
Set-Location ..
```

The smoke test uses an isolated temporary SQLite database, applies migrations, registers a synthetic account, seeds 60 profiles and runs matching twice. The semantic version downloads the model on first use. Unit tests use a deterministic fake embedder or the lexical fallback.

During implementation, 12 Python tests and 5 frontend tests passed, the frontend production build succeeded, and npm audit reported zero vulnerabilities after dependency updates. A real MiniLM smoke test passed with 60 profiles and repeated matching. SQLite migrations, Alembic schema checks, Compose configuration and PostgreSQL offline migration SQL generation passed. Docker Desktop could not start in this environment, so container startup and live PostgreSQL migrations remain unverified. Browser connections to the local preview also timed out, preventing visual end-to-end verification.

## Project layout

```text
app.py                         ASGI entry point
backend/app/                   API, models, security, parsing and matching
backend/migrations/            Alembic environment and schema revisions
backend/tests/                 API, isolation, upload and matching tests
frontend/src/                  React application and frontend tests
frontend/Dockerfile            Production frontend image
src/                           Retained local embedding and FAISS utilities
scripts/                       Setup, index building and smoke tests
data/synthetic_candidates.json Deterministic fictional demo profiles
requirements.txt               Python direct dependencies
requirements.lock.txt          Cross-platform Python constraints
frontend/package-lock.json     Locked frontend dependencies
compose.yaml                   PostgreSQL, API and frontend services
```

The existing local synthetic CLI remains available through `python -m src.rank_candidates` and `python submit.py --jd path-to-job.docx`. The CLI index is separate from the multi-workspace database. `python -m scripts.build_index` rebuilds its local FAISS artifacts.

## Changes and provenance

The development branch retains the original embedding and FAISS utilities, synthetic generator and CLI workflow. The application now uses the FastAPI and React entry points. Historical company prestige, behavioral, honeypot and hardcoded scoring modules were removed because their criteria were unsuitable for the requested job-related matching. The Streamlit UI was replaced. Historical hackathon datasets, assets and precomputed vectors were removed from the working tree because their redistribution rights were unverified. They remain in the existing `hackathon-backup` branch and Git history. No branch was switched, committed or pushed.

See `LICENSES.md` for dependency and model license notes. The bundled demo profiles are generated from code in this repository. No paid API is required. Hosting, storage, compute and model downloads can still incur infrastructure costs.

See `CHANGES.md` for the file inventory relative to the current branch's original HEAD.

## Remaining limitations

This implementation needs production security review and operational hardening. Matching uses an in-memory FAISS index built per request and is intended for small workspaces. Large deployments should evaluate a persistent vector store, background workers, pagination and concurrency controls. Resume parsing is heuristic, scanned files need OCR, and ranking quality has not been independently validated. Subscription billing, SSO, email delivery and automated retention are not implemented. PostgreSQL and Docker runtime verification require a functioning Docker daemon or PostgreSQL installation.
