"""Pydantic schemas for the coach endpoints."""

from datetime import datetime

from pydantic import BaseModel


class PlanStep(BaseModel):
    """One step in a study plan as returned to the client."""

    type: str          # "watch_clip" | "retake_quiz" | "revise"
    concept_slug: str
    reason: str
    segment_id: int | None

    # Resolved clip details — populated by the GET endpoint, null for non-clip steps.
    segment_title: str | None = None
    segment_youtube_id: str | None = None
    segment_start_sec: int | None = None
    segment_end_sec: int | None = None


class StudyPlanOut(BaseModel):
    """Full study plan returned to the client."""

    id: int
    steps: list[PlanStep]
    summary: str
    source: str          # "agent" | "fallback"
    created_at: datetime

    model_config = {"from_attributes": True}


class AgentLogEntry(BaseModel):
    """One tool call row from agent_logs."""

    id: int
    run_id: str
    step_number: int
    tool_name: str
    tool_input: dict
    tool_output: dict
    duration_ms: int
    created_at: datetime

    model_config = {"from_attributes": True}


class RunListItem(BaseModel):
    """Summary of one agent run for the run list endpoint."""

    run_id: str
    created_at: datetime     # timestamp of the first log entry in the run
    step_count: int
    # source is read from the study_plan row that shares this run's timestamp.
    # We derive it from the log: if any entry has tool_name != "fallback_rules"
    # then source = "agent", else "fallback".
    source: str
