"""Pydantic schemas for the quiz endpoints.

Key rule: correct_option and explanation NEVER appear in QuizQuestionOut.
They are only allowed in AnswerResult, which is part of the submit response
shown after the user has already committed their answers.
"""

from pydantic import BaseModel, field_validator, model_validator


# ---------------------------------------------------------------------------
# GET /api/concepts/{slug}/quiz  — questions without answers
# ---------------------------------------------------------------------------

class QuizQuestionOut(BaseModel):
    """One question sent to the client for answering. No correct option, no explanation."""

    id: int
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    difficulty: str

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# POST /api/concepts/{slug}/quiz/submit  — request body
# ---------------------------------------------------------------------------

class AnswerSubmit(BaseModel):
    """One answered question in the submission payload."""

    question_id: int
    selected_option: str  # must be a, b, c, or d

    @field_validator("selected_option")
    @classmethod
    def validate_option(cls, value: str) -> str:
        if value not in {"a", "b", "c", "d"}:
            raise ValueError("selected_option must be one of: a, b, c, d.")
        return value


class QuizSubmitRequest(BaseModel):
    """Full quiz submission — a list of answers, one per question."""

    answers: list[AnswerSubmit]

    @model_validator(mode="after")
    def no_duplicate_questions(self) -> "QuizSubmitRequest":
        """Reject submissions that answer the same question more than once."""
        ids = [a.question_id for a in self.answers]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate question_id values in submission.")
        return self


# ---------------------------------------------------------------------------
# POST /api/concepts/{slug}/quiz/submit  — response body
# ---------------------------------------------------------------------------

class MasteryOut(BaseModel):
    """Mastery state for one concept, as seen by the current user."""

    concept_id: int
    score: int
    status: str  # "weak" | "average" | "strong"


class AnswerResult(BaseModel):
    """Per-question result returned only after the quiz is submitted."""

    question_id: int
    question_text: str
    selected_option: str
    correct_option: str       # revealed only here, never before submit
    is_correct: bool
    explanation: str | None   # revealed only here


class QuizResult(BaseModel):
    """Full response from the submit endpoint."""

    score: int                       # number of correct answers
    total: int                       # total questions in the attempt
    answers: list[AnswerResult]
    mastery_before: MasteryOut | None  # None if this was the user's first attempt
    mastery_after: MasteryOut
