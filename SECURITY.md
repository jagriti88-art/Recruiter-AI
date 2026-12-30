# Security and privacy

## Access controls

Registration creates an organization owner. Owners manage workspace settings and members. Recruiters can modify recruitment records. Viewers can read profiles and reports. Original resume downloads and mutations require recruiter or owner access. API authorization is enforced on the server using organization-scoped queries.

Passwords use Argon2. JWTs expire after eight hours and are invalidated by password changes. The browser stores tokens in session storage. Configure a strong random JWT secret and restrict CORS origins. Local logout removes the browser token; it does not revoke other sessions.

## Data handling

Uploads are limited to 5 MB, checked for supported signatures and parsed with bounded PDF page counts and DOCX archive expansion. Original bytes and extracted text are private database records. Duplicate files are detected by tenant-local SHA-256. Matching email addresses require human confirmation. No public file paths are exposed.

Audit events contain action and resource identifiers. Login attempts for known accounts, mutations and recruiter reviews are recorded. Request logs omit query strings and bodies. Sensitive endpoints have bounded per-process rate limits. The application provides security headers and CSV formula escaping.

Notice records document a notice version and delivery source entered by a recruiter. They do not establish consent or a legal basis. Retention settings are applied by an administrator using the retention CLI. Backups and external copies require separate handling.

## Before real customer data

Deploy behind TLS with managed secrets and database encryption. Add distributed edge rate limits, stronger session controls, email verification and password recovery. The per-process limiter uses the direct client address and may group traffic behind a proxy. Add malware scanning, secure object storage if needed, backup and restore testing, monitoring, incident response and independent security review. Review access, retention and audit policies with qualified counsel.

## Fairness and human review

Scores support human review. Explicit demographic fields, location and institution names are excluded from direct weighted scoring. Semantic evidence removes known identity fields and some sensitive text, but free text and skills can retain proxies. Models and recruiter-entered criteria can introduce bias. Evaluate performance and disparate impact for the intended use, review job relevance and provide a process for correction. The system does not automatically reject candidates based on scores. No legal compliance or bias-free performance is asserted.

