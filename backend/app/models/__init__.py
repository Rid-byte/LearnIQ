"""SQLAlchemy models.

Importing each model here registers it with Base.metadata so Alembic
can detect the tables and generate migrations automatically.
"""

from app.models.user import User  # noqa: F401
