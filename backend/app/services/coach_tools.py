"""Coach tool functions — called both by the Gemini agent loop and the fallback.

SECURITY RULES (enforced here, not in the router):
- user_id always comes from the authenticated session, never from LLM arguments.
- Every concept_slug the LLM supplies is validated against the database before use.
- Every segment_id is validated and confirmed to belong to the stated concept.
- Numbers are range-checked.
- Anything that fails validation raises ValueError; the agent loop catches it
  and feeds the error back to the LLM as a tool result rather than crashing.
"""

from sqlalchemy.orm import Session, joinedload

from app.models.attempt_answer import AttemptAnswer
from app.models.concept import Concept
from app.models.concept_prerequisite import ConceptPrerequisite
from app.models.mastery import Mastery
from app.models.question import Question
from app.models.quiz_attempt import QuizAttempt
from app.models.segment import Segment
from app.models.study_plan import StudyPlan
from app.services.mastery import UNLOCK_THRESHOLD, build_mastery_map, get_status, is_concept_unlocked

# Maximum length for a step reason string (chars). Longer strings are trimmed.
_MAX_REASON_LEN = 200
# Maximum steps in a saved plan.
_MAX_STEPS = 5
# Valid step types.
_VALID_STEP_TYPES = {"watch_clip", "retake_quiz", "revise"}


# ---------------------------------------------------------------------------
# Helper: load a concept or raise ValueError
# ---------------------------------------------------------------------------

def _get_concept(db: Session, slug: str) -> Concept:
    concept = (
        db.query(Concept)
        .options(joinedload(Concept.prerequisites))
        .filter(Concept.slug == slug)
        .first()
    )
    if concept is None:
        raise ValueError(f"Unknown concept slug: '{slug}'")
    return concept


# ---------------------------------------------------------------------------
# Tool 1: get_mastery
# ---------------------------------------------------------------------------

def get_mastery(db: Session, user_id: int) -> list[dict]:
    """Return mastery score, status, and lock state for every concept.

    Used by the agent to understand the student's overall state before
    deciding which concept to focus on.
    """
    concepts = (
        db.query(Concept)
        .options(joinedload(Concept.prerequisites))
        .order_by(Concept.order_index)
        .all()
    )
    mastery_map = build_mastery_map(db, user_id)

    result = []
    for c in concepts:
        score = mastery_map.get(c.id)
        result.append({
            "concept_id": c.id,
            "concept_slug": c.slug,
            "concept_name": c.name,
            "score": score,
            "status": get_status(score) if score is not None else None,
            "is_locked": not is_concept_unlocked(c, mastery_map),
        })
    return result


# ---------------------------------------------------------------------------
# Tool 2: get_recent_mistakes
# ---------------------------------------------------------------------------

def get_recent_mistakes(db: Session, user_id: int, concept_slug: str) -> list[dict]:
    """Return up to 10 recent wrong answers for a concept.

    Returns question text and difficulty only — no correct answers.
    Validates that concept_slug exists before querying.
    """
    concept = _get_concept(db, concept_slug)

    # Get the 3 most recent attempts for this user+concept.
    recent_attempts = (
        db.query(QuizAttempt)
        .filter(
            QuizAttempt.user_id == user_id,
            QuizAttempt.concept_id == concept.id,
        )
        .order_by(QuizAttempt.created_at.desc())
        .limit(3)
        .all()
    )

    if not recent_attempts:
        return []

    attempt_ids = [a.id for a in recent_attempts]

    wrong_answers = (
        db.query(AttemptAnswer)
        .join(Question, AttemptAnswer.question_id == Question.id)
        .filter(
            AttemptAnswer.attempt_id.in_(attempt_ids),
            AttemptAnswer.is_correct == False,  # noqa: E712
        )
        .limit(10)
        .all()
    )

    seen_question_ids: set[int] = set()
    result = []
    for aa in wrong_answers:
        if aa.question_id in seen_question_ids:
            continue
        seen_question_ids.add(aa.question_id)
        q = db.query(Question).filter(Question.id == aa.question_id).first()
        if q:
            result.append({
                "question_id": q.id,
                "question_text": q.question_text,
                "difficulty": q.difficulty,
                # deliberately no correct_option or explanation
            })
    return result


# ---------------------------------------------------------------------------
# Tool 3: trace_prerequisites
# ---------------------------------------------------------------------------

