"use client";

/**
 * /learn — Learning path map
 *
 * Fetches concepts and mastery in parallel (two requests, one Promise.all).
 * Each card shows:
 *  - step number, name, description, prerequisite names
 *  - mastery bar (green = strong ≥70, orange = average 40-69, red = weak <40,
 *    grey = not yet attempted)
 *  - lock icon + "Complete X first" when is_locked === true
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  getConcepts,
  getMastery,
  getToken,
  removeToken,
  type ConceptListItem,
  type ConceptMasteryItem,
} from "@/lib/api";

// ---------------------------------------------------------------------------
// Small helpers
// ---------------------------------------------------------------------------

function masteryBarColor(status: string | null): string {
  if (status === "strong") return "bg-green-500";
  if (status === "average") return "bg-orange-400";
  if (status === "weak") return "bg-red-500";
  return "bg-zinc-200 dark:bg-zinc-700"; // not attempted
}

function masteryLabel(item: ConceptMasteryItem): string {
  if (item.score === null) return "Not attempted";
  return `${item.score}/100 · ${item.status}`;
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------

export default function LearnPage() {
  const router = useRouter();
  const [concepts, setConcepts] = useState<ConceptListItem[]>([]);
  const [masteryMap, setMasteryMap] = useState<Record<number, ConceptMasteryItem>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    // Fetch concepts and mastery in parallel — only one round trip delay.
    Promise.all([getConcepts(token), getMastery(token)])
      .then(([conceptList, masteryList]) => {
        setConcepts(conceptList);
        // Index mastery by concept_id for O(1) lookup in render.
        const map: Record<number, ConceptMasteryItem> = {};
        for (const m of masteryList) map[m.concept_id] = m;
        setMasteryMap(map);
      })
      .catch((err: unknown) => {
        if (err instanceof Error && err.message === "UNAUTHORIZED") {
          removeToken();
          router.replace("/login");
          return;
        }
        setError(err instanceof Error ? err.message : "Failed to load.");
      })
      .finally(() => setLoading(false));
  }, [router]);

  if (loading) {
    return (
      <main className="mx-auto w-full max-w-2xl px-6 py-16">
        <p className="text-sm text-zinc-500">Loading…</p>
      </main>
    );
  }

  if (error) {
    return (
      <main className="mx-auto w-full max-w-2xl px-6 py-16">
        <p className="text-sm text-red-600" role="alert">{error}</p>
      </main>
    );
  }

  const nameById = Object.fromEntries(concepts.map((c) => [c.id, c.name]));

  return (
    <main className="mx-auto w-full max-w-2xl px-6 py-16">
      {/* Header */}
      <Link
        href="/dashboard"
        className="text-sm text-zinc-500 hover:text-zinc-800 dark:hover:text-zinc-200"
      >
        ← Dashboard
      </Link>
      <h1 className="mt-2 text-2xl font-semibold tracking-tight">Learning Path</h1>
      <p className="mt-1 text-sm text-zinc-500">
        {concepts.length} concept{concepts.length !== 1 ? "s" : ""} · work through them in order
      </p>

      {/* Concept list */}
      <ol className="mt-10 flex flex-col gap-4">
        {concepts.map((concept, idx) => {
          const mastery = masteryMap[concept.id] ?? null;
          const prereqNames = concept.prerequisite_ids.map(
            (id) => nameById[id] ?? "Unknown",
          );
          // Find locked prerequisite names for the lock message.
          const lockedPrereqNames = concept.is_locked
            ? concept.prerequisite_ids
                .filter((id) => {
                  const m = masteryMap[id];
                  return !m || m.score === null || m.score < 60;
                })
                .map((id) => nameById[id] ?? "Unknown")
            : [];

          const barWidth = mastery?.score != null ? `${mastery.score}%` : "0%";
          const barColor = masteryBarColor(mastery?.status ?? null);

          return (
            <li key={concept.id}>
              {concept.is_locked ? (
                /* Locked — not a link, greyed out */
                <div className="rounded-2xl border border-zinc-200 bg-zinc-50 p-5 opacity-60 dark:border-zinc-800 dark:bg-zinc-900">
                  <ConceptCardInner
                    idx={idx}
                    concept={concept}
                    prereqNames={prereqNames}
                    barWidth={barWidth}
                    barColor={barColor}
                    masteryLabel={masteryLabel(mastery ?? { concept_id: concept.id, concept_slug: concept.slug, concept_name: concept.name, score: null, status: null, is_locked: true })}
                    lockMessage={
                      lockedPrereqNames.length > 0
                        ? `Complete ${lockedPrereqNames.join(", ")} first`
                        : "Locked"
                    }
                  />
                </div>
              ) : (
                /* Unlocked — full interactive link */
                <Link
                  href={`/learn/${concept.slug}`}
                  className="group block rounded-2xl border border-zinc-200 bg-white p-5 transition-colors hover:border-zinc-400 dark:border-zinc-800 dark:bg-zinc-950 dark:hover:border-zinc-600"
                >
                  <ConceptCardInner
                    idx={idx}
                    concept={concept}
                    prereqNames={prereqNames}
                    barWidth={barWidth}
                    barColor={barColor}
                    masteryLabel={masteryLabel(mastery ?? { concept_id: concept.id, concept_slug: concept.slug, concept_name: concept.name, score: null, status: null, is_locked: false })}
                    lockMessage={null}
                  />
                </Link>
              )}
            </li>
          );
        })}
      </ol>
    </main>
  );
}

// ---------------------------------------------------------------------------
// Inner card content — shared between locked (div) and unlocked (Link)
// ---------------------------------------------------------------------------

function ConceptCardInner({
  idx,
  concept,
  prereqNames,
  barWidth,
  barColor,
  masteryLabel: label,
  lockMessage,
}: {
  idx: number;
  concept: ConceptListItem;
  prereqNames: string[];
  barWidth: string;
  barColor: string;
  masteryLabel: string;
  lockMessage: string | null;
}) {
  return (
    <div className="flex items-start gap-4">
      {/* Step number or lock icon */}
      <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-zinc-100 text-sm font-semibold text-zinc-600 dark:bg-zinc-800 dark:text-zinc-300">
        {lockMessage ? "🔒" : idx + 1}
      </span>

      <div className="min-w-0 flex-1">
        <div className="flex items-center justify-between gap-2">
          <h2 className="font-semibold text-zinc-900 group-hover:underline dark:text-zinc-100">
            {concept.name}
          </h2>
          {!lockMessage && (
            <span className="text-zinc-400 transition-transform group-hover:translate-x-0.5">→</span>
          )}
        </div>

        {concept.description && (
          <p className="mt-1 text-sm text-zinc-500 line-clamp-2">{concept.description}</p>
        )}

        {prereqNames.length > 0 && (
          <p className="mt-1.5 text-xs text-zinc-400">
            Requires: <span className="font-medium text-zinc-500">{prereqNames.join(", ")}</span>
          </p>
        )}

        {/* Mastery bar */}
        <div className="mt-2.5">
          <div className="flex items-center justify-between mb-1">
            <span className="text-xs text-zinc-400">{label}</span>
          </div>
          <div className="h-1.5 w-full rounded-full bg-zinc-100 dark:bg-zinc-800">
            <div
              className={`h-1.5 rounded-full transition-all ${barColor}`}
              style={{ width: barWidth }}
            />
          </div>
        </div>

        {/* Lock message */}
        {lockMessage && (
          <p className="mt-2 text-xs font-medium text-amber-600 dark:text-amber-400">
            🔒 {lockMessage}
          </p>
        )}
      </div>
    </div>
  );
}
