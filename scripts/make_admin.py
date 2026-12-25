import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select  # noqa: E402

from app.database import SessionLocal  # noqa: E402
from app.models.user import User  # noqa: E402

email = sys.argv[1].strip().lower() if len(sys.argv) > 1 else ""
db = SessionLocal()
user = db.scalar(select(User).where(User.email == email))
if user is None:
    print("No account with that email.")
    sys.exit(1)
user.role = "admin"
db.commit()
print("Done:", user.email, "is now an administrator")
