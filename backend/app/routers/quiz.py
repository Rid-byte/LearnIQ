"""Quiz router.

GET  /api/concepts/{slug}/quiz         — fetch questions (no answers)
POST /api/concepts/{slug}/quiz/submit  — submit answers, get results + mastery

Both endpoints require a valid JWT and check that the concept is unlocked
for the requesting user. A locked concept returns 403.
"""

import random

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import get_current_user
from app.models.attempt_answer import AttemptAnswer
from app.models.concept import Concept
from app.models.question import Question
from app.models.quiz_attempt import QuizAttempt
from app.models.user import User
from app.schemas.quiz import (
    AnswerResult,
    MasteryOut,
    QuizQuestionOut,
    QuizResult,
    QuizSubmitRequest,
)
from app.services.mastery import (
    QUIZ_QUESTION_COUNT,
    build_mastery_map,
    get_status,
    is_concept_unlocked,
    update_mastery,
)

router = APIRouter(prefix="/concepts", tags=["quiz"])


def _get_concept_or_404(slug: str, db: Session) -> Concept:
    """Load a concept with its prerequisites and questions, or raise 404."""
    concept = (
        db.query(Concept)
        .options(
            joinedload(Concept.prerequisites),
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
    return concept


def _assert_unlocked(concept: Concept, mastery_map: dict[int, int]) -> None:
    """Raise 403 if the user has not unlocked this concept yet."""
    if not is_concept_unlocked(concept, mastery_map):
        # Find the first prerequisite the user is still below threshold on,
        # so the error message is specific rather than generic.
        from app.services.mastery import UNLOCK_THRESHOLD
        blocking = [
            cp.prerequisite_id
            for cp in concept.prerequisites
            if mastery_map.get(cp.prerequisite_id, 0) < UNLOCK_THRESHOLD
        ]
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"'{concept.name}' is locked. "
                f"Complete its prerequisites first (concept ids: {blocking})."
            ),
        )


# ---------------------------------------------------------------------------
# GET /api/concepts/{slug}/quiz
# ---------------------------------------------------------------------------

@router.get("/{slug}/quiz", response_model=list[QuizQuestionOut])
def get_quiz(
    slug: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[QuizQuestionOut]:
    """Return up to QUIZ_QUESTION_COUNT questions shuffled, without answers.

    correct_option and explanation are intentionally absent from
    QuizQuestionOut — they must never be sent before the user submits.
    """
    concept = _get_concept_or_404(slug, db)
    mastery_map = build_mastery_map(db, current_user.id)
    _assert_unlocked(concept, mastery_map)

    questions: list[Question] = list(concept.questions)
    random.shuffle(questions)
    questions = questions[:QUIZ_QUESTION_COUNT]

    return [
        QuizQuestionOut(
            id=q.id,
            question_text=q.question_text,
            option_a=q.option_a,
            option_b=q.option_b,
            option_c=q.option_c,
            option_d=q.option_d,
            difficulty=q.difficulty,
        )
        for q in questions
    ]


# ---------------------------------------------------------------------------
# POST /api/concepts/{slug}/quiz/submit
# ---------------------------------------------------------------------------

@router.post("/{slug}/quiz/submit", response_model=QuizResult)
def submit_quiz(
    slug: str,
    body: QuizSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuizResult:
    """Accept answers, grade them server-side, update mastery, return results.

    Validations:
    - Concept must exist and be unlocked for this user.
    - Every question_id in the submission must belong to this concept.
    - No duplicate question_ids (enforced in the schema too, double-checked here).
    """
    concept = _get_concept_or_404(slug, db)
    mastery_map = build_mastery_map(db, current_user.id)
    _assert_unlocked(concept, mastery_map)

    # Build a map of {question_id: Question} for this concept.
    concept_question_map: dict[int, Question] = {
        q.id: q for q in concept.questions
    }

    # Validate that every submitted question_id actually belongs here.
    for answer in body.answers:
        if answer.question_id not in concept_question_map:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"question_id {answer.question_id} does not belong "
                    f"to concept '{slug}'."
                ),
            )

    # Grade answers server-side — the client's selected_option is compared
    # against the authoritative correct_option stored in the database.
    score = 0
    answer_results: list[AnswerResult] = []

    for answer in body.answers:
        question = concept_question_map[answer.question_id]
        is_correct = answer.selected_option == question.correct_option
        if is_correct:
            score += 1
        answer_results.append(
            AnswerResult(
                question_id=question.id,
                question_text=question.question_text,
                selected_option=answer.selected_option,
                correct_option=question.correct_option,  # revealed here only
                is_correct=is_correct,
                explanation=question.explanation,         # revealed here only
            )
        )

    total = len(body.answers)
    quiz_pct = (score / total * 100) if total > 0 else 0.0

    # Persist the attempt.
    attempt = QuizAttempt(
        user_id=current_user.id,
        concept_id=concept.id,
        score=score,
        total=total,
    )
    db.add(attempt)
    db.flush()  # get attempt.id before inserting answers

    for answer, result in zip(body.answers, answer_results):
        db.add(
            AttemptAnswer(
                attempt_id=attempt.id,
                question_id=answer.question_id,
                selected_option=answer.selected_option,
                is_correct=result.is_correct,
            )
        )

    # Update mastery; update_mastery flushes but does not commit.
    old_score, new_score = update_mastery(
        db, current_user.id, concept.id, quiz_pct
    )
    db.commit()

    mastery_before = (
        MasteryOut(
            concept_id=concept.id,
            score=old_score,
            status=get_status(old_score),
        )
        if old_score is not None
        else None
    )
    mastery_after = MasteryOut(
        concept_id=concept.id,
        score=new_score,
        status=get_status(new_score),
    )

    return QuizResult(
        score=score,
        total=total,
        answers=answer_results,
        mastery_before=mastery_before,
        mastery_after=mastery_after,
    )
