"use client";

/**
 * Dashboard — /dashboard
 *
 * Shows user profile, quick links, and the "Today's Plan" coach card.
 * The plan card fetches the latest plan on mount and allows refreshing
 * it via POST. Clip steps open the existing video modal; quiz steps
 * link to the concept's quiz page.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  generatePlan,
  getLatestPlan,
  getMe,
  getToken,
  removeToken,
  type PlanStep,
  type StudyPlanOut,
  type UserResponse,
} from "@/lib/api";

// ---------------------------------------------------------------------------
// Tiny video modal — same pattern as the segment modal on the concept page.
// Defined here so the dashboard has no dependency on the learn pages.
// ---------------------------------------------------------------------------

function ClipModal({
  title,
  youtubeId,
  startSec,
  onClose,
}: {
  title: string;
  youtubeId: string;
  startSec: number;
  onClose: () => void;
}) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => { dialogRef.current?.showModal(); }, []);

  function handleBackdropClick(e: React.MouseEvent<HTMLDialogElement>) {
    if (e.target === dialogRef.current) onClose();
  }

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    const handleCancel = () => onClose();
    dialog.addEventListener("cancel", handleCancel);
    return () => dialog.removeEventListener("cancel", handleCancel);
  }, [onClose]);

  const isPlaceholder = youtubeId.startsWith("REPLACE_ME");
  const embedUrl = isPlaceholder
    ? null
    : `https://www.youtube-nocookie.com/embed/${youtubeId}?start=${startSec}&autoplay=1&rel=0`;

  return (
    <dialog
      ref={dialogRef}
      onClick={handleBackdropClick}
      style={{ position: "fixed", inset: 0, margin: "auto" }}
      className="w-[calc(100%-2rem)] max-w-2xl max-h-[90dvh] overflow-y-auto rounded-2xl border border-zinc-200 bg-white p-0 shadow-xl backdrop:bg-black/60 dark:border-zinc-700 dark:bg-zinc-900"
    >
      <div className="flex items-center justify-between border-b border-zinc-200 px-5 py-4 dark:border-zinc-700">
        <h2 className="font-semibold text-zinc-900 dark:text-zinc-100">{title}</h2>
        <button type="button" onClick={onClose} aria-label="Close"
          className="rounded-full p-1 text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-200">
          ✕
        </button>
      </div>
      <div className="p-5">
        {isPlaceholder ? (
          <div className="flex h-48 items-center justify-center rounded-xl bg-zinc-100 dark:bg-zinc-800">
            <p className="text-sm text-zinc-500">Video not available yet.</p>
          </div>
        ) : (
          <div className="relative aspect-video w-full overflow-hidden rounded-xl bg-black">
            <iframe src={embedUrl!} title={title}
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen className="absolute inset-0 h-full w-full" />
          </div>
        )}
      </div>
    </dialog>
  );
}

// ---------------------------------------------------------------------------
// Step icon helper
// ---------------------------------------------------------------------------

function stepIcon(type: string): string {
  if (type === "watch_clip") return "▶";
  if (type === "retake_quiz") return "✎";
  return "○"; // revise
}

function sourceLabel(source: string) {
  if (source === "agent") {
    return (
      <span className="rounded-full bg-blue-100 px-2 py-0.5 text-xs font-medium text-blue-700 dark:bg-blue-900/40 dark:text-blue-300">
        AI plan
      </span>
    );
  }
  return (
    <span className="rounded-full bg-zinc-100 px-2 py-0.5 text-xs font-medium text-zinc-500 dark:bg-zinc-800 dark:text-zinc-400">
      Rule-based plan
    </span>
  );
}

// ---------------------------------------------------------------------------
// Today's Plan card
// ---------------------------------------------------------------------------

function TodaysPlanCard({ token }: { token: string }) {
  const [plan, setPlan] = useState<StudyPlanOut | null>(null);
  const [planLoading, setPlanLoading] = useState(true);
  const [planError, setPlanError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [activeClip, setActiveClip] = useState<PlanStep | null>(null);
  const closeClip = useCallback(() => setActiveClip(null), []);

  useEffect(() => {
    getLatestPlan(token)
      .then(setPlan)
      .catch((err: unknown) => {
        // 404 is expected when the user hasn't taken a quiz yet.
        if (err instanceof Error && err.message === "NOT_FOUND") {
          setPlan(null);
        } else {
          setPlanError(err instanceof Error ? err.message : "Failed to load plan.");
        }
      })
      .finally(() => setPlanLoading(false));
  }, [token]);

  async function handleRefresh() {
    setRefreshing(true);
    setPlanError(null);
    try {
      const newPlan = await generatePlan(token);
      setPlan(newPlan);
    } catch (err: unknown) {
      if (err instanceof Error && err.message === "RATE_LIMITED") {
        // Rate limited — navigate to dashboard (this IS the dashboard; just show a note).
        setPlanError("Please wait 30 seconds before refreshing again.");
      } else {
        setPlanError(err instanceof Error ? err.message : "Failed to generate plan.");
      }
    } finally {
      setRefreshing(false);
    }
  }

  return (
    <>
      <section className="mt-6 rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-950">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold">Today&apos;s Plan</h2>
            {plan && sourceLabel(plan.source)}
          </div>
          <button
            type="button"
            onClick={handleRefresh}
            disabled={refreshing || planLoading}
            className="rounded-full border border-zinc-300 px-3 py-1 text-xs font-medium hover:bg-zinc-100 disabled:cursor-not-allowed disabled:opacity-40 dark:border-zinc-700 dark:hover:bg-zinc-800"
          >
            {refreshing ? "Thinking…" : "Refresh plan"}
          </button>
        </div>

        {planLoading && (
          <p className="mt-4 text-sm text-zinc-500">Loading…</p>
        )}

        {!planLoading && planError && (
          <p className="mt-4 text-sm text-red-600" role="alert">{planError}</p>
        )}

        {!planLoading && !planError && !plan && (
          <p className="mt-4 text-sm text-zinc-500">
            No plan yet.{" "}
            <Link href="/learn" className="underline underline-offset-4">Take a quiz first</Link>
            , then click &ldquo;Refresh plan&rdquo;.
          </p>
        )}

        {!planLoading && plan && (
          <>
            <p className="mt-2 text-sm text-zinc-500">{plan.summary}</p>
            <ul className="mt-4 flex flex-col gap-2">
              {plan.steps.map((step, i) => (
                <li key={i} className="flex items-start gap-3">
                  <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-zinc-100 text-xs text-zinc-500 dark:bg-zinc-800">
                    {stepIcon(step.type)}
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="text-sm text-zinc-700 dark:text-zinc-300">{step.reason}</p>
                    {step.type === "watch_clip" && step.segment_youtube_id && (
                      <button
                        type="button"
                        onClick={() => setActiveClip(step)}
                        className="mt-1 text-xs font-medium text-blue-600 underline underline-offset-2 dark:text-blue-400"
                      >
                        ▶ {step.segment_title ?? "Watch clip"}
                      </button>
                    )}
                    {step.type === "retake_quiz" && (
                      <Link
                        href={`/learn/${step.concept_slug}/quiz`}
                        className="mt-1 block text-xs font-medium text-zinc-500 underline underline-offset-2 dark:text-zinc-400"
                      >
                        Take quiz →
                      </Link>
                    )}
                  </div>
                </li>
              ))}
            </ul>
            <div className="mt-4 flex justify-end">
              <Link
                href="/coach/activity"
                className="text-xs text-zinc-400 underline underline-offset-2 hover:text-zinc-600"
              >
                View agent activity →
              </Link>
            </div>
          </>
        )}
      </section>

      {activeClip && activeClip.segment_youtube_id && (
        <ClipModal
          title={activeClip.segment_title ?? activeClip.concept_slug}
          youtubeId={activeClip.segment_youtube_id}
          startSec={activeClip.segment_start_sec ?? 0}
          onClose={closeClip}
        />
      )}
    </>
  );
}

// ---------------------------------------------------------------------------
// Dashboard page
// ---------------------------------------------------------------------------

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserResponse | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const t = getToken();
    if (!t) { router.replace("/login"); return; }
    setToken(t);

    getMe(t)
      .then(setUser)
      .catch((err: unknown) => {
        if (err instanceof Error && err.message === "UNAUTHORIZED") {
          removeToken(); router.replace("/login");
        }
      })
      .finally(() => setLoading(false));
  }, [router]);

  if (loading) {
    return (
      <main className="mx-auto flex w-full max-w-xl flex-1 flex-col justify-center px-6 py-16">
        <p className="text-sm text-zinc-500">Loading…</p>
      </main>
    );
  }

  if (!user || !token) {
    return (
      <main className="mx-auto flex w-full max-w-xl flex-1 flex-col justify-center px-6 py-16">
        <p className="text-sm text-red-600" role="alert">
          Could not load your profile. Check that the backend is running and try refreshing.
        </p>
      </main>
    );
  }

  function handleSignOut() {
    removeToken();
    router.push("/login");
  }

  return (
    <main className="mx-auto w-full max-w-xl px-6 py-16">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-zinc-500">LearnIQ</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight">
            Welcome back, {user.name}
          </h1>
        </div>
        <button type="button" onClick={handleSignOut}
          className="mt-1 rounded-full border border-zinc-300 px-4 py-1.5 text-sm font-medium hover:bg-zinc-100 dark:border-zinc-700 dark:hover:bg-zinc-800">
          Sign out
        </button>
      </div>

      {/* Account card */}
      <section className="mt-8 rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-950">
        <h2 className="text-base font-medium">Your account</h2>
        <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-3 text-sm">
          <dt className="text-zinc-500">Email</dt>
          <dd>{user.email}</dd>
          <dt className="text-zinc-500">Role</dt>
          <dd className="capitalize">{user.role}</dd>
          <dt className="text-zinc-500">Assessment</dt>
          <dd>{user.has_completed_assessment ? "Completed" : "Not started"}</dd>
        </dl>
      </section>

      {/* Quick links */}
      <section className="mt-6 flex flex-col gap-3">
        <Link href="/learn"
          className="flex items-center justify-between rounded-xl border border-zinc-200 bg-white px-5 py-3.5 text-sm font-medium hover:border-zinc-400 dark:border-zinc-800 dark:bg-zinc-950 dark:hover:border-zinc-600">
          <span>Start learning →</span>
          <span className="text-zinc-400">Learning Path</span>
        </Link>
      </section>

      {/* Today's Plan */}
      <TodaysPlanCard token={token} />
    </main>
  );
}
