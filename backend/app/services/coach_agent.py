"""Coach agent — Gemini function-calling loop with rule-based fallback.

DESIGN RULES (see PROJECT_BRIEF.md §Coach Agent):
- user_id always comes from the authenticated session. The LLM cannot supply
  or override it. Tool calls that try to pass a user_id are ignored.
- The API key and full prompt are NEVER logged or returned to the client.
- Max 6 LLM turns per run; max 30 s total wall-clock time per run.
- Every tool call (and every fallback event) is written to agent_logs so the
  Activity page always has something to show.
- If ANYTHING goes wrong (import error, network, quota, bad JSON, invalid plan,
  timeout) the fallback rules are used instead.
"""

import logging
import time
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.models.agent_log import AgentLog
from app.models.study_plan import StudyPlan
from app.services import coach_tools as tools
from app.services.coach_fallback_rules import build_fallback_steps, pick_root_cause

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
MAX_TURNS = 6          # maximum LLM turns before giving up
CALL_TIMEOUT_S = 15    # seconds per individual Gemini call
RUN_TIMEOUT_S = 30     # hard cap on total agent wall-clock time

# ---------------------------------------------------------------------------
# Gemini tool definitions (function schemas)
# ---------------------------------------------------------------------------

TOOL_DEFINITIONS = [
    {
        "name": "get_mastery",
        "description": (
            "Returns all concepts with the student's mastery score (0-100), "
            "status (weak/average/strong) and whether the concept is locked. "
            "Call this first to understand the student's current state."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "get_recent_mistakes",
        "description": (
            "Returns up to 10 questions the student recently got wrong in a "
            "given concept. Use this to understand WHAT is tripping them up."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "concept_slug": {
                    "type": "string",
                    "description": "The URL slug of the concept, e.g. 'linked-lists'.",
                },
            },
            "required": ["concept_slug"],
        },
    },
    {
        "name": "trace_prerequisites",
        "description": (
            "Walks the prerequisite graph backwards from a concept and returns "
            "the full chain with mastery scores, plus the weakest prerequisite "
            "(the root cause). Always call this before recommending a plan so "
            "you address root causes rather than symptoms."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "concept_slug": {
                    "type": "string",
                    "description": "The URL slug of the concept to trace from.",
                },
            },
            "required": ["concept_slug"],
        },
    },
    {
        "name": "find_video_segment",
        "description": (
            "Returns real (non-placeholder) video segments for a concept. "
            "Use segment_id from this response when creating watch_clip steps."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "concept_slug": {
                    "type": "string",
                    "description": "The URL slug of the concept.",
                },
            },
            "required": ["concept_slug"],
        },
    },
    {
        "name": "save_plan",
        "description": (
            "Validates and saves the study plan. Call this once you have "
            "identified the root cause and gathered the information you need. "
            "steps is a list of up to 5 step objects ordered from root cause "
            "forward. Each step must have: type (watch_clip | retake_quiz | "
            "revise), concept_slug, reason (short encouraging sentence), and "
            "segment_id (integer, only for watch_clip steps)."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "steps": {
                    "type": "array",
                    "description": "Ordered list of up to 5 plan steps.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "type": {"type": "string"},
                            "concept_slug": {"type": "string"},
                            "reason": {"type": "string"},
                            "segment_id": {"type": "integer"},
                        },
                        "required": ["type", "concept_slug", "reason"],
                    },
                },
                "summary": {
                    "type": "string",
                    "description": "One or two encouraging sentences summarising the plan.",
                },
            },
            "required": ["steps", "summary"],
        },
    },
]

# ---------------------------------------------------------------------------
# Logging helper
# ---------------------------------------------------------------------------

def _log(
    db: Session,
    user_id: int,
    run_id: str,
    step_number: int,
    tool_name: str,
    tool_input: dict,
    tool_output: dict,
    duration_ms: int,
) -> None:
    """Write one agent_logs row. Never raises — log failures are suppressed."""
    try:
        db.add(AgentLog(
            user_id=user_id,
            run_id=run_id,
            step_number=step_number,
            tool_name=tool_name,
            tool_input=tool_input,
            tool_output=tool_output,
            duration_ms=duration_ms,
        ))
        db.flush()
    except Exception as exc:
        logger.warning("Failed to write agent log: %s", exc)


# ---------------------------------------------------------------------------
# Fallback orchestration
# ---------------------------------------------------------------------------

