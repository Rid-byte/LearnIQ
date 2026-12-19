"use client";

/**
 * /learn/[topicSlug]/quiz — Quiz page
 *
 * Flow:
 *   1. Mount → fetch questions (GET /api/concepts/{slug}/quiz)
 *   2. Show one question at a time with "Question N of total" indicator
 *   3. User selects an option → "Next" button appears
 *   4. On the last question, "Submit" replaces "Next"; button disabled while in-flight
 *   5. After submit → show result screen inline (no navigation):
 *      score, per-question review, mastery before→after, next concept link
 *
 * Slug read from params prop to avoid the "URL data outside Suspense" warning.
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  generatePlan,
  getConceptQuiz,
  submitQuiz,
  getToken,
  removeToken,
  type QuizQuestionOut,
  type AnswerSubmit,
  type QuizResult,
} from "@/lib/api";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

const STATUS_COLOR: Record<string, string> = {
  strong: "text-green-600 dark:text-green-400",
  average: "text-orange-500 dark:text-orange-400",
  weak: "text-red-600 dark:text-red-400",
};

const OPTIONS: Array<"a" | "b" | "c" | "d"> = ["a", "b", "c", "d"];

function optionText(q: QuizQuestionOut, opt: "a" | "b" | "c" | "d"): string {
  return { a: q.option_a, b: q.option_b, c: q.option_c, d: q.option_d }[opt];
}

// ---------------------------------------------------------------------------
// Result screen
// ---------------------------------------------------------------------------

function ResultScreen({
  slug,
  result,
  questions,
  token,
}: {
  slug: string;
  result: QuizResult;
  questions: QuizQuestionOut[];
  token: string;
}) {
  const router = useRouter();
  const [planLoading, setPlanLoading] = useState(false);

  async function handleGetPlan() {
    setPlanLoading(true);
    try {
      await generatePlan(token);
    } catch (err: unknown) {
      if (err instanceof Error && err.message === "UNAUTHORIZED") {
        removeToken();
        router.push("/login");
        return;
      }
      // RATE_LIMITED or any other error — just go to dashboard; it shows existing plan.
    } finally {
      setPlanLoading(false);
    }
    router.push("/dashboard");
  }
  const qMap = Object.fromEntries(questions.map((q) => [q.id, q]));

  return (
    <div>
      {/* Score banner */}
      <div className="rounded-2xl border border-zinc-200 bg-white p-6 text-center dark:border-zinc-800 dark:bg-zinc-950">
        <p className="text-4xl font-bold tracking-tight">
          {result.score}/{result.total}
        </p>
        <p className="mt-1 text-sm text-zinc-500">
          {result.score === result.total
            ? "Perfect score! 🎉"
            : result.score >= result.total / 2
            ? "Good effort — keep going!"
            : "Keep practising — you'll get there!"}
        </p>
      </div>

      {/* Mastery update */}
      <div className="mt-4 rounded-2xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-950">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-zinc-400">
          Mastery
        </h2>
        <div className="mt-3 flex items-center gap-3 text-sm">
          {result.mastery_before ? (
            <>
              <span className="text-zinc-500">
                Before: <strong>{result.mastery_before.score}</strong>{" "}
                <span className={STATUS_COLOR[result.mastery_before.status] ?? ""}>
                  ({result.mastery_before.status})
                </span>
              </span>
              <span className="text-zinc-300 dark:text-zinc-600">→</span>
            </>
          ) : (
            <span className="text-zinc-400 italic">First attempt</span>
          )}
          {result.mastery_before && (
            <span className={`font-semibold ${STATUS_COLOR[result.mastery_after.status] ?? ""}`}>
              {result.mastery_after.score} ({result.mastery_after.status})
            </span>
          )}
          {!result.mastery_before && (
            <span className={`font-semibold ${STATUS_COLOR[result.mastery_after.status] ?? ""}`}>
              {result.mastery_after.score} ({result.mastery_after.status})
            </span>
          )}
        </div>
      </div>

      {/* Per-question review */}
      <section className="mt-6">
        <h2 className="text-base font-semibold">Review</h2>
        <ul className="mt-3 flex flex-col gap-4">
          {result.answers.map((ans, i) => {
            const q = qMap[ans.question_id];
            return (
              <li
                key={ans.question_id}
                className={`rounded-xl border p-4 ${
                  ans.is_correct
                    ? "border-green-200 bg-green-50 dark:border-green-900 dark:bg-green-950/30"
                    : "border-red-200 bg-red-50 dark:border-red-900 dark:bg-red-950/30"
                }`}
              >
                <p className="text-xs font-medium text-zinc-400 mb-1">Q{i + 1}</p>
                <p className="text-sm font-medium text-zinc-900 dark:text-zinc-100">
                  {ans.question_text}
                </p>

                <div className="mt-2 flex flex-col gap-1 text-sm">
                  {OPTIONS.map((opt) => {
                    if (!q) return null;
                    const text = optionText(q, opt);
                    const isCorrect = opt === ans.correct_option;
                    const isSelected = opt === ans.selected_option;
                    return (
                      <div
                        key={opt}
                        className={`flex items-start gap-2 rounded-lg px-3 py-1.5 ${
                          isCorrect
                            ? "bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200"
                            : isSelected
                            ? "bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300"
                            : "text-zinc-500"
                        }`}
                      >
                        <span className="shrink-0 font-mono font-bold uppercase">{opt}.</span>
                        <span>{text}</span>
                        {isCorrect && (
                          <span className="ml-auto shrink-0 text-xs font-semibold text-green-700 dark:text-green-300">
                            ✓ correct
                          </span>
                        )}
                        {isSelected && !isCorrect && (
                          <span className="ml-auto shrink-0 text-xs font-semibold text-red-600 dark:text-red-400">
                            ✗ your answer
                          </span>
                        )}
                      </div>
                    );
                  })}
                </div>

                {ans.explanation && (
                  <p className="mt-2 text-xs text-zinc-500 italic">{ans.explanation}</p>
                )}
              </li>
            );
          })}
        </ul>
      </section>

      {/* Navigation */}
      <div className="mt-8 flex flex-col gap-3">
        <div className="flex gap-3">
          <Link
            href={`/learn/${slug}`}
            className="flex-1 rounded-full border border-zinc-300 py-2.5 text-center text-sm font-medium hover:bg-zinc-100 dark:border-zinc-700 dark:hover:bg-zinc-800"
          >
            ← Back to concept
          </Link>
          <Link
            href="/learn"
            className="flex-1 rounded-full bg-zinc-900 py-2.5 text-center text-sm font-medium text-white hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
          >
            Learning Path →
          </Link>
        </div>

        {/* Get my coach plan — calls generatePlan then navigates to dashboard */}
        <button
          type="button"
          onClick={handleGetPlan}
          disabled={planLoading}
          className="w-full rounded-full border border-blue-300 py-2.5 text-sm font-medium text-blue-700 hover:bg-blue-50 disabled:cursor-not-allowed disabled:opacity-40 dark:border-blue-700 dark:text-blue-400 dark:hover:bg-blue-950/30"
        >
          {planLoading ? "Building your plan…" : "Get my coach plan →"}
        </button>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Quiz screen (one question at a time)
