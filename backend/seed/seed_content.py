"""Seed script: load content.json into MySQL.

Safe to run multiple times — it upserts on the slug/natural key so no rows
are duplicated. Run from the backend/ directory:

    python seed/seed_content.py

The script assumes the tables already exist (run alembic upgrade head first).
"""

import json
import sys
from pathlib import Path

# Put backend/ on the path so `app` imports work when the script is run
# directly from backend/ or from anywhere else.
BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from app.database import SessionLocal  # noqa: E402
from app.models.concept import Concept  # noqa: E402
from app.models.concept_prerequisite import ConceptPrerequisite  # noqa: E402
from app.models.question import Question  # noqa: E402
from app.models.segment import Segment  # noqa: E402

CONTENT_FILE = Path(__file__).parent / "content.json"


def seed() -> None:
    data = json.loads(CONTENT_FILE.read_text(encoding="utf-8"))
    db = SessionLocal()

    try:
        # ------------------------------------------------------------------ #
        # Pass 1: upsert each Concept row (no prerequisites yet)
        # ------------------------------------------------------------------ #
        # Build a slug→Concept map as we go so pass 2 can look up IDs cheaply.
        concept_by_slug: dict[str, Concept] = {}

        for c in data["concepts"]:
            concept = db.query(Concept).filter(Concept.slug == c["slug"]).first()

            if concept is None:
                concept = Concept(
                    name=c["name"],
                    slug=c["slug"],
                    order_index=c["order_index"],
                    description=c.get("description"),
                )
                db.add(concept)
                db.flush()  # get the auto-generated id before pass 2
                print(f"  [+] concept '{concept.slug}' created (id={concept.id})")
            else:
                # Update mutable fields in case the JSON changed.
                concept.name = c["name"]
                concept.order_index = c["order_index"]
                concept.description = c.get("description")
                print(f"  [~] concept '{concept.slug}' already exists (id={concept.id}), updated")

            concept_by_slug[concept.slug] = concept

        db.flush()

        # ------------------------------------------------------------------ #
        # Pass 2: prerequisites, segments, questions
        # ------------------------------------------------------------------ #
        for c in data["concepts"]:
            concept = concept_by_slug[c["slug"]]

            # --- Prerequisites -------------------------------------------
            for prereq_slug in c.get("prerequisites", []):
                prereq = concept_by_slug.get(prereq_slug)
                if prereq is None:
                    print(
                        f"  [!] WARNING: prerequisite slug '{prereq_slug}' "
                        f"not found for '{c['slug']}' — skipped"
                    )
                    continue

                exists = (
                    db.query(ConceptPrerequisite)
                    .filter_by(concept_id=concept.id, prerequisite_id=prereq.id)
                    .first()
                )
                if not exists:
                    db.add(
                        ConceptPrerequisite(
                            concept_id=concept.id, prerequisite_id=prereq.id
                        )
                    )
                    print(
                        f"  [+] prerequisite '{prereq_slug}' → '{c['slug']}' added"
                    )

            # --- Segments ------------------------------------------------
            for idx, seg in enumerate(c.get("segments", [])):
                # Natural key: concept_id + order_index
                existing_seg = (
                    db.query(Segment)
                    .filter_by(concept_id=concept.id, order_index=idx)
                    .first()
                )
                if existing_seg is None:
                    db.add(
                        Segment(
                            concept_id=concept.id,
                            title=seg["title"],
                            youtube_id=seg["youtube_id"],
                            start_sec=seg.get("start_sec", 0),
                            end_sec=seg.get("end_sec"),
                            order_index=idx,
                        )
                    )
                    print(f"    [+] segment '{seg['title']}' added")
                else:
                    # Update in case titles or IDs changed in the JSON.
                    existing_seg.title = seg["title"]
                    existing_seg.youtube_id = seg["youtube_id"]
                    existing_seg.start_sec = seg.get("start_sec", 0)
                    existing_seg.end_sec = seg.get("end_sec")
                    print(f"    [~] segment '{seg['title']}' updated")

            # --- Questions -----------------------------------------------
            existing_q_texts = {
                q.question_text
                for q in db.query(Question.question_text)
                .filter_by(concept_id=concept.id)
                .all()
            }

            for q in c.get("questions", []):
                if q["question_text"] in existing_q_texts:
                    print(f"    [~] question already exists, skipped: {q['question_text'][:60]!r}")
                    continue

                db.add(
                    Question(
                        concept_id=concept.id,
                        question_text=q["question_text"],
                        option_a=q["option_a"],
                        option_b=q["option_b"],
                        option_c=q["option_c"],
                        option_d=q["option_d"],
                        correct_option=q["correct_option"],
                        explanation=q.get("explanation"),
                        difficulty=q["difficulty"],
                    )
                )
                print(f"    [+] question added: {q['question_text'][:60]!r}")

        db.commit()
        print("\nSeed complete.")

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    print(f"Seeding from: {CONTENT_FILE}")
    seed()
