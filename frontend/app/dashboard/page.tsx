"use client";

/**
 * Dashboard — /dashboard  (Phase 2 placeholder)
 *
 * On mount: reads the token from localStorage and calls GET /api/auth/me.
 * - No token or 401 → redirect to /login.
 * - Success → show the user's name and a minimal welcome card.
 *
 * Full dashboard content is built in later phases.
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getMe, getToken, removeToken, type UserResponse } from "@/lib/api";

export default function DashboardPage() {
  const router = useRouter();

  const [user, setUser] = useState<UserResponse | null>(null);
  // "loading" covers the initial auth check; we don't show anything until it's done.
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = getToken();

    if (!token) {
      router.replace("/login");
      return;
    }

    getMe(token)
      .then((data) => setUser(data))
      .catch((err: unknown) => {
        // "UNAUTHORIZED" means the token is missing or expired.
        if (err instanceof Error && err.message === "UNAUTHORIZED") {
          removeToken();
          router.replace("/login");
        }
        // Any other error (network down, etc.) — stay on the page;
        // the user can refresh. We just stop showing the spinner.
      })
      .finally(() => setLoading(false));
  }, [router]);

  // Show nothing while the auth check runs to avoid a flash of the page.
  if (loading) {
    return (
      <main className="mx-auto flex w-full max-w-xl flex-1 flex-col justify-center px-6 py-16">
        <p className="text-sm text-zinc-500">Loading…</p>
      </main>
    );
  }

  if (!user) {
    // Auth check failed for a non-401 reason. Give the user a way out.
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
        <button
          type="button"
          onClick={handleSignOut}
          className="mt-1 rounded-full border border-zinc-300 px-4 py-1.5 text-sm font-medium hover:bg-zinc-100 dark:border-zinc-700 dark:hover:bg-zinc-800"
        >
          Sign out
        </button>
      </div>

      {/* Placeholder info card */}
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
        <Link
          href="/learn"
          className="flex items-center justify-between rounded-xl border border-zinc-200 bg-white px-5 py-3.5 text-sm font-medium hover:border-zinc-400 dark:border-zinc-800 dark:bg-zinc-950 dark:hover:border-zinc-600"
        >
          <span>Start learning →</span>
          <span className="text-zinc-400">Learning Path</span>
        </Link>
      </section>

      <p className="mt-6 text-sm text-zinc-400">
        Full dashboard coming in a later phase. ✦
      </p>
    </main>
  );
}
