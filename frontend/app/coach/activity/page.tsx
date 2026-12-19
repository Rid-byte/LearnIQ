"use client";

/**
 * /coach/activity — Agent Activity page
 *
 * Shows a readable timeline of the latest agent run: each tool called,
 * a human-readable summary of the input and output, and the duration.
 * Useful for the viva demo to show the agent's reasoning step by step.
 *
 * The user can switch between runs using the run list on the left.
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  getCoachRuns,
  getCoachRun,
  getToken,
  removeToken,
  type AgentLogEntry,
  type RunListItem,
} from "@/lib/api";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/** Convert a tool_name to a readable label. */
function toolLabel(name: string): string {
  const labels: Record<string, string> = {
    get_mastery: "Get Mastery Scores",
    get_recent_mistakes: "Get Recent Mistakes",
    trace_prerequisites: "Trace Prerequisites",
    find_video_segment: "Find Video Segment",
    save_plan: "Save Plan",
    fallback_rules: "Fallback Rules",
  };
  return labels[name] ?? name;
}

/** Summarise tool_input as a short readable string. */
function inputSummary(entry: AgentLogEntry): string {
  const inp = entry.tool_input;
  if (!inp || Object.keys(inp).length === 0) return "—";
  if (inp.concept_slug) return `concept: ${inp.concept_slug}`;
  if (inp.reason) return `reason: ${inp.reason}`;
  if (inp.steps && Array.isArray(inp.steps)) return `${(inp.steps as unknown[]).length} step(s)`;
  return JSON.stringify(inp).slice(0, 80);
}

/** Summarise tool_output as a short readable string. */
function outputSummary(entry: AgentLogEntry): string {
  const out = entry.tool_output;
  if (!out) return "—";
  if (out.error) return `Error: ${out.error}`;
  const result = out.result;
  if (Array.isArray(result)) return `${result.length} item(s) returned`;
  if (result && typeof result === "object") {
    // trace_prerequisites returns { chain, weakest_slug }
    if ("weakest_slug" in (result as object))
      return `Root cause: ${(result as Record<string, unknown>).weakest_slug}`;
    // save_plan returns the plan object
    if ("id" in (result as object))
      return `Plan saved (id ${(result as Record<string, unknown>).id})`;
  }
  if (typeof result === "string") return result.slice(0, 80);
  if (out.steps && Array.isArray(out.steps)) return `${(out.steps as unknown[]).length} steps saved`;
  return JSON.stringify(out).slice(0, 80);
}

function formatMs(ms: number): string {
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleString();
}

