import os
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR.parent / ".env")


class Base(DeclarativeBase):
    pass


def utc_now():
    """Return UTC as a naive datetime for SQLite storage."""
    return datetime.now(UTC).replace(tzinfo=None)


def make_engine(url):
    engine = create_engine(url, connect_args={"timeout": 15})

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    return engine


engine = make_engine(
    os.getenv("EVENTLY_DATABASE_URL") or f"sqlite:///{BACKEND_DIR / 'evently.sqlite3'}"
)
SessionLocal = sessionmaker(bind=engine)


def get_db():
    with SessionLocal() as session:
        yield session
