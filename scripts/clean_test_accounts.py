import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

if os.environ.get("DATABASE_URL"):
    print("DATABASE_URL is set in this tab. Close it and open a new tab.")
    sys.exit(1)

from sqlalchemy import func, select  # noqa: E402

from app.database import SessionLocal  # noqa: E402
from app.models.user import User  # noqa: E402
from app.routers.profile import _delete_everything  # noqa: E402

KEEP = {"demo@example.com"}

db = SessionLocal()
found = list(db.scalars(select(User).where(User.email.like("%@example.com"), User.role != "admin")))
doomed = [u for u in found if u.email not in KEEP]
total = db.scalar(select(func.count()).select_from(User))
print(f"{len(doomed)} test accounts (@example.com) will be deleted, out of {total} accounts.")
if input("Type yes to delete them: ").strip().lower() != "yes":
    print("Nothing deleted.")
    sys.exit(0)

deleted = 0
for user in doomed:
    try:
        for path in _delete_everything(db, user):
            try:
                os.remove(path)
            except OSError:
                pass
        deleted += 1
    except Exception:
        db.rollback()
print(f"Deleted {deleted} accounts.")
