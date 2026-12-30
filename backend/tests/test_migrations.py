"""Verify upgrades preserve existing shortlist records in an isolated database."""
import os
import sqlite3
import subprocess
import sys


def test_legacy_shortlist_migration(tmp_path):
    path = tmp_path / "migration.db"
    env = {**os.environ, "DATABASE_URL": "sqlite:///" + path.as_posix()}
    def migrate(*args):
        subprocess.run([sys.executable, "-m", "alembic", *args], env=env, check=True, capture_output=True)
    migrate("upgrade", "0fc414a4dbcb")
    with sqlite3.connect(path) as db:
        db.execute("INSERT INTO organizations (id,name,created_at) VALUES ('o','Test','2025-01-01')")
        db.execute("INSERT INTO jobs (id,org_id,title,description,location,status,created_at) "
                   "VALUES ('j','o','Role','Description','','open','2025-01-01')")
        db.execute("INSERT INTO candidates (id,org_id,name,headline,email,location,summary,created_at) "
                   "VALUES ('c','o','Person','','','','','2025-01-01')")
        db.execute("INSERT INTO shortlists (id,org_id,job_id,candidate_id,created_at) "
                   "VALUES ('s','o','j','c','2025-01-01')")
    migrate("upgrade", "head")
    migrate("check")
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT job_id,candidate_id,stage FROM applications").fetchall() == [("j", "c", "shortlisted")]
        assert db.execute("SELECT COUNT(*) FROM shortlists").fetchone()[0] == 1

