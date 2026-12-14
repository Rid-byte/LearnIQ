"""User model — maps to the `users` table.

Columns match the schema in PROJECT_BRIEF.md §5.
The password is never stored in plain text; auth_service hashes it first.
"""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    # role is either "student" or "admin"; everyone signs up as "student"
    role: Mapped[str] = mapped_column(
        Enum("student", "admin", name="user_role"), nullable=False, default="student"
    )
    has_completed_assessment: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
