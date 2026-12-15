"use client";

/**
 * /learn — Learning path map
 *
 * Shows all concepts as ordered cards. Each card displays the concept name,
 * description, and the names of any prerequisites resolved from the same list.
 * Requires login; redirects to /login otherwise.
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getConcepts, getToken, removeToken, type ConceptListItem } from "@/lib/api";

export default function LearnPage() {
  const router = useRouter();
  const [concepts, setConcepts] = useState<ConceptListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    getConcepts(token)
      .then(setConcepts)
      .catch((err: unknown) => {
        if (err instanceof Error && err.message === "UNAUTHORIZED") {
          removeToken();
          router.replace("/login");
          return;
        }
        setError(
          err instanceof Error ? err.message : "Failed to load concepts.",
        );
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
        <p className="text-sm text-red-600" role="alert">
          {error}
        </p>
      </main>
    );
  }

  // Build a quick id→name map so prerequisite names can be resolved inline.
  const nameById = Object.fromEntries(concepts.map((c) => [c.id, c.name]));

  return (
    <main className="mx-auto w-full max-w-2xl px-6 py-16">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <Link
            href="/dashboard"
            className="text-sm text-zinc-500 hover:text-zinc-800 dark:hover:text-zinc-200"
          >
            ← Dashboard
          </Link>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight">
            Learning Path
          </h1>
          <p className="mt-1 text-sm text-zinc-500">
            {concepts.length} concept{concepts.length !== 1 ? "s" : ""} · work
            through them in order
          </p>
        </div>
      </div>

      {/* Concept list */}
      <ol className="mt-10 flex flex-col gap-4">
        {concepts.map((concept, idx) => {
          const prereqNames = concept.prerequisite_ids.map(
            (id) => nameById[id] ?? "Unknown",
          );

          return (
            <li key={concept.id}>
              <Link
                href={`/learn/${concept.slug}`}
                className="group block rounded-2xl border border-zinc-200 bg-white p-5 transition-colors hover:border-zinc-400 dark:border-zinc-800 dark:bg-zinc-950 dark:hover:border-zinc-600"
              >
                <div className="flex items-start gap-4">
                  {/* Step number */}
                  <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-zinc-100 text-sm font-semibold text-zinc-600 dark:bg-zinc-800 dark:text-zinc-300">
                    {idx + 1}
                  </span>

                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <h2 className="font-semibold text-zinc-900 group-hover:underline dark:text-zinc-100">
                        {concept.name}
                      </h2>
                      <span className="text-zinc-400 transition-transform group-hover:translate-x-0.5">
                        →
                      </span>
                    </div>

                    {concept.description && (
                      <p className="mt-1 text-sm text-zinc-500 line-clamp-2">
                        {concept.description}
                      </p>
                    )}

                    {prereqNames.length > 0 && (
                      <p className="mt-2 text-xs text-zinc-400">
                        Requires:{" "}
                        <span className="font-medium text-zinc-500">
                          {prereqNames.join(", ")}
                        </span>
                      </p>
                    )}
                  </div>
                </div>
              </Link>
            </li>
          );
        })}
      </ol>
    </main>
  );
}
