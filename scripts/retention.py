"""Preview or apply candidate retention for one organization."""
import argparse
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from backend.app.db import Session
from backend.app.models import Organization, Candidate, Audit, Comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--org-id", required=True)
    parser.add_argument("--days", type=int, help="Override the workspace retention period")
    parser.add_argument("--apply", action="store_true", help="Permanently delete matching candidates")
    args = parser.parse_args()
    with Session() as db:
        org = db.get(Organization, args.org_id)
        if not org:
            parser.error("Organization not found")
        days = args.days if args.days is not None else (org.settings or {}).get("retention_days")
        if not days or not 1 <= days <= 36500:
            parser.error("Configure a retention period or supply --days between 1 and 36500")
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        candidates = list(db.scalars(select(Candidate).where(
            Candidate.org_id == args.org_id, Candidate.created_at < cutoff)))
        print(f"{len(candidates)} candidates older than {days} days.")
        if args.apply:
            ids = {c.id for c in candidates}
            for comparison in db.scalars(select(Comparison).where(Comparison.org_id == args.org_id)):
                if ids.intersection(comparison.candidate_ids):
                    db.delete(comparison)
            for candidate in candidates:
                db.add(Audit(org_id=args.org_id, actor_id="retention-cli",
                             action="candidate.retention_deleted", resource_id=candidate.id))
                db.delete(candidate)
            db.commit()
            print("Deletion applied.")
        else:
            print("Preview only. Use --apply to delete.")


if __name__ == "__main__":
    main()
