"""Question model — a multiple-choice question attached to a concept.

correct_option stores 'a', 'b', 'c', or 'd'.
The API never returns correct_option or explanation to the client in the
content-browse endpoints; they are exposed only by the quiz engine (Phase 5).
"""

from sqlalchemy import Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    option_a: Mapped[str] = mapped_column(Text, nullable=False)
    option_b: Mapped[str] = mapped_column(Text, nullable=False)
    option_c: Mapped[str] = mapped_column(Text, nullable=False)
    option_d: Mapped[str] = mapped_column(Text, nullable=False)
    # correct_option and explanation are intentionally excluded from all
    # content-browse schemas; only the quiz router reads them.
    correct_option: Mapped[str] = mapped_column(
        Enum("a", "b", "c", "d", name="correct_option_enum"), nullable=False
    )
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str] = mapped_column(
        Enum("easy", "medium", "hard", name="difficulty_enum"),
        nullable=False,
        default="easy",
    )

    concept: Mapped["Concept"] = relationship("Concept", back_populates="questions")  # noqa: F821
