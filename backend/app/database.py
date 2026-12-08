"""SQLAlchemy connection used by the rest of the backend.

Models are not defined yet (Phase 3). This module only opens a connection
and offers a session factory plus a one-line health check.
"""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

# pool_pre_ping runs a cheap check before using a pooled connection.
# MySQL closes idle connections, and without this the next request can fail.
# connect_timeout is a PyMySQL argument so a down database fails in a few
# seconds instead of hanging the health check.
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=3600,
    connect_args={"connect_timeout": 5},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Parent class for SQLAlchemy models added in later phases."""


def get_db() -> Generator[Session, None, None]:
    """Yield a session for one request, then always close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database() -> None:
    """Raise if MySQL does not answer. Callers decide the HTTP response."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