def _run_fallback(
    db: Session,
    user_id: int,
    run_id: str,
    reason: str,
) -> StudyPlan:
    """Build a plan using pure rules and persist it as source='fallback'.

    Always writes a fallback_rules log entry so the Activity page is not empty.
    """
    t0 = time.monotonic()

    mastery_list = tools.get_mastery(db, user_id)
    all_edges = [
        {"concept_id": e.concept_id, "prerequisite_id": e.prerequisite_id}
        for e in db.query(
            __import__("app.models.concept_prerequisite", fromlist=["ConceptPrerequisite"])
            .ConceptPrerequisite
        ).all()
    ]

    # Find the weakest unlocked concept to work on.
    target_slug = None
    target_score = None
    for m in mastery_list:
        if not m["is_locked"]:
            if target_slug is None or (m["score"] or 0) < (target_score or 101):
                target_slug = m["concept_slug"]
                target_score = m["score"]

    if target_slug is None:
        # Everything locked — point to the first concept.
        if mastery_list:
            target_slug = mastery_list[0]["concept_slug"]
            target_score = mastery_list[0]["score"]
        else:
            target_slug = "pointers"
            target_score = 0

    root_cause_slug = pick_root_cause(mastery_list, all_edges, target_slug)

    # Find the name and score for the root cause.
    root_entry = next(
        (m for m in mastery_list if m["concept_slug"] == root_cause_slug),
        None,
    )
    root_score = root_entry["score"] if root_entry else None
    root_name = root_entry["concept_name"] if root_entry else root_cause_slug

    clips = tools.find_video_segment(db, root_cause_slug)
    steps = build_fallback_steps(root_cause_slug, root_score, clips, root_name)
    summary = (
        f"Focus on {root_name} to build a solid foundation. "
        "Work through these steps at your own pace."
    )

    plan = tools.save_plan(db, user_id, steps, summary, source="fallback")

    duration_ms = int((time.monotonic() - t0) * 1000)
    _log(
        db, user_id, run_id,
        step_number=0,
        tool_name="fallback_rules",
        tool_input={"reason": reason, "target_slug": target_slug},
        tool_output={"steps": steps, "summary": summary},
        duration_ms=duration_ms,
    )

    db.commit()
    return plan


# ---------------------------------------------------------------------------
# Main agent entry point
# ---------------------------------------------------------------------------

