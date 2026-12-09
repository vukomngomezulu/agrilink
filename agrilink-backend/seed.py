from datetime import date
from app.database import SessionLocal, Base, engine, ensure_schema
from app import models, auth
from app.cleanup import purge_demo_farmer

Base.metadata.create_all(bind=engine)
ensure_schema(engine)
db = SessionLocal()

# v0.9.3: the old demo farmer (Nomsa Mthembu, farmer@example.com) has been removed.
# Take her out of databases seeded by older builds. Register a real farmer in the app.
if purge_demo_farmer(db):
    print("Removed old demo farmer farmer@example.com and her listings/orders")


def user(email, **kw):
    """Create the demo user if missing; also fills profile fields on older seeded rows."""
    u = db.query(models.User).filter(models.User.email == email).first()
    if u:
        for k, v in kw.items():
            if k != "password" and getattr(u, k, None) in (None, ""):
                setattr(u, k, v)
        return u, False
    password = kw.pop("password")
    u = models.User(email=email, hashed_password=auth.hash_password(password), **kw)
    db.add(u)
    db.commit()
    db.refresh(u)
    print(f"Created {email} / {password}")
    return u, True


admin, _ = user("admin@agrilink.co.za", password="admin123", name="Admin", first_name="Admin", last_name="User",
                username="admin", role="admin", verified="verified", email_verified=True)
buyer, _ = user("buyer@example.com", password="password123", name="Sipho Dlamini", first_name="Sipho",
                last_name="Dlamini", username="sipho", phone="083 555 0102",
                address="14 Marine Drive, Richards Bay", role="buyer", zone="Richards Bay", verified="verified", email_verified=True)
driver, _ = user("transport@example.com", password="password123", name="Bongani Phiri", first_name="Bongani",
                 last_name="Phiri", username="bongani", phone="084 555 0103", gender="Male", date_of_birth=date(1988, 1, 1), email_verified=True,
                 address="22 Harbour Road, Richards Bay", role="transport", zone="Richards Bay",
                 verified="verified", vehicle_reg="NP 12 AB GP", vehicle_type="Truck")

db.commit()
db.close()
print("\nSeed complete. Start the server with: python -m uvicorn app.main:app --port 8000")
from app import settings as _settings
if _settings.created_now:
    print("Created agrilink-backend/.env with a new secret key. To send real emails, open .env and fill in "
          "AGRILINK_SMTP_HOST and AGRILINK_SMTP_PASSWORD (your Resend API key) - see RUNNING.md.")