function sourceChip(source: string) {
  if (source === "agent") {
    return (
      <span className="rounded-full bg-blue-100 px-2 py-0.5 text-xs font-medium text-blue-700 dark:bg-blue-900/40 dark:text-blue-300">
        AI
      </span>
    );
  }
  return (
    <span className="rounded-full bg-zinc-100 px-2 py-0.5 text-xs font-medium text-zinc-500 dark:bg-zinc-800">
      Rule-based
    </span>
  );
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------

export default function ActivityPage() {
  const router = useRouter();

  const [runs, setRuns] = useState<RunListItem[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [entries, setEntries] = useState<AgentLogEntry[]>([]);
  const [runsLoading, setRunsLoading] = useState(true);
  const [entriesLoading, setEntriesLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Load run list on mount.
  useEffect(() => {
    const token = getToken();
    if (!token) { router.replace("/login"); return; }

    getCoachRuns(token)
      .then((data) => {
        setRuns(data);
        // Auto-select the latest run.
        if (data.length > 0) setSelectedRunId(data[0].run_id);
      })
      .catch((err: unknown) => {
        if (err instanceof Error && err.message === "UNAUTHORIZED") {
          removeToken(); router.replace("/login"); return;
        }
        setError(err instanceof Error ? err.message : "Failed to load runs.");
      })
      .finally(() => setRunsLoading(false));
  }, [router]);

  // Load entries whenever selected run changes.
  useEffect(() => {
    if (!selectedRunId) return;
    const token = getToken();
    if (!token) { router.replace("/login"); return; }

    setEntriesLoading(true);
    setEntries([]);
    getCoachRun(selectedRunId, token)
      .then(setEntries)
      .catch((err: unknown) => {
        if (err instanceof Error && err.message === "UNAUTHORIZED") {
          removeToken(); router.replace("/login"); return;
        }
        setError(err instanceof Error ? err.message : "Failed to load run.");
      })
      .finally(() => setEntriesLoading(false));
  }, [selectedRunId, router]);

  if (runsLoading) {
    return (
      <main className="mx-auto w-full max-w-4xl px-6 py-16">
        <p className="text-sm text-zinc-500">Loading…</p>
      </main>
    );
  }

  if (error) {
    return (
      <main className="mx-auto w-full max-w-4xl px-6 py-16">
        <p className="text-sm text-red-600" role="alert">{error}</p>
        <Link href="/dashboard" className="mt-4 inline-block text-sm text-zinc-500 underline underline-offset-4">
          ← Dashboard
        </Link>
      </main>
    );
  }

  return (
    <main className="mx-auto w-full max-w-4xl px-6 py-16">
      {/* Header */}
      <Link href="/dashboard"
        className="text-sm text-zinc-500 hover:text-zinc-800 dark:hover:text-zinc-200">
        ← Dashboard
      </Link>
      <h1 className="mt-2 text-2xl font-semibold tracking-tight">Agent Activity</h1>
      <p className="mt-1 text-sm text-zinc-500">
        Step-by-step trace of each coach agent run. Useful for understanding how the plan was built.
      </p>

      {runs.length === 0 ? (
        <p className="mt-8 text-sm text-zinc-500">
          No runs yet. Take a quiz and generate a plan from the dashboard first.
        </p>
      ) : (
        <div className="mt-8 flex gap-6">
          {/* Run list sidebar */}
          <aside className="w-52 shrink-0">
            <p className="text-xs font-semibold uppercase tracking-wide text-zinc-400 mb-2">
              Runs
            </p>
            <ul className="flex flex-col gap-1">
              {runs.map((run) => (
                <li key={run.run_id}>
                  <button
                    type="button"
                    onClick={() => setSelectedRunId(run.run_id)}
                    className={`w-full rounded-lg px-3 py-2 text-left text-xs transition-colors ${
                      selectedRunId === run.run_id
                        ? "bg-zinc-900 text-white dark:bg-zinc-100 dark:text-zinc-900"
                        : "hover:bg-zinc-100 dark:hover:bg-zinc-800"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-1 mb-0.5">
                      {sourceChip(run.source)}
                      <span className="text-zinc-400">{run.step_count} step{run.step_count !== 1 ? "s" : ""}</span>
                    </div>
                    <span className="text-zinc-500">
                      {new Date(run.created_at).toLocaleDateString()}{" "}
                      {new Date(run.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </aside>

          {/* Timeline */}
          <div className="min-w-0 flex-1">
            {entriesLoading && (
              <p className="text-sm text-zinc-500">Loading steps…</p>
            )}

            {!entriesLoading && entries.length === 0 && (
              <p className="text-sm text-zinc-500">No steps recorded for this run.</p>
            )}

            {!entriesLoading && entries.length > 0 && (
              <ol className="relative flex flex-col gap-0">
                {entries.map((entry, i) => (
                  <li key={entry.id} className="relative pl-8 pb-6">
                    {/* Vertical connector */}
                    {i < entries.length - 1 && (
                      <div className="absolute left-3 top-5 bottom-0 w-px bg-zinc-200 dark:bg-zinc-700" />
                    )}
                    {/* Circle */}
                    <div className={`absolute left-0 top-1 flex h-6 w-6 items-center justify-center rounded-full border-2 text-xs font-bold ${
                      entry.tool_name === "fallback_rules"
                        ? "border-amber-400 bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-400"
                        : entry.tool_name === "save_plan"
                        ? "border-green-400 bg-green-50 text-green-700 dark:bg-green-950/40 dark:text-green-400"
                        : "border-zinc-300 bg-white text-zinc-500 dark:border-zinc-700 dark:bg-zinc-900"
                    }`}>
                      {entry.step_number}
                    </div>

                    {/* Card */}
                    <div className="rounded-xl border border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-950">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-sm text-zinc-900 dark:text-zinc-100">
                          {toolLabel(entry.tool_name)}
                        </span>
                        <span className="shrink-0 rounded-full bg-zinc-100 px-2 py-0.5 text-xs text-zinc-500 dark:bg-zinc-800">
                          {formatMs(entry.duration_ms)}
                        </span>
                      </div>

                      <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs">
                        <dt className="text-zinc-400">Input</dt>
                        <dd className="text-zinc-600 dark:text-zinc-400 break-words">
                          {inputSummary(entry)}
                        </dd>
                        <dt className="text-zinc-400">Output</dt>
                        <dd className={`break-words ${
                          String(entry.tool_output?.error)
                            ? "text-red-600 dark:text-red-400"
                            : "text-zinc-600 dark:text-zinc-400"
                        }`}>
                          {outputSummary(entry)}
                        </dd>
                      </dl>

                      <p className="mt-2 text-xs text-zinc-400">
                        {formatDate(entry.created_at)}
                      </p>
                    </div>
                  </li>
                ))}
              </ol>
            )}
          </div>
        </div>
      )}
    </main>
  );
}
