"""Content router — read-only browsing of concepts, segments, and question counts.

All endpoints require a valid JWT (login required). Correct answers are
never returned here; that is the quiz router's job.

is_locked is now computed per request using the user's mastery map.
Mastery is queried once and passed into the unlock helper — no N+1 queries.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import get_current_user
from app.models.concept import Concept
from app.models.user import User
from app.schemas.content import ConceptDetail, ConceptListItem, SegmentOut
from app.services.mastery import build_mastery_map, is_concept_unlocked

router = APIRouter(prefix="/concepts", tags=["content"])


def _prerequisite_ids(concept: Concept) -> list[int]:
    """Extract the list of prerequisite concept IDs from a loaded Concept."""
    return [cp.prerequisite_id for cp in concept.prerequisites]


@router.get("", response_model=list[ConceptListItem])
def list_concepts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConceptListItem]:
    """Return all concepts ordered by order_index, with is_locked per user.

    Mastery is loaded once; lock state is computed in Python.
    """
    concepts = (
        db.query(Concept)
        .options(joinedload(Concept.prerequisites))
        .order_by(Concept.order_index)
        .all()
    )

    # Single mastery query for this user — avoids N+1 as concepts grow.
    mastery_map = build_mastery_map(db, current_user.id)

    return [
        ConceptListItem(
            id=c.id,
            name=c.name,
            slug=c.slug,
            order_index=c.order_index,
            description=c.description,
            prerequisite_ids=_prerequisite_ids(c),
            is_locked=not is_concept_unlocked(c, mastery_map),
        )
        for c in concepts
    ]


@router.get("/{slug}", response_model=ConceptDetail)
def get_concept(
    slug: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConceptDetail:
    """Return full detail for one concept including segments, question count,
    and whether it is locked for the requesting user.
    """
    concept = (
        db.query(Concept)
        .options(
            joinedload(Concept.prerequisites),
            joinedload(Concept.segments),
            joinedload(Concept.questions),
        )
        .filter(Concept.slug == slug)
        .first()
    )

    if concept is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Concept '{slug}' not found.",
        )

    mastery_map = build_mastery_map(db, current_user.id)

    return ConceptDetail(
        id=concept.id,
        name=concept.name,
        slug=concept.slug,
        order_index=concept.order_index,
        description=concept.description,
        prerequisite_ids=_prerequisite_ids(concept),
        segments=[
            SegmentOut(
                id=s.id,
                title=s.title,
                youtube_id=s.youtube_id,
                start_sec=s.start_sec,
                end_sec=s.end_sec,
                order_index=s.order_index,
            )
            for s in concept.segments
        ],
        question_count=len(concept.questions),
        is_locked=not is_concept_unlocked(concept, mastery_map),
    )
