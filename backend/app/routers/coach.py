"""Coach router.

POST /api/coach/plan         — run the agent (rate-limited)
GET  /api/coach/plan         — latest plan with clip details resolved
GET  /api/coach/runs         — list of run_ids for the current user
GET  /api/coach/runs/{run_id} — full tool trace for one run
"""

import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.agent_log import AgentLog
from app.models.segment import Segment
from app.models.study_plan import StudyPlan
from app.models.user import User
from app.schemas.coach import AgentLogEntry, PlanStep, RunListItem, StudyPlanOut
from app.services.coach_agent import run_agent

router = APIRouter(prefix="/coach", tags=["coach"])

# ---------------------------------------------------------------------------
# In-memory rate limit: one POST per user per 30 seconds.
# This dict resets on server restart — good enough for development and demos.
# ---------------------------------------------------------------------------
_last_run: dict[int, float] = {}
RATE_LIMIT_SECONDS = 30


def _resolve_plan(plan: StudyPlan, db: Session) -> StudyPlanOut:
    """Attach segment details to watch_clip steps so the frontend can render them."""
    resolved_steps: list[PlanStep] = []

    for raw in plan.steps:
        seg_id = raw.get("segment_id")
        seg_title = seg_youtube = seg_start = seg_end = None

        if seg_id is not None:
            seg = db.query(Segment).filter(Segment.id == seg_id).first()
            if seg:
                seg_title = seg.title
                seg_youtube = seg.youtube_id
                seg_start = seg.start_sec
                seg_end = seg.end_sec

        resolved_steps.append(PlanStep(
            type=raw["type"],
            concept_slug=raw["concept_slug"],
            reason=raw["reason"],
            segment_id=seg_id,
            segment_title=seg_title,
            segment_youtube_id=seg_youtube,
            segment_start_sec=seg_start,
            segment_end_sec=seg_end,
        ))

    return StudyPlanOut(
        id=plan.id,
        steps=resolved_steps,
        summary=plan.summary,
        source=plan.source,
        created_at=plan.created_at,
    )


# ---------------------------------------------------------------------------
# POST /api/coach/plan
# ---------------------------------------------------------------------------

@router.post("/plan", response_model=StudyPlanOut, status_code=status.HTTP_200_OK)
def generate_plan(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudyPlanOut:
    """Run the coach agent and return the new plan.

    Rate-limited to one call per user per 30 seconds (resets on server restart).
    """
    now = time.monotonic()
    last = _last_run.get(current_user.id, 0.0)
    if now - last < RATE_LIMIT_SECONDS:
        wait = int(RATE_LIMIT_SECONDS - (now - last))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Please wait {wait} more second(s) before generating a new plan.",
        )
    _last_run[current_user.id] = now

    plan = run_agent(db, current_user.id)
    return _resolve_plan(plan, db)


# ---------------------------------------------------------------------------
# GET /api/coach/plan
# ---------------------------------------------------------------------------

@router.get("/plan", response_model=StudyPlanOut)
def get_latest_plan(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudyPlanOut:
    """Return the most recent study plan for the current user."""
    plan = (
        db.query(StudyPlan)
        .filter(StudyPlan.user_id == current_user.id)
        .order_by(StudyPlan.created_at.desc())
        .first()
    )
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No plan yet. Take a quiz first, then generate a plan.",
        )
    return _resolve_plan(plan, db)


# ---------------------------------------------------------------------------
# GET /api/coach/runs
# ---------------------------------------------------------------------------

@router.get("/runs", response_model=list[RunListItem])
def list_runs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[RunListItem]:
    """List all agent runs for the current user, latest first."""
    # Group by run_id; get created_at of first entry and total step count.
    rows = (
        db.query(
            AgentLog.run_id,
            func.min(AgentLog.created_at).label("created_at"),
            func.count(AgentLog.id).label("step_count"),
            func.group_concat(AgentLog.tool_name).label("tool_names"),
        )
        .filter(AgentLog.user_id == current_user.id)
        .group_by(AgentLog.run_id)
        .order_by(func.min(AgentLog.created_at).desc())
        .all()
    )

    result = []
    for row in rows:
        tool_names_str: str = row.tool_names or ""
        names = set(tool_names_str.split(","))
        # If any non-fallback tool was called, classify as agent run.
        source = "fallback" if names == {"fallback_rules"} else "agent"
        result.append(RunListItem(
            run_id=row.run_id,
            created_at=row.created_at,
            step_count=row.step_count,
            source=source,
        ))
    return result


# ---------------------------------------------------------------------------
# GET /api/coach/runs/{run_id}
# ---------------------------------------------------------------------------

@router.get("/runs/{run_id}", response_model=list[AgentLogEntry])
def get_run(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AgentLogEntry]:
    """Return all tool-call log entries for one agent run, ordered by step."""
    entries = (
        db.query(AgentLog)
        .filter(
            AgentLog.run_id == run_id,
            AgentLog.user_id == current_user.id,  # users may only see their own runs
        )
        .order_by(AgentLog.step_number)
        .all()
    )
    if not entries:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Run not found.",
        )
    return entries
