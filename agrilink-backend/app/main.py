import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import engine as db_engine, Base, ensure_schema
from .routers import (auth_router, products_router, orders_router, deliveries_router, admin_router,
                      payments_router, farmers_router, account_router, messages_router, realtime_router)
from . import scheduler, realtime
from .database import SessionLocal

Base.metadata.create_all(bind=db_engine)
ensure_schema(db_engine)   # add any columns an older agrilink.db is missing

app = FastAPI(title="AgriLink API", version="0.9.3")

# CORS: a specific allow-list, not "*". "allow_origins=['*'] with
# allow_credentials=True" is both invalid per the CORS spec and wide open.
# Override the list with AGRILINK_ORIGINS (comma-separated) for deployment.
_default_origins = [
    "http://localhost:5000", "http://127.0.0.1:5000",
    "http://localhost:8000", "http://127.0.0.1:8000",
]
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("AGRILINK_ORIGINS", "").split(",") if o.strip()] or _default_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth_router.router)
app.include_router(products_router.router)
app.include_router(orders_router.router)
app.include_router(deliveries_router.router)
app.include_router(admin_router.router)
app.include_router(payments_router.router)
app.include_router(farmers_router.router)
app.include_router(account_router.router)
app.include_router(messages_router.router)
app.include_router(realtime_router.router)


@app.on_event("startup")
def announce_settings():
    """Say where settings came from and whether email will really be sent."""
    from .settings import startup_summary
    print(startup_summary(), flush=True)


@app.on_event("startup")
async def register_event_loop():
    """Give the realtime pub/sub the running loop so sync handlers can push
    SSE events from the request thread."""
    import asyncio
    realtime.set_loop(asyncio.get_running_loop())


@app.on_event("startup")
def remove_old_demo_farmer():
    """v0.9.3: the seeded demo farmer "Nomsa Mthembu" (farmer@example.com) is no
    longer part of AgriLink. Remove her - and her listings and orders - from
    databases created by older builds. Does nothing once she is gone."""
    from .cleanup import purge_demo_farmer
    db = SessionLocal()
    try:
        counts = purge_demo_farmer(db)
        if counts:
            print(f"[agrilink] removed demo farmer farmer@example.com (Nomsa Mthembu): "
                  f"{counts['products']} listings, {counts['orders']} orders", flush=True)
    except Exception as exc:          # never block start-up on clean-up
        db.rollback()
        print("[agrilink] demo farmer clean-up skipped:", exc, flush=True)
    finally:
        db.close()


@app.on_event("startup")
def start_order_sweep():
    """Enforce the order time limits (unpaid expiry, farmer and driver reminders, driver
    auto-cancel + refund) - see app/scheduler.py."""
    scheduler.start_background_sweep(SessionLocal)


@app.get("/")
def root():
    return {"status": "AgriLink API running", "scope": "KwaZulu-Natal"}
