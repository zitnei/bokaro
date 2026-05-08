"""One-shot admin seeder.

Usage:
    python -m scripts.seed_admin --email admin@example.com --username admin --password StrongPass123
"""

import argparse
import sys
from pathlib import Path

# Make `app.*` importable when run as a script
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.core.database import SessionLocal, Base, engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--username", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--role", default="admin", choices=["user", "premium", "admin"])
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        existing = db.query(User).filter(User.email == args.email).first()
        if existing:
            print(f"User already exists: {existing.username} role={existing.role.value}")
            existing.role = UserRole(args.role)
            existing.hashed_password = hash_password(args.password)
            db.commit()
            print("Updated password and role.")
            return 0

        user = User(
            email=args.email,
            username=args.username,
            hashed_password=hash_password(args.password),
            role=UserRole(args.role),
            is_active=True,
        )
        db.add(user)
        db.commit()
        print(f"Created {args.role}: {user.email} (id={user.id})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
