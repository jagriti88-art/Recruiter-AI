"""Exercise migrations and the demo workflow against an isolated temporary database."""
import argparse
import os
import secrets
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lexical", action="store_true", help="Use the explicit offline lexical fallback")
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        database = (Path(directory) / "smoke.db").as_posix()
        os.environ["DATABASE_URL"] = "sqlite:///" + database
        os.environ["APP_ENV"] = "development"
        os.environ["JWT_SECRET"] = secrets.token_urlsafe(48)
        os.environ["MATCH_ENGINE"] = "lexical" if args.lexical else "sentence"
        from alembic import command
        from alembic.config import Config
        command.upgrade(Config("alembic.ini"), "head")
        from fastapi.testclient import TestClient
        from backend.app.main import app
        from backend.app.db import engine
        try:
            with TestClient(app) as client:
                password = secrets.token_urlsafe(24)
                registration = client.post("/auth/register", json={
                    "name": "Synthetic Owner", "organization": "Synthetic Workspace",
                    "email": "owner@example.test", "password": password})
                registration.raise_for_status()
                headers = {"Authorization": "Bearer " + registration.json()["token"]}
                seeded = client.post("/demo/seed", headers=headers)
                seeded.raise_for_status()
                job_id = seeded.json()["job_id"]
                for _ in range(2):
                    result = client.post(f"/jobs/{job_id}/match", headers=headers)
                    result.raise_for_status()
                    assert len(result.json()) == 60
                print(f"Migration, registration, 60 synthetic profiles and repeated {os.environ['MATCH_ENGINE']} matching passed.")
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