def run_agent(db: Session, user_id: int) -> StudyPlan:
    """Run the Gemini coach agent and return the saved StudyPlan.

    Falls back to rule-based plan on any failure. Never raises to the caller.
    """
    run_id = str(uuid.uuid4())
    run_start = time.monotonic()

    # ----- Guard: no API key → skip to fallback immediately -----
    if not settings.llm_api_key or not settings.llm_api_key.strip():
        logger.info("LLM_API_KEY not set — using fallback rules.")
        return _run_fallback(db, user_id, run_id, reason="missing_api_key")

    # ----- Try to import the SDK (may not be installed in test envs) -----
    try:
        from google import genai
        from google.genai import types as genai_types
    except ImportError:
        logger.warning("google-genai not installed — using fallback rules.")
        return _run_fallback(db, user_id, run_id, reason="sdk_not_installed")

    # ----- Build initial messages -----
    system_prompt = (
        "You are a learning coach for a Data Structures course. "
        "Your job is to build a short, personalised study plan for the student. "
        "ALWAYS start by calling get_mastery to understand their current state. "
        "ALWAYS call trace_prerequisites on weak concepts to find the root cause. "
        "Address root causes first — do not recommend a concept if its prerequisite is weaker. "
        "Call find_video_segment to get real clip IDs before creating watch_clip steps. "
        "Keep the plan to 5 steps or fewer. "
        "Be encouraging and specific. "
        "When you have enough information, call save_plan to finish."
    )

    user_message = (
        "Please build me a personalised study plan based on my current mastery scores."
    )

    # Build Gemini tool objects from our definitions.
    gemini_tools = [
        genai_types.Tool(
            function_declarations=[
                genai_types.FunctionDeclaration(**defn)
                for defn in TOOL_DEFINITIONS
            ]
        )
    ]

    client = genai.Client(api_key=settings.llm_api_key)
    model_name = settings.llm_model or "gemini-2.0-flash"

    # Conversation history — grows each turn.
    contents: list = [
        genai_types.Content(
            role="user",
            parts=[genai_types.Part(text=user_message)],
        )
    ]

    step_number = 0
    plan: StudyPlan | None = None

    for turn in range(MAX_TURNS):
        # Hard cap on total run time.
        elapsed = time.monotonic() - run_start
        if elapsed > RUN_TIMEOUT_S:
            logger.warning("Agent run_id=%s exceeded %ds total — falling back.", run_id, RUN_TIMEOUT_S)
            return _run_fallback(db, user_id, run_id, reason="run_timeout")

        # ----- Call the LLM -----
        try:
            call_start = time.monotonic()
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=genai_types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    tools=gemini_tools,
                    tool_config=genai_types.ToolConfig(
                        function_calling_config=genai_types.FunctionCallingConfig(
                            mode="AUTO",
                        )
                    ),
                    # Gemini SDK uses connect/read timeouts via httpx internally;
                    # we enforce a wall-clock guard with the RUN_TIMEOUT_S check.
                ),
            )
            call_ms = int((time.monotonic() - call_start) * 1000)
        except Exception as exc:
            logger.warning("Gemini call failed (turn %d): %s", turn, exc)
            return _run_fallback(db, user_id, run_id, reason=f"llm_error:{type(exc).__name__}")

        # Append model response to history.
        if response.candidates:
            contents.append(response.candidates[0].content)

        # ----- Process function calls in this response -----
        function_calls = []
        if response.candidates:
            for part in response.candidates[0].content.parts:
                if hasattr(part, "function_call") and part.function_call:
                    function_calls.append(part.function_call)

        if not function_calls:
            # Model gave a text reply without calling a tool.
            # It may be done or confused; either way fall back.
            logger.info("Agent gave text reply without tool call on turn %d.", turn)
            return _run_fallback(db, user_id, run_id, reason="no_tool_call")

        # Build tool results to feed back.
        tool_response_parts: list = []

        for fc in function_calls:
            tool_name = fc.name
            # fc.args is a dict-like object from the SDK.
            raw_args: dict = dict(fc.args) if fc.args else {}

            # SECURITY: strip user_id if the LLM tried to supply it.
            raw_args.pop("user_id", None)

            t0_tool = time.monotonic()
            try:
                tool_result = _dispatch_tool(db, user_id, tool_name, raw_args)
                tool_output = {"result": tool_result}
            except ValueError as exc:
                # Validation failure — tell the LLM what went wrong.
                tool_output = {"error": str(exc)}
                tool_result = tool_output
            except Exception as exc:
                logger.warning("Tool %s raised unexpectedly: %s", tool_name, exc)
                tool_output = {"error": f"Tool error: {type(exc).__name__}"}
                tool_result = tool_output

            tool_ms = int((time.monotonic() - t0_tool) * 1000)
            step_number += 1
            _log(
                db, user_id, run_id,
                step_number=step_number,
                tool_name=tool_name,
                tool_input=raw_args,
                tool_output=tool_output,
                duration_ms=tool_ms,
            )

            # If save_plan succeeded, the plan was persisted inside _dispatch_tool.
            if tool_name == "save_plan" and "error" not in tool_output:
                plan = tool_output.get("result")  # type: ignore[assignment]
                if isinstance(plan, StudyPlan):
                    db.commit()
                    return plan

            tool_response_parts.append(
                genai_types.Part(
                    function_response=genai_types.FunctionResponse(
                        name=tool_name,
                        response={"result": tool_result if not isinstance(tool_result, StudyPlan) else {"saved": True}},
                    )
                )
            )

        # Append tool results to conversation history.
        if tool_response_parts:
            contents.append(
                genai_types.Content(role="tool", parts=tool_response_parts)
            )

    # Max turns reached without save_plan.
    logger.warning("Agent run_id=%s hit max turns (%d) — falling back.", run_id, MAX_TURNS)
    return _run_fallback(db, user_id, run_id, reason="max_turns_reached")


# ---------------------------------------------------------------------------
# Tool dispatcher — maps tool name to function call
# ---------------------------------------------------------------------------

def _dispatch_tool(
    db: Session,
    user_id: int,
    tool_name: str,
    args: dict,
) -> object:
    """Call the right tool function. user_id always comes from session."""
    if tool_name == "get_mastery":
        return tools.get_mastery(db, user_id)

    elif tool_name == "get_recent_mistakes":
        slug = args.get("concept_slug")
        if not slug:
            raise ValueError("concept_slug is required for get_recent_mistakes")
        return tools.get_recent_mistakes(db, user_id, str(slug))

    elif tool_name == "trace_prerequisites":
        slug = args.get("concept_slug")
        if not slug:
            raise ValueError("concept_slug is required for trace_prerequisites")
        return tools.trace_prerequisites(db, user_id, str(slug))

    elif tool_name == "find_video_segment":
        slug = args.get("concept_slug")
        if not slug:
            raise ValueError("concept_slug is required for find_video_segment")
        return tools.find_video_segment(db, str(slug))

    elif tool_name == "save_plan":
        steps = args.get("steps")
        summary = args.get("summary", "")
        if steps is None:
            raise ValueError("steps is required for save_plan")
        return tools.save_plan(db, user_id, steps, summary, source="agent")

    else:
        raise ValueError(f"Unknown tool: '{tool_name}'")
