"""One-time public-server admin bootstrap. Interactive: never use demo passwords.

Run via: docker compose -f docker-compose.prod.yml exec api python create_admin.py
"""
import getpass
import sys
from app.database import SessionLocal, Base, engine, ensure_schema
from app import models, auth


def main():
    Base.metadata.create_all(bind=engine)
    ensure_schema(engine)
    email = input("Administrator email address: ").strip().lower()
    if not email or "@" not in email or any(c.isspace() for c in email):
        sys.exit("Invalid email address")
    password = getpass.getpass("Strong admin password (not echoed): ")
    verify = getpass.getpass("Confirm admin password: ")
    if password != verify:
        sys.exit("Passwords do not match")
    if len(password) < 12 or len(password.encode("utf-8")) > 72:
        sys.exit("Password must contain at least 12 characters and at most 72 UTF-8 bytes")
    db = SessionLocal()
    try:
        u = db.query(models.User).filter(models.User.email == email).first()
        if u and u.role != "admin":
            sys.exit("That email belongs to a non-admin account; no changes made")
        if u is None:
            u = models.User(
                name="AgriLink Administrator", first_name="AgriLink", last_name="Administrator",
                email=email, hashed_password=auth.hash_password(password), role="admin",
                verified="verified", email_verified=True,
            )
            db.add(u)
            action = "created"
        else:
            u.hashed_password = auth.hash_password(password)
            u.verified = "verified"
            u.email_verified = True
            u.session_version = (u.session_version or 0) + 1
            action = "updated"
        db.commit()
        print("Administrator", action, "successfully for", email)
        print("Enable email-based 2FA in the admin account settings after testing SMTP.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
