# Product transformation

The workspace includes structured job requirements and resume review, paginated candidate search, persistent pipeline stages and tags, notes, activity, comparison snapshots, recruiter reviews, reporting and workspace preferences. The workflow migration preserves existing shortlists as applications.

Scoring uses configurable, versioned weights with explicit missing evidence. Private resume originals are retained for new uploads. Security controls include tenant-scoped routes, role checks, upload limits, per-process rate limits and audit events.

Deployment and operational guidance is in DEPLOYMENT.md, SECURITY.md, ARCHITECTURE.md and USER_GUIDE.md. The historical inventory below describes the earlier checkpoint.

# Working tree file inventory

This inventory compares the working tree with the original HEAD. It includes changes already present when work began.

## Modified and removed files

- Modified `.gitignore`
- Modified `README.md`
- Modified `app.py`
- Removed `assets/Recruiter.json`
- Removed `assets/loading bar.json`
- Removed `assets/styles.css`
- Removed `data/README.docx`
- Removed `data/candidate_schema.json`
- Removed `data/job_description.docx`
- Removed `data/redrob_signals_doc.docx`
- Removed `data/sample_candidates.json`
- Removed `data/sample_submission.csv`
- Removed `data/submission_metadata_template.yaml`
- Removed `data/submission_spec.docx`
- Removed `data/validate_submission.py`
- Removed `models/candidate_embeddings.npy`
- Removed `src/company_score.py`
- Modified `src/embeddings.py`
- Removed `src/experience_score.py`
- Removed `src/explainer.py`
- Modified `src/faiss_index.py`
- Modified `src/final_ranker.py`
- Modified `src/generate_embeddings.py`
- Removed `src/honeypot_detector.py`
- Modified `src/hybrid_ranker.py`
- Removed `src/jd_analyzer.py`
- Modified `src/jd_parser.py`
- Removed `src/preprocess.py`
- Modified `src/rank_candidates.py`
- Modified `src/read_jd.py`
- Removed `src/rule_score.py`
- Removed `src/scoring.py`
- Modified `src/search.py`
- Removed `src/ui.py`
- Modified `submit.py`

## New files

- `.gitattributes`
- `test-data/backend-engineer.txt`
- `test-data/frontend-engineer.txt`
- `test-data/avery-rowan.docx`
- `test-data/morgan-vale.docx`
- `test-data/riley-finch.docx`
- `test-data/jordan-wren.docx`
- `output/pdf/taylor-ash-data-engineer.pdf`
- `.dockerignore`
- `.env.example`
- `CHANGES.md`
- `Dockerfile`
- `LICENSES.md`
- `alembic.ini`
- `backend/__init__.py`
- `backend/app/__init__.py`
- `backend/app/base.py`
- `backend/app/config.py`
- `backend/app/db.py`
- `backend/app/engine.py`
- `backend/app/main.py`
- `backend/app/models.py`
- `backend/app/resumes.py`
- `backend/app/schemas.py`
- `backend/app/security.py`
- `backend/app/upload_limits.py`
- `backend/migrations/env.py`
- `backend/migrations/script.py.mako`
- `backend/migrations/versions/0fc414a4dbcb_initial_tenant_scoped_recruiting_schema.py`
- `backend/tests/test_api.py`
- `backend/tests/test_retention.py`
- `compose.yaml`
- `data/synthetic_candidates.json`
- `frontend/Dockerfile`
- `frontend/index.html`
- `frontend/nginx.conf`
- `frontend/package-lock.json`
- `frontend/package.json`
- `frontend/postcss.config.cjs`
- `frontend/src/api.test.ts`
- `frontend/src/api.ts`
- `frontend/src/components.tsx`
- `frontend/src/forms.tsx`
- `frontend/src/insights.tsx`
- `frontend/src/landing.tsx`
- `frontend/src/main.tsx`
- `frontend/src/pages.tsx`
- `frontend/src/styles.css`
- `frontend/src/workspace.test.tsx`
- `frontend/src/workspace.tsx`
- `frontend/tailwind.config.cjs`
- `frontend/tsconfig.json`
- `frontend/vite.config.ts`
- `requirements.lock.txt`
- `requirements.txt`
- `scripts/__init__.py`
- `scripts/build_index.py`
- `scripts/retention.py`
- `scripts/setup-env.ps1`
- `scripts/smoke_test.py`
- `src/candidate_data.py`
- `src/generate_synthetic_candidates.py`
- `src/index_store.py`
- `tests/test_foundation.py`
