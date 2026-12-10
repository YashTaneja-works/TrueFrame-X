"""
database.py — Async SQLAlchemy database setup with SQLite.
Handles connection pooling and table creation on startup.
"""

from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from loguru import logger
import os

from config import settings


# ── Engine ────────────────────────────────────────────────────────────────────
# Ensure local data directory exists if using SQLite
if "sqlite" in settings.DATABASE_URL:
    os.makedirs(os.path.dirname(settings.SQLITE_PATH), exist_ok=True)
    connect_args = {"check_same_thread": False, "timeout": 30}
else:
    connect_args = {}

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    connect_args=connect_args,
)

if "sqlite" in settings.DATABASE_URL:
    # Concurrent frame uploads were failing with "database is locked"; WAL lets
    # readers and a writer coexist and busy_timeout makes writers wait, not fail.
    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragmas(dbapi_conn, _record):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA synchronous=NORMAL")
        cur.execute("PRAGMA busy_timeout=30000")
        cur.close()

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ── Base Model ─────────────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    pass


# ── Dependency ─────────────────────────────────────────────────────────────────
async def get_db() -> AsyncSession:
    """FastAPI dependency: yield an async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def create_tables():
    """Create all tables if they don't exist (called on startup)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_add_missing_columns)


def _add_missing_columns(sync_conn):
    """create_all never alters existing tables; add columns introduced after a DB was first created."""
    from sqlalchemy import inspect, text
    insp = inspect(sync_conn)
    wanted = {"detection_records": {"fake_type": "VARCHAR(20)", "ai_frame_score": "FLOAT"}}
    for table, cols in wanted.items():
        if not insp.has_table(table):
            continue
        have = {c["name"] for c in insp.get_columns(table)}
        for name, ddl in cols.items():
            if name not in have:
                sync_conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
                logger.info(f"DB migration: added {table}.{name}")
    logger.info("Database tables created/verified.")
