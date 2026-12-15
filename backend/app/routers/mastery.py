"""Mastery router.

GET /api/mastery — return mastery score, status and lock state for every
concept for the current user. Concepts the user has never attempted get a
null score and null status, but still have a correct is_locked value.
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import get_current_user
from app.models.concept import Concept
from app.models.user import User
from app.services.mastery import build_mastery_map, get_status, is_concept_unlocked

router = APIRouter(prefix="/mastery", tags=["mastery"])


class ConceptMasteryItem(BaseModel):
    """Mastery state for one concept, as seen by the requesting user."""

    concept_id: int
    concept_slug: str
    concept_name: str
    # score and status are null when the user has never attempted this concept.
    score: int | None
    status: str | None   # "weak" | "average" | "strong" | null
    is_locked: bool


@router.get("", response_model=list[ConceptMasteryItem])
def get_mastery(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConceptMasteryItem]:
    """Return mastery and lock state for every concept, ordered by order_index.

    Mastery map is queried once; unlock logic runs in Python — no N+1 queries.
    """
    concepts = (
        db.query(Concept)
        .options(joinedload(Concept.prerequisites))
        .order_by(Concept.order_index)
        .all()
    )

    mastery_map = build_mastery_map(db, current_user.id)

    result = []
    for concept in concepts:
        score = mastery_map.get(concept.id)
        result.append(
            ConceptMasteryItem(
                concept_id=concept.id,
                concept_slug=concept.slug,
                concept_name=concept.name,
                score=score,
                status=get_status(score) if score is not None else None,
                is_locked=not is_concept_unlocked(concept, mastery_map),
            )
        )
    return result
