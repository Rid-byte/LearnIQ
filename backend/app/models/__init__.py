"""SQLAlchemy models.

Every model imported here registers itself with Base.metadata so Alembic
can detect tables and generate migrations automatically.
Import order matters for foreign keys: define referenced tables before the
tables that reference them.
"""

from app.models.user import User  # noqa: F401
from app.models.concept import Concept  # noqa: F401
from app.models.concept_prerequisite import ConceptPrerequisite  # noqa: F401
from app.models.segment import Segment  # noqa: F401
from app.models.question import Question  # noqa: F401
from app.models.quiz_attempt import QuizAttempt  # noqa: F401
from app.models.attempt_answer import AttemptAnswer  # noqa: F401
from app.models.mastery import Mastery  # noqa: F401
from app.models.study_plan import StudyPlan  # noqa: F401
from app.models.agent_log import AgentLog  # noqa: F401
