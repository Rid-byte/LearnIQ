"use client";

import { useCallback, useEffect, useState } from "react";
import { getHealth, type HealthResponse } from "@/lib/api";

export default function HomePage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const loadHealth = useCallback(() => {
    setLoading(true);
    setError(null);
    setHealth(null);

    getHealth()
      .then((data) => setHealth(data))
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Could not reach the API.");
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    loadHealth();
  }, [loadHealth]);

  return (
    <main className="mx-auto flex w-full max-w-xl flex-1 flex-col justify-center px-6 py-16">
      <p className="text-sm font-medium text-zinc-500">LearnIQ</p>
      <h1 className="mt-2 text-3xl font-semibold tracking-tight">
        Learning that adapts to every student.
      </h1>
      <p className="mt-3 text-zinc-600 dark:text-zinc-400">
        Phase 1 setup check. This page calls <code>GET /api/health</code> from
        the browser so you can confirm the API and MySQL are up.
      </p>

      <section className="mt-8 rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-950">
        <h2 className="text-lg font-medium">API health</h2>
        {loading && <p className="mt-3 text-zinc-600">Checking the API…</p>}
        {!loading && error && (
          <p className="mt-3 text-red-700 dark:text-red-400" role="alert">
            {error}
          </p>
        )}
        {!loading && health && (
          <p className="mt-3 text-green-700 dark:text-green-400" role="status">
            API status: {health.status}. Database: {health.database}.
          </p>
        )}
        <button
          type="button"
          onClick={loadHealth}
          className="mt-5 rounded-full bg-zinc-900 px-4 py-2 text-sm font-medium text-white hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
        >
          Check again
        </button>
      </section>
    </main>
  );
}