def trace_prerequisites(db: Session, user_id: int, concept_slug: str) -> dict:
    """Walk the prerequisite chain backwards from concept_slug.

    Returns:
    - chain: list of {slug, name, score, status} from root to target
    - weakest_slug: the slug of the concept with the lowest mastery in the chain
      (this is the root cause the agent should address first)
    """
    concept = _get_concept(db, concept_slug)
    mastery_map = build_mastery_map(db, user_id)

    # Collect all concepts so we can build lookup maps.
    all_concepts = db.query(Concept).all()
    id_to_concept = {c.id: c for c in all_concepts}
    all_edges = db.query(ConceptPrerequisite).all()
    prereq_map: dict[int, list[int]] = {}
    for edge in all_edges:
        prereq_map.setdefault(edge.concept_id, []).append(edge.prerequisite_id)

    # DFS to collect the full chain.
    chain_ids: list[int] = []
    visited: set[int] = set()

    def _walk(cid: int) -> None:
        if cid in visited:
            return
        visited.add(cid)
        for prereq_id in prereq_map.get(cid, []):
            _walk(prereq_id)
        chain_ids.append(cid)  # post-order: root first

    _walk(concept.id)

    chain = []
    weakest_id = concept.id
    weakest_score = mastery_map.get(concept.id, 0)

    for cid in chain_ids:
        c = id_to_concept[cid]
        score = mastery_map.get(cid)
        effective_score = score if score is not None else 0
        chain.append({
            "slug": c.slug,
            "name": c.name,
            "score": score,
            "status": get_status(effective_score),
        })
        if effective_score < weakest_score:
            weakest_id = cid
            weakest_score = effective_score

    return {
        "chain": chain,
        "weakest_slug": id_to_concept[weakest_id].slug,
        "weakest_score": weakest_score,
    }


# ---------------------------------------------------------------------------
# Tool 4: find_video_segment
# ---------------------------------------------------------------------------

def find_video_segment(db: Session, concept_slug: str) -> list[dict]:
    """Return real (non-placeholder) video segments for a concept.

    Clips whose youtube_id starts with 'REPLACE_ME' are silently skipped.
    Validates that concept_slug exists.
    """
    concept = _get_concept(db, concept_slug)

    segments = (
        db.query(Segment)
        .filter(
            Segment.concept_id == concept.id,
            ~Segment.youtube_id.startswith("REPLACE_ME"),
        )
        .order_by(Segment.order_index)
        .all()
    )

    return [
        {
            "segment_id": s.id,
            "title": s.title,
            "youtube_id": s.youtube_id,
            "start_sec": s.start_sec,
            "end_sec": s.end_sec,
        }
        for s in segments
    ]


# ---------------------------------------------------------------------------
# Tool 5: save_plan
# ---------------------------------------------------------------------------

def save_plan(
    db: Session,
    user_id: int,
    steps: list[dict],
    summary: str,
    source: str,
) -> StudyPlan:
    """Validate and persist a study plan. Returns the saved StudyPlan row.

    Treats every argument as untrusted (may come from the LLM).

    Validation rules:
    - steps must be a list, max _MAX_STEPS items
    - each step: type in _VALID_STEP_TYPES, concept_slug must exist in DB,
      segment_id (if present) must exist and belong to that concept,
      reason is a non-empty string trimmed to _MAX_REASON_LEN chars
    - summary is a non-empty string trimmed to 500 chars
    - source must be 'agent' or 'fallback'

    Raises ValueError for any validation failure so the agent loop can feed
    the error back to the LLM.
    """
    if source not in {"agent", "fallback"}:
        raise ValueError(f"Invalid source: '{source}'")

    if not isinstance(steps, list):
        raise ValueError("steps must be a list")
    if len(steps) == 0:
        raise ValueError("steps must not be empty")
    if len(steps) > _MAX_STEPS:
        raise ValueError(f"steps must have at most {_MAX_STEPS} items, got {len(steps)}")

    if not summary or not str(summary).strip():
        raise ValueError("summary must not be empty")
    summary = str(summary).strip()[:500]

    # Pre-load all concepts for validation without N+1 queries.
    all_concepts = db.query(Concept).all()
    slug_to_concept: dict[str, Concept] = {c.slug: c for c in all_concepts}

    validated_steps: list[dict] = []
    for i, step in enumerate(steps):
        if not isinstance(step, dict):
            raise ValueError(f"Step {i}: must be a dict")

        step_type = step.get("type")
        if step_type not in _VALID_STEP_TYPES:
            raise ValueError(
                f"Step {i}: type '{step_type}' is not valid. "
                f"Must be one of {sorted(_VALID_STEP_TYPES)}"
            )

        slug = step.get("concept_slug")
        if not slug or not isinstance(slug, str):
            raise ValueError(f"Step {i}: concept_slug is required")
        concept = slug_to_concept.get(slug.strip())
        if concept is None:
            raise ValueError(f"Step {i}: concept_slug '{slug}' does not exist")

        reason = step.get("reason", "")
        if not reason or not str(reason).strip():
            raise ValueError(f"Step {i}: reason is required")
        reason = str(reason).strip()[:_MAX_REASON_LEN]

        segment_id = step.get("segment_id")
        if segment_id is not None:
            # Must be an integer.
            try:
                segment_id = int(segment_id)
            except (TypeError, ValueError):
                raise ValueError(f"Step {i}: segment_id must be an integer")
            # Must exist and belong to this concept.
            seg = (
                db.query(Segment)
                .filter(Segment.id == segment_id, Segment.concept_id == concept.id)
                .first()
            )
            if seg is None:
                raise ValueError(
                    f"Step {i}: segment_id {segment_id} does not exist "
                    f"or does not belong to concept '{slug}'"
                )

        validated_steps.append({
            "type": step_type,
            "concept_slug": concept.slug,
            "reason": reason,
            "segment_id": segment_id,
        })

    plan = StudyPlan(
        user_id=user_id,
        steps=validated_steps,
        summary=summary,
        source=source,
    )
    db.add(plan)
    db.flush()  # get plan.id; caller commits
    return plan
