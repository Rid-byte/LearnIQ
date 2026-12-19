"""Unit tests for coach fallback rules.

These tests import ONLY coach_fallback_rules (pure functions) and
mastery constants. No database, no network, no LLM.

Run from backend/ with:
    python -m pytest tests/test_coach.py -v
"""

import pytest
from app.services.coach_fallback_rules import build_fallback_steps, pick_root_cause
from app.services.mastery import STRONG_THRESHOLD, WEAK_THRESHOLD


# ---------------------------------------------------------------------------
# Fixtures: shared test data
# ---------------------------------------------------------------------------

def _mastery(slug: str, name: str, cid: int, score: int | None) -> dict:
    return {
        "concept_id": cid,
        "concept_slug": slug,
        "concept_name": name,
        "score": score,
        "status": None,
        "is_locked": False,
    }


def _edge(concept_id: int, prerequisite_id: int) -> dict:
    return {"concept_id": concept_id, "prerequisite_id": prerequisite_id}


# ---------------------------------------------------------------------------
# pick_root_cause
# ---------------------------------------------------------------------------

class TestPickRootCause:
    def test_single_weak_prerequisite(self):
        """When only one prerequisite is weak, it is the root cause."""
        mastery = [
            _mastery("pointers", "Pointers", 1, 80),   # strong
            _mastery("arrays", "Arrays", 2, 20),        # weak  ← root
            _mastery("linked-lists", "Linked Lists", 3, 55),
        ]
        edges = [_edge(2, 1), _edge(3, 2)]  # pointers→arrays→linked-lists
        result = pick_root_cause(mastery, edges, "linked-lists")
        assert result == "arrays"

    def test_chain_of_three_weakest_is_root(self):
        """Root is the weakest node anywhere in the prerequisite chain."""
        mastery = [
            _mastery("pointers", "Pointers", 1, 10),   # weakest ← root
            _mastery("arrays", "Arrays", 2, 50),
            _mastery("linked-lists", "Linked Lists", 3, 65),
        ]
        edges = [_edge(2, 1), _edge(3, 2)]
        result = pick_root_cause(mastery, edges, "linked-lists")
        assert result == "pointers"

    def test_all_strong_returns_target(self):
        """When every node is strong, return the target concept itself."""
        mastery = [
            _mastery("pointers", "Pointers", 1, 90),
            _mastery("arrays", "Arrays", 2, 85),
            _mastery("linked-lists", "Linked Lists", 3, 75),
        ]
        edges = [_edge(2, 1), _edge(3, 2)]
        result = pick_root_cause(mastery, edges, "linked-lists")
        assert result == "linked-lists"

    def test_unattempted_treated_as_zero(self):
        """score=None is treated as 0 — the worst possible."""
        mastery = [
            _mastery("pointers", "Pointers", 1, None),  # never attempted ← root
            _mastery("arrays", "Arrays", 2, 60),
            _mastery("linked-lists", "Linked Lists", 3, 55),
        ]
        edges = [_edge(2, 1), _edge(3, 2)]
        result = pick_root_cause(mastery, edges, "linked-lists")
        assert result == "pointers"

    def test_no_prerequisites_returns_target(self):
        """A concept with no prerequisites is its own root cause."""
        mastery = [_mastery("pointers", "Pointers", 1, 30)]
        edges = []
        result = pick_root_cause(mastery, edges, "pointers")
        assert result == "pointers"

    def test_unknown_slug_returned_unchanged(self):
        """An unrecognised slug passes through without raising."""
        mastery = [_mastery("pointers", "Pointers", 1, 80)]
        edges = []
        result = pick_root_cause(mastery, edges, "nonexistent")
        assert result == "nonexistent"


# ---------------------------------------------------------------------------
# build_fallback_steps
# ---------------------------------------------------------------------------

SAMPLE_CLIPS = [
    {"segment_id": 1, "title": "Intro Clip", "youtube_id": "abc123", "start_sec": 0, "end_sec": None},
    {"segment_id": 2, "title": "Deep Dive", "youtube_id": "def456", "start_sec": 60, "end_sec": 300},
]


class TestBuildFallbackSteps:
    def test_weak_score_produces_revise_and_retake(self):
        """score < WEAK_THRESHOLD → revise step then retake_quiz step."""
        steps = build_fallback_steps("arrays", WEAK_THRESHOLD - 1, SAMPLE_CLIPS, "Arrays")
        types = [s["type"] for s in steps]
        assert types == ["revise", "retake_quiz"]
        # No segment on revise or retake steps.
        assert all(s["segment_id"] is None for s in steps)

    def test_zero_score_is_weak(self):
        steps = build_fallback_steps("arrays", 0, SAMPLE_CLIPS, "Arrays")
        assert steps[0]["type"] == "revise"

    def test_average_score_produces_watch_and_retake(self):
        """WEAK_THRESHOLD ≤ score < STRONG_THRESHOLD → watch_clip + retake_quiz."""
        score = (WEAK_THRESHOLD + STRONG_THRESHOLD) // 2
        steps = build_fallback_steps("arrays", score, SAMPLE_CLIPS, "Arrays")
        types = [s["type"] for s in steps]
        assert types == ["watch_clip", "retake_quiz"]
        assert steps[0]["segment_id"] == SAMPLE_CLIPS[0]["segment_id"]

    def test_strong_score_produces_watch_clip(self):
        """score ≥ STRONG_THRESHOLD → single watch_clip step."""
        steps = build_fallback_steps("arrays", STRONG_THRESHOLD, SAMPLE_CLIPS, "Arrays")
        assert steps[0]["type"] == "watch_clip"

    def test_strong_no_clips_produces_retake(self):
        """When strong but no clips available, produce a retake_quiz step."""
        steps = build_fallback_steps("arrays", STRONG_THRESHOLD, [], "Arrays")
        assert steps[0]["type"] == "retake_quiz"

    def test_weak_no_clips_still_produces_revise_and_retake(self):
        """Missing clips should not affect revise/retake steps."""
        steps = build_fallback_steps("arrays", 10, [], "Arrays")
        types = [s["type"] for s in steps]
        assert types == ["revise", "retake_quiz"]

    def test_max_steps_capped_at_five(self):
        """Output never exceeds 5 steps regardless of input."""
        # Average score so we get 2 steps; the cap is for safety.
        score = (WEAK_THRESHOLD + STRONG_THRESHOLD) // 2
        steps = build_fallback_steps("arrays", score, SAMPLE_CLIPS * 10, "Arrays")
        assert len(steps) <= 5

    def test_none_score_treated_as_zero(self):
        """None score should behave the same as 0 (weak)."""
        steps = build_fallback_steps("arrays", None, SAMPLE_CLIPS, "Arrays")
        assert steps[0]["type"] == "revise"

    def test_reasons_are_non_empty_strings(self):
        """Every step must have a non-empty string reason."""
        for score in [0, 55, 80]:
            steps = build_fallback_steps("arrays", score, SAMPLE_CLIPS, "Arrays")
            for step in steps:
                assert isinstance(step["reason"], str)
                assert step["reason"].strip()

    def test_concept_slug_matches_input(self):
        """concept_slug in every step must match the input slug."""
        steps = build_fallback_steps("linked-lists", 30, SAMPLE_CLIPS, "Linked Lists")
        for step in steps:
            assert step["concept_slug"] == "linked-lists"
