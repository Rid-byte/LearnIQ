"""Association table: a concept can require one or more prerequisite concepts.

concept_id      — the concept that has the requirement
prerequisite_id — the concept that must be completed first

Both columns together form the composite primary key, which prevents
duplicate rows and makes the constraint clear at the database level.
"""

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ConceptPrerequisite(Base):
    __tablename__ = "concept_prerequisites"

    concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), primary_key=True
    )
    prerequisite_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), primary_key=True
    )

    # Back-references so we can navigate from a Concept to its prereqs.
    concept: Mapped["Concept"] = relationship(  # noqa: F821
        "Concept", foreign_keys=[concept_id], back_populates="prerequisites"
    )
    prerequisite: Mapped["Concept"] = relationship(  # noqa: F821
        "Concept", foreign_keys=[prerequisite_id]
    )
