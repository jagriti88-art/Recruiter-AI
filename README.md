# Promptly Recruiter AI

Promptly is a multi-organization recruiting workspace for reviewing resumes, comparing job-related evidence and managing applications. Recruiters make all hiring decisions.

## Run with Docker Compose

Install Docker Desktop with Linux containers. From the repository root in PowerShell

~~~powershell
.\scripts\setup-env.ps1
docker compose config --quiet
docker compose up --build -d --wait
docker compose ps
~~~

Open http://localhost:8080. API documentation is available at http://localhost:8000/docs. Compose runs PostgreSQL migrations before starting the API. The first semantic match downloads the pinned model into a persistent cache. Use `MATCH_ENGINE=lexical` in .env for the offline fallback.

The setup script preserves an existing .env. Keep secrets private. To stop services without deleting data

~~~powershell
docker compose down
~~~

## Local development

Install Python 3.12 and Node.js 22.12 or newer. From the repository root

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install torch==2.16.0+cpu --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -c requirements.lock.txt -r requirements.txt
.\scripts\setup-env.ps1
.\.venv\Scripts\python.exe -m alembic upgrade head
Set-Location frontend
npm.cmd ci
Set-Location ..
~~~

Start the API and frontend in separate terminals

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --reload --port 8000 --no-access-log
~~~

~~~powershell
Set-Location frontend
npm.cmd run dev
~~~

Open http://localhost:5173. Local development defaults to SQLite unless DATABASE_URL is configured.

## Product workflow

Register a workspace, create a job and upload PDF, DOCX or UTF-8 TXT resumes. Review extracted fields before saving. Compute matches, inspect evidence and missing information, compare candidates and manage the pipeline. The dashboard and analytics use stored records. An empty owner workspace can load 60 clearly synthetic demo profiles.

See [USER_GUIDE.md](USER_GUIDE.md) for the workflow and [ARCHITECTURE.md](ARCHITECTURE.md) for scoring and data design.

## Verification

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m scripts.smoke_test --lexical
.\.venv\Scripts\python.exe -m scripts.smoke_test
Set-Location frontend
npm.cmd test
npm.cmd run build
Set-Location ..
docker compose exec backend alembic check
~~~

Smoke tests use an isolated temporary database. Semantic smoke testing requires the model cache or network access.

## Configuration and operations

See .env.example for environment settings. JWT_SECRET must contain at least 32 characters when configured. Compose requires POSTGRES_PASSWORD and JWT_SECRET. DATABASE_URL selects the database. CORS_ORIGINS controls allowed origins for the API. MATCH_ENGINE selects sentence or lexical mode. SCORING_WEIGHTS accepts a JSON object of relative criterion weights. Workspace preferences take precedence. PROMPTLY_EMBEDDING_MODEL and PROMPTLY_EMBEDDING_REVISION override the model.

Read [DEPLOYMENT.md](DEPLOYMENT.md), [SECURITY.md](SECURITY.md) and [LICENSES.md](LICENSES.md) before deploying. This is a local, production-oriented foundation. Internet-facing operation requires additional controls and review. Billing and automatic retention scheduling are not connected.

## Layout

- backend/app contains API routes, authorization, parsing, scoring and storage.
- backend/migrations contains Alembic revisions.
- frontend/src contains workspace screens and tests.
- scripts contains environment setup, smoke tests and retention tools.
