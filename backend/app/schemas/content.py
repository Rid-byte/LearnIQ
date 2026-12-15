"""Pydantic schemas for the content endpoints.

Rules enforced here:
- correct_option and explanation are NEVER included in any response schema.
  Those fields exist on the Question model but are only read by the quiz
  router, never by these content endpoints.
- is_locked is computed server-side from the user's mastery map and the
  concept's prerequisites; it is never stored on the concept row itself.
- model_config from_attributes=True lets Pydantic read SQLAlchemy ORM objects
  directly without manually converting to dicts.
"""

from pydantic import BaseModel


class SegmentOut(BaseModel):
    id: int
    title: str
    youtube_id: str
    start_sec: int
    end_sec: int | None
    order_index: int

    model_config = {"from_attributes": True}


class ConceptListItem(BaseModel):
    """Returned by GET /api/concepts — one item per concept."""

    id: int
    name: str
    slug: str
    order_index: int
    description: str | None
    prerequisite_ids: list[int]
    # True when the user may access this concept (all prerequisites met).
    # False when at least one prerequisite is below UNLOCK_THRESHOLD.
    is_locked: bool

    model_config = {"from_attributes": True}


class ConceptDetail(BaseModel):
    """Returned by GET /api/concepts/{slug} — full detail for one concept."""

    id: int
    name: str
    slug: str
    order_index: int
    description: str | None
    prerequisite_ids: list[int]
    segments: list[SegmentOut]
    question_count: int
    is_locked: bool

    model_config = {"from_attributes": True}
