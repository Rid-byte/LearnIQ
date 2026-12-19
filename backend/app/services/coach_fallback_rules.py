"""Coach fallback rules — pure functions with no database or LLM access.

These functions are intentionally side-effect-free so they can be unit-tested
without a database connection or API key. The agent calls them when the LLM
path is unavailable or produces an invalid plan.

All numeric thresholds match the ones in services/mastery.py; they are
imported rather than duplicated to keep a single source of truth.
"""

from app.services.mastery import STRONG_THRESHOLD, WEAK_THRESHOLD

# ---------------------------------------------------------------------------
# Types used only in this module (plain dicts to stay import-free in tests)
# ---------------------------------------------------------------------------
# MasteryEntry: {"concept_id": int, "concept_slug": str, "concept_name": str,
#                "score": int|None, "status": str|None, "is_locked": bool}
# PrereqEdge:   {"concept_id": int, "prerequisite_id": int}
# Clip:         {"segment_id": int, "title": str, "youtube_id": str,
#                "start_sec": int, "end_sec": int|None}


# ---------------------------------------------------------------------------
# Root-cause detection
# ---------------------------------------------------------------------------

def pick_root_cause(
    mastery_list: list[dict],
    prereq_edges: list[dict],
    target_slug: str,
) -> str:
    """Walk the prerequisite graph backwards from target_slug and return the
    slug of the weakest concept in the dependency chain.

    'Weakest' means lowest mastery score. An unattempted concept (score=None)
    is treated as score 0 — the worst possible.

    If every prerequisite is strong (≥ STRONG_THRESHOLD) the target itself is
    returned, meaning the student should work on the concept directly.

    Parameters
    ----------
    mastery_list : list of MasteryEntry dicts (all concepts, in order)
    prereq_edges : list of PrereqEdge dicts (all concept_prerequisites rows)
    target_slug  : the concept the student is currently struggling with
    """
    # Build lookup maps.
    slug_to_id = {m["concept_slug"]: m["concept_id"] for m in mastery_list}
    id_to_slug = {m["concept_id"]: m["concept_slug"] for m in mastery_list}
    score_map: dict[int, int] = {}
    for m in mastery_list:
        # Treat None (never attempted) as 0.
        score_map[m["concept_id"]] = m["score"] if m["score"] is not None else 0

    # Build a {concept_id: [prerequisite_ids]} adjacency map.
    prereq_map: dict[int, list[int]] = {}
    for edge in prereq_edges:
        prereq_map.setdefault(edge["concept_id"], []).append(edge["prerequisite_id"])

    target_id = slug_to_id.get(target_slug)
    if target_id is None:
        return target_slug  # unknown slug — return unchanged

    # BFS / iterative DFS: explore the prerequisite chain, track the weakest.
    weakest_id = target_id
    weakest_score = score_map.get(target_id, 0)

    visited: set[int] = set()
    stack = [target_id]

    while stack:
        node = stack.pop()
        if node in visited:
            continue
        visited.add(node)

        node_score = score_map.get(node, 0)
        if node_score < weakest_score:
            weakest_id = node
            weakest_score = node_score

        for prereq_id in prereq_map.get(node, []):
            if prereq_id not in visited:
                stack.append(prereq_id)

    return id_to_slug.get(weakest_id, target_slug)


# ---------------------------------------------------------------------------
# Step building
# ---------------------------------------------------------------------------

def build_fallback_steps(
    root_cause_slug: str,
    root_score: int | None,
    clips: list[dict],
    concept_name: str,
) -> list[dict]:
    """Build a list of up to 5 plan steps based purely on the mastery score.

    Rules (from the brief):
    - score < WEAK_THRESHOLD (40):  revise the concept, then retake the quiz.
    - WEAK_THRESHOLD ≤ score < STRONG_THRESHOLD (70): watch a clip, then retake.
    - score ≥ STRONG_THRESHOLD (70): watch the first available clip (move on).

    clips is a list of Clip dicts for root_cause_slug.
    concept_name is the human-readable name used in reason strings.
    """
    score = root_score if root_score is not None else 0
    steps: list[dict] = []

    if score < WEAK_THRESHOLD:
        # Weak — revise fundamentals first, then quiz.
        steps.append({
            "type": "revise",
            "concept_slug": root_cause_slug,
            "reason": f"Your score on {concept_name} is low ({score}/100). "
                      "Review the core concepts before attempting the quiz again.",
            "segment_id": None,
        })
        steps.append({
            "type": "retake_quiz",
            "concept_slug": root_cause_slug,
            "reason": f"After revising, test your understanding of {concept_name}.",
            "segment_id": None,
        })

    elif score < STRONG_THRESHOLD:
        # Average — watch a clip to reinforce, then quiz.
        if clips:
            steps.append({
                "type": "watch_clip",
                "concept_slug": root_cause_slug,
                "reason": f"Watch this clip to strengthen your understanding of "
                          f"{concept_name} (score: {score}/100).",
                "segment_id": clips[0]["segment_id"],
            })
        steps.append({
            "type": "retake_quiz",
            "concept_slug": root_cause_slug,
            "reason": f"Retake the {concept_name} quiz to push your score above 70.",
            "segment_id": None,
        })

    else:
        # Strong — suggest moving to the next clip.
        if clips:
            steps.append({
                "type": "watch_clip",
                "concept_slug": root_cause_slug,
                "reason": f"Great work on {concept_name} ({score}/100)! "
                          "Watch the next clip to go deeper.",
                "segment_id": clips[0]["segment_id"],
            })
        else:
            steps.append({
                "type": "retake_quiz",
                "concept_slug": root_cause_slug,
                "reason": f"You're strong on {concept_name}. "
                          "Take the quiz again to try for a perfect score.",
                "segment_id": None,
            })

    # Cap at 5 steps (rule says max 5; fallback rarely exceeds 2, but be safe).
    return steps[:5]