// ---------------------------------------------------------------------------

type Props = { params: Promise<{ topicSlug: string }> };

export default function QuizPage({ params }: Props) {
  const router = useRouter();

  const [slug, setSlug] = useState<string | null>(null);
  const [questions, setQuestions] = useState<QuizQuestionOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Per-question answer state: { [question_id]: selected_option }
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [currentIdx, setCurrentIdx] = useState(0);

  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<QuizResult | null>(null);

  // Unwrap params once.
  useEffect(() => {
    params.then(({ topicSlug }) => setSlug(topicSlug));
  }, [params]);

  // Fetch questions when slug is known.
  useEffect(() => {
    if (!slug) return;
    const token = getToken();
    if (!token) { router.replace("/login"); return; }

    getConceptQuiz(slug, token)
      .then(setQuestions)
      .catch((err: unknown) => {
        if (err instanceof Error && err.message === "UNAUTHORIZED") {
          removeToken(); router.replace("/login"); return;
        }
        // LOCKED:... message — show it clearly.
        const msg = err instanceof Error ? err.message : "Failed to load quiz.";
        setError(msg.startsWith("LOCKED:") ? msg.slice(7) : msg);
      })
      .finally(() => setLoading(false));
  }, [slug, router]);

  async function handleSubmit() {
    if (!slug) return;
    const token = getToken();
    if (!token) { removeToken(); router.replace("/login"); return; }

    const payload: AnswerSubmit[] = questions.map((q) => ({
      question_id: q.id,
      selected_option: answers[q.id] ?? "a", // fallback should not occur; all answered before submit
    }));

    setSubmitting(true);
    try {
      const res = await submitQuiz(slug, payload, token);
      setResult(res);
    } catch (err: unknown) {
      if (err instanceof Error && err.message === "UNAUTHORIZED") {
        removeToken(); router.replace("/login"); return;
      }
      setError(err instanceof Error ? err.message : "Failed to submit quiz.");
    } finally {
      setSubmitting(false);
    }
  }

  // ---- Render states ----

  if (loading) {
    return (
      <main className="mx-auto w-full max-w-xl px-6 py-16">
        <p className="text-sm text-zinc-500">Loading quiz…</p>
      </main>
    );
  }

  if (error) {
    return (
      <main className="mx-auto w-full max-w-xl px-6 py-16">
        <p className="text-sm text-red-600" role="alert">{error}</p>
        <Link href={slug ? `/learn/${slug}` : "/learn"}
          className="mt-4 inline-block text-sm text-zinc-500 underline underline-offset-4">
          ← Back to concept
        </Link>
      </main>
    );
  }

  if (questions.length === 0) {
    return (
      <main className="mx-auto w-full max-w-xl px-6 py-16">
        <p className="text-sm text-zinc-500">No questions available for this concept yet.</p>
        <Link href={slug ? `/learn/${slug}` : "/learn"}
          className="mt-4 inline-block text-sm text-zinc-500 underline underline-offset-4">
          ← Back
        </Link>
      </main>
    );
  }

  const total = questions.length;
  const current = questions[currentIdx];
  const selectedNow = answers[current.id];
  const isLast = currentIdx === total - 1;
  // All questions need an answer before submit is allowed.
  const allAnswered = questions.every((q) => answers[q.id] !== undefined);

  return (
    <main className="mx-auto w-full max-w-xl px-6 py-16">
      {/* Breadcrumb */}
      <Link href={slug ? `/learn/${slug}` : "/learn"}
        className="text-sm text-zinc-500 hover:text-zinc-800 dark:hover:text-zinc-200">
        ← Back to concept
      </Link>

      {result ? (
        // ---- Result screen ----
        <div className="mt-6">
          <ResultScreen slug={slug!} result={result} questions={questions} token={getToken() ?? ""} />
        </div>
      ) : (
        // ---- Quiz screen ----
        <div className="mt-6">
          {/* Progress */}
          <div className="flex items-center justify-between text-xs text-zinc-400 mb-1">
            <span>Question {currentIdx + 1} of {total}</span>
            <span>{Object.keys(answers).length}/{total} answered</span>
          </div>
          <div className="h-1.5 w-full rounded-full bg-zinc-100 dark:bg-zinc-800 mb-6">
            <div
              className="h-1.5 rounded-full bg-zinc-900 transition-all dark:bg-zinc-100"
              style={{ width: `${((currentIdx + 1) / total) * 100}%` }}
            />
          </div>

          {/* Question card */}
          <div className="rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-950">
            <p className="text-xs font-medium uppercase tracking-wide text-zinc-400 mb-3">
              {current.difficulty}
            </p>
            <p className="text-base font-medium leading-relaxed text-zinc-900 dark:text-zinc-100">
              {current.question_text}
            </p>

            {/* Options */}
            <ul className="mt-5 flex flex-col gap-2">
              {OPTIONS.map((opt) => {
                const isSelected = selectedNow === opt;
                return (
                  <li key={opt}>
                    <button
                      type="button"
                      onClick={() =>
                        setAnswers((prev) => ({ ...prev, [current.id]: opt }))
                      }
                      className={`flex w-full items-center gap-3 rounded-xl border px-4 py-3 text-left text-sm transition-colors ${
                        isSelected
                          ? "border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-900"
                          : "border-zinc-200 bg-white hover:border-zinc-400 dark:border-zinc-700 dark:bg-zinc-900 dark:hover:border-zinc-500"
                      }`}
                    >
                      <span className="shrink-0 font-mono font-bold uppercase">{opt}.</span>
                      <span>{optionText(current, opt)}</span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>

          {/* Navigation */}
          <div className="mt-5 flex gap-3">
            {currentIdx > 0 && (
              <button
                type="button"
                onClick={() => setCurrentIdx((i) => i - 1)}
                className="rounded-full border border-zinc-300 px-5 py-2.5 text-sm font-medium hover:bg-zinc-100 dark:border-zinc-700 dark:hover:bg-zinc-800"
              >
                ← Previous
              </button>
            )}

            {!isLast && (
              <button
                type="button"
                disabled={!selectedNow}
                onClick={() => setCurrentIdx((i) => i + 1)}
                className="ml-auto rounded-full bg-zinc-900 px-6 py-2.5 text-sm font-medium text-white hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-40 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
              >
                Next →
              </button>
            )}

            {isLast && (
              <button
                type="button"
                disabled={!allAnswered || submitting}
                onClick={handleSubmit}
                className="ml-auto rounded-full bg-zinc-900 px-6 py-2.5 text-sm font-medium text-white hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-40 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
              >
                {submitting ? "Submitting…" : "Submit →"}
              </button>
            )}
          </div>

          {/* You can go back and change answers note */}
          <p className="mt-3 text-xs text-zinc-400 text-center">
            You can go back and change answers before submitting.
          </p>
        </div>
      )}
    </main>
  );
}
