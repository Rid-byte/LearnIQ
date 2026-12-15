"""Segment model — a single YouTube clip attached to a concept.

youtube_id is the 11-character video ID (the part after ?v=).
start_sec and end_sec are in seconds; end_sec may be NULL if the clip
should play to the natural end of the video.
"""

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Segment(Base):
    __tablename__ = "segments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    # Placeholder IDs start with "REPLACE_ME_"; the frontend shows a message
    # for those instead of rendering a broken embed.
    youtube_id: Mapped[str] = mapped_column(String(20), nullable=False)
    start_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    end_sec: Mapped[int | None] = mapped_column(Integer, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    concept: Mapped["Concept"] = relationship("Concept", back_populates="segments")  # noqa: F821
