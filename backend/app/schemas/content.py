"""Pydantic schemas for the content endpoints.

Rules enforced here:
- correct_option and explanation are NEVER included in any response schema.
  Those fields exist on the Question model but are only read by the quiz
  router (Phase 5), never by these content endpoints.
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
    # List of concept IDs that must be completed before this one unlocks.
    prerequisite_ids: list[int]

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
    # Count only — the actual questions (with answers) are served by the quiz router.
    question_count: int

    model_config = {"from_attributes": True}
