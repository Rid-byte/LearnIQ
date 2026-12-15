"""AttemptAnswer model — one row per question answered inside a quiz attempt.

selected_option is what the user chose (a/b/c/d).
is_correct is determined server-side at submit time by comparing
selected_option to Question.correct_option.
"""

from sqlalchemy import Boolean, Enum, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class AttemptAnswer(Base):
    __tablename__ = "attempt_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    attempt_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("quiz_attempts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # The option the user chose — same enum values as Question.correct_option.
    selected_option: Mapped[str] = mapped_column(
        Enum("a", "b", "c", "d", name="correct_option_enum"), nullable=False
    )
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)

    attempt: Mapped["QuizAttempt"] = relationship(  # noqa: F821
        "QuizAttempt", back_populates="answers"
    )
