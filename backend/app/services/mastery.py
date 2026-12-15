"""Mastery service — all quiz scoring and unlock logic lives here.

The router calls these functions; it never makes the decisions itself.
All numeric thresholds are named constants in one place so changing
a threshold is a single-line edit.
"""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.concept import Concept
from app.models.mastery import Mastery

# ---------------------------------------------------------------------------
# Constants — change a number here and it takes effect everywhere.
# ---------------------------------------------------------------------------

# Mastery status boundaries (score is 0-100).
WEAK_THRESHOLD = 40        # below this → weak
STRONG_THRESHOLD = 70      # at or above this → strong; between → average

# A prerequisite concept needs at least this mastery score to unlock the next.
UNLOCK_THRESHOLD = 60

# Exponentially weighted average coefficients for mastery updates.
# new_mastery = EWA_OLD * old_score + EWA_NEW * quiz_percentage
EWA_OLD = 0.6
EWA_NEW = 0.4

# Maximum number of questions served per quiz sitting.
QUIZ_QUESTION_COUNT = 5


# ---------------------------------------------------------------------------
# Status helper
# ---------------------------------------------------------------------------

def get_status(score: int) -> str:
    """Return 'weak', 'average', or 'strong' for a given mastery score."""
    if score >= STRONG_THRESHOLD:
        return "strong"
    if score >= WEAK_THRESHOLD:
        return "average"
    return "weak"


# ---------------------------------------------------------------------------
# Mastery formula
# ---------------------------------------------------------------------------

def compute_new_mastery(old_score: int | None, quiz_pct: float) -> int:
    """Calculate updated mastery after a quiz attempt.

    If the user has no prior mastery (old_score is None), the quiz percentage
    becomes the starting score directly.
    Otherwise we blend old and new using the EWA coefficients.

    quiz_pct is 0-100 (e.g. 80.0 for 4/5 correct).
    Returns a rounded integer in the range 0-100.
    """
    if old_score is None:
        return round(quiz_pct)
    blended = EWA_OLD * old_score + EWA_NEW * quiz_pct
    return round(blended)


# ---------------------------------------------------------------------------
# Unlock logic
# ---------------------------------------------------------------------------

def build_mastery_map(db: Session, user_id: int) -> dict[int, int]:
    """Return {concept_id: score} for every mastery row this user has.

    Concepts the user has never attempted are simply absent from the map.
    Call this once per request and pass the result into is_concept_unlocked
    to avoid N+1 queries.
    """
    rows = db.query(Mastery).filter(Mastery.user_id == user_id).all()
    return {row.concept_id: row.score for row in rows}


def is_concept_unlocked(concept: Concept, mastery_map: dict[int, int]) -> bool:
    """Return True if the user may access this concept.

    Rules:
    - A concept with no prerequisites is always unlocked.
    - Any other concept requires every prerequisite to have a mastery score
      of at least UNLOCK_THRESHOLD.
    """
    if not concept.prerequisites:
        return True
    for cp in concept.prerequisites:
        prereq_score = mastery_map.get(cp.prerequisite_id, 0)
        if prereq_score < UNLOCK_THRESHOLD:
            return False
    return True


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def get_mastery_row(db: Session, user_id: int, concept_id: int) -> Mastery | None:
    """Fetch the mastery row for a user/concept pair, or None if not found."""
    return (
        db.query(Mastery)
        .filter(Mastery.user_id == user_id, Mastery.concept_id == concept_id)
        .first()
    )


def update_mastery(
    db: Session, user_id: int, concept_id: int, quiz_pct: float
) -> tuple[int | None, int]:
    """Upsert the mastery row and return (old_score, new_score).

    old_score is None when the user is attempting this concept for the
    first time (no prior mastery row exists).
    """
    row = get_mastery_row(db, user_id, concept_id)
    old_score = row.score if row is not None else None
    new_score = compute_new_mastery(old_score, quiz_pct)

    if row is None:
        row = Mastery(user_id=user_id, concept_id=concept_id, score=new_score)
        db.add(row)
    else:
        row.score = new_score
        row.updated_at = datetime.now(timezone.utc)

    db.flush()  # write to DB within the current transaction; caller commits.
    return old_score, new_score
