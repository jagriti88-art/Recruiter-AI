"""Preview or apply candidate retention for one organization."""
import argparse
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from backend.app.db import Session
from backend.app.models import Organization, Candidate, Audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--org-id", required=True)
    parser.add_argument("--days", required=True, type=int)
    parser.add_argument("--apply", action="store_true", help="Permanently delete matching candidates")
    args = parser.parse_args()
    if args.days < 1:
        parser.error("--days must be positive")
    cutoff = datetime.now(timezone.utc) - timedelta(days=args.days)
    with Session() as db:
        if not db.get(Organization, args.org_id):
            parser.error("Organization not found")
        candidates = list(db.scalars(select(Candidate).where(
            Candidate.org_id == args.org_id, Candidate.created_at < cutoff)))
        print(f"{len(candidates)} candidates older than {args.days} days.")
        if args.apply:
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
