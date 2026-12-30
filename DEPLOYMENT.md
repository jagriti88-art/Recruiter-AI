# Deployment guide

## Local Compose

Install Docker Desktop with Linux containers. From PowerShell in the repository root run

```powershell
.\scripts\setup-env.ps1
docker compose config --quiet
docker compose up --build -d --wait
docker compose ps
docker compose logs --tail 50 backend
```

Open http://localhost:8080. The API is available at http://localhost:8000/docs and /health. The backend runs Alembic migrations before serving. Named volumes preserve PostgreSQL data and the model cache. The initial semantic match downloads the pinned public model and requires network access.

```powershell
docker compose exec backend alembic check
docker compose down
```

Avoid `down -v` unless you intend to delete persistent data. Back up and test restoration before upgrading. The setup script retains an existing .env.

## Production preparation

Use a managed PostgreSQL instance with restricted credentials, encrypted backups and tested recovery. Terminate TLS at a trusted ingress. Configure origins and a managed JWT secret, and restrict API exposure. Run migrations as a controlled release step when deploying multiple replicas. Configure distributed rate limiting, log collection, alerts and resource limits.

Resume bytes currently reside in PostgreSQL. An object-storage adapter can be introduced behind the storage boundary after configuring private access and lifecycle controls. Run retention previews and approved deletions on an operational schedule. Review SECURITY.md and LICENSES.md before accepting real data. This repository does not provision cloud services or process payments.

