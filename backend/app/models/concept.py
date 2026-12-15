"""Concept model — one node in the DSA learning path.

A concept has an order (order_index), a URL-friendly slug, and an optional
description. Prerequisites are stored in a separate association table.
"""

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Concept(Base):
    __tablename__ = "concepts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # slug is used in URLs, e.g. /learn/linked-lists
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships used in queries; not exposed directly in API responses.
    segments: Mapped[list["Segment"]] = relationship(  # noqa: F821
        "Segment", back_populates="concept", order_by="Segment.order_index"
    )
    questions: Mapped[list["Question"]] = relationship(  # noqa: F821
        "Question", back_populates="concept"
    )
    prerequisites: Mapped[list["ConceptPrerequisite"]] = relationship(  # noqa: F821
        "ConceptPrerequisite",
        foreign_keys="ConceptPrerequisite.concept_id",
        back_populates="concept",
    )
