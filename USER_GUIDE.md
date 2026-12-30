# User guide

## Get started

Create a workspace from the landing page. Registration creates the owner and organization. In Settings, review the organization name, members and recruitment preferences. Create an open job with required and preferred skills, minimum experience and job-relevant qualifications. The draft assistant produces editable text from your inputs.

## Screen and review

Open Resume screening and select PDF, DOCX or UTF-8 TXT files. Each file is parsed independently. Review and correct extracted fields before saving. Exact file duplicates are skipped. A matching email requires explicit confirmation. Scanned PDFs require OCR before upload. Extraction completeness is a field-presence indicator, not accuracy.

## Manage candidates

Search the candidate directory by name, skill, role or location. Filter by job and stage. The natural-language interpreter recognizes controlled skills and minimum years and displays the applied filters. Open a profile to review files, notes, activity, applications and job matches. Record a privacy notice only after it has been provided.

## Match and decide

Open Match insights, choose a job and compute matches. Expand evidence to inspect missing information and record a recruiter review. Compare two to four candidates after computing matches. Save a comparison snapshot for later API retrieval. Use Pipeline to add candidates, change stages and edit tags. Shortlists can be filtered by job and exported to CSV.

## Reports and administration

Dashboard and Analytics show stored application and match data. Date filters apply to application creation dates and stage metrics. CSV exports include all dates. Owners can configure scoring weights, pipeline order and retention days in Settings. Weight changes take effect on recomputation. Account password changes invalidate earlier tokens.

## Retention

An administrator can preview candidates older than the configured period using the CLI. The cutoff uses creation time. Run from the repository root or inside the backend container

```powershell
docker compose exec backend python -m scripts.retention --org-id ORGANIZATION_ID
docker compose exec backend python -m scripts.retention --org-id ORGANIZATION_ID --apply
```

Supply `--days 365` to override the policy. Review backups and the preview before applying permanent deletion. Retention does not run automatically.

