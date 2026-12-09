"""Permanently delete a test/demo account and everything linked to it.

    python remove_user.py --email someone@example.com            (asks to confirm)
    python remove_user.py --email someone@example.com --yes
    docker compose exec api python remove_user.py --email someone@example.com --yes

For real users use the in-app "Delete my account" instead: that anonymises the
account and keeps order history, whereas this removes the rows outright.
"""
import argparse
import sys

from app.database import Base, SessionLocal, engine, ensure_schema
from app import models
from app.cleanup import purge_user


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--email", required=True)
    ap.add_argument("--yes", action="store_true", help="don't ask for confirmation")
    a = ap.parse_args()
    Base.metadata.create_all(bind=engine)
    ensure_schema(engine)
    db = SessionLocal()
    try:
        u = db.query(models.User).filter(models.User.email == a.email.strip().lower()).first()
        if not u:
            print(f"No user with email {a.email}")
            return 1
        if u.role == "admin":
            print("Refusing to delete an admin account with this tool.")
            return 1
        if not a.yes:
            ans = input(f"Permanently delete {u.name} <{u.email}> ({u.role}) and all their listings/orders? [y/N] ")
            if ans.strip().lower() not in ("y", "yes"):
                print("Cancelled.")
                return 1
        counts = purge_user(db, u)
        db.commit()
        print(f"Deleted {u.email}: {counts['products']} listings, {counts['orders']} orders, "
              f"{counts['notifications']} notifications.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
