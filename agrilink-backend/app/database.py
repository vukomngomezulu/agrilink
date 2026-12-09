from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

import os

# Defaults to the local SQLite file. Set AGRILINK_DATABASE_URL to point at
# another database (e.g. postgresql+psycopg2://user:pass@host/agrilink) for a
# multi-process deployment; SQLite-only options are applied only for SQLite.
SQLALCHEMY_DATABASE_URL = os.getenv("AGRILINK_DATABASE_URL", "sqlite:///./agrilink.db")
_is_sqlite = SQLALCHEMY_DATABASE_URL.startswith("sqlite")

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False} if _is_sqlite else {},
    pool_pre_ping=not _is_sqlite,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema(bind=None):
    """`create_all` creates missing TABLES but never adds new COLUMNS to a
    table that already exists, so an agrilink.db created by an earlier build
    would crash on the new profile/order fields. This adds any missing
    columns in place (SQLite only), so upgrading needs no manual migration."""
    from sqlalchemy import inspect, text
    bind = bind or engine
    insp = inspect(bind)
    with bind.begin() as conn:
        for table in Base.metadata.sorted_tables:
            if not insp.has_table(table.name):
                continue
            existing = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name in existing:
                    continue
                coltype = col.type.compile(bind.dialect)
                conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {coltype}'))
        # SQLite can't add a UNIQUE column in place, so enforce it with an index
        if insp.has_table("users"):
            conn.execute(text('CREATE UNIQUE INDEX IF NOT EXISTS ux_users_username ON users(username)'))
