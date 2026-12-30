from datetime import datetime, timedelta, timezone
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from backend.app.base import Base
from backend.app.models import Organization, Candidate, Audit
from scripts import retention


def test_retention_preview_and_scoped_delete(tmp_path, monkeypatch):
    engine = create_engine("sqlite:///" + (tmp_path / "retention.db").as_posix())
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    old = datetime.now(timezone.utc) - timedelta(days=100)
    with sessions() as db:
        a, b = Organization(name="A"), Organization(name="B")
        db.add_all([a, b])
        db.flush()
        db.add_all([Candidate(org_id=a.id, name="A", created_at=old),
                    Candidate(org_id=b.id, name="B", created_at=old)])
        db.commit()
        org_id = a.id
    monkeypatch.setattr(retention, "Session", sessions)
    monkeypatch.setattr("sys.argv", ["retention", "--org-id", org_id, "--days", "30"])
    retention.main()
    with sessions() as db:
        assert db.scalar(select(func.count()).select_from(Candidate)) == 2
    monkeypatch.setattr("sys.argv", ["retention", "--org-id", org_id, "--days", "30", "--apply"])
    retention.main()
    with sessions() as db:
        assert list(db.scalars(select(Candidate.name))) == ["B"]
        assert db.scalar(select(func.count()).select_from(Audit)) == 1
    engine.dispose()
