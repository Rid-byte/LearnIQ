"use client";

/**
 * /learn/[topicSlug] — Concept detail page
 *
 * Shows the concept description and its segments as cards.
 * Clicking a card opens a modal with the YouTube embed
 * (youtube-nocookie.com) starting at start_sec.
 * If the youtube_id starts with "REPLACE_ME", the modal shows a placeholder
 * message instead of an empty or broken embed.
 *
 * Uses a plain <dialog> element — no extra library needed.
 * The slug is read from the page's params prop (not useParams) to avoid
 * the Next.js "URL data outside Suspense" dev warning.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  getConceptBySlug,
  getToken,
  removeToken,
  type ConceptDetail,
  type SegmentOut,
} from "@/lib/api";

// ---------------------------------------------------------------------------
// Modal
// ---------------------------------------------------------------------------

function SegmentModal({
  segment,
  onClose,
}: {
  segment: SegmentOut;
  onClose: () => void;
}) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  // Open the native dialog when the component mounts.
  useEffect(() => {
    dialogRef.current?.showModal();
  }, []);

  // Close on backdrop click (the dialog element itself, not its children).
  function handleBackdropClick(e: React.MouseEvent<HTMLDialogElement>) {
    if (e.target === dialogRef.current) onClose();
  }

  // Close on Escape key — browsers fire "cancel" on <dialog> for Escape.
  // We listen here so React state stays in sync when the user presses Escape.
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    const handleCancel = () => onClose();
    dialog.addEventListener("cancel", handleCancel);
    return () => dialog.removeEventListener("cancel", handleCancel);
  }, [onClose]);

  const isPlaceholder = segment.youtube_id.startsWith("REPLACE_ME");

  const embedUrl = isPlaceholder
    ? null
    : `https://www.youtube-nocookie.com/embed/${segment.youtube_id}?start=${segment.start_sec}&autoplay=1&rel=0`;

  return (
    <dialog
      ref={dialogRef}
      onClick={handleBackdropClick}
      // position:fixed + inset:0 + margin:auto centres the dialog in the
      // viewport on all browsers. max-height + overflow-y keep it usable on
      // short mobile screens. The ::backdrop pseudo-element is styled via the
      // Tailwind backdrop: variant below.
      style={{ position: "fixed", inset: 0, margin: "auto" }}
      className="w-[calc(100%-2rem)] max-w-2xl max-h-[90dvh] overflow-y-auto rounded-2xl border border-zinc-200 bg-white p-0 shadow-xl backdrop:bg-black/60 dark:border-zinc-700 dark:bg-zinc-900"
    >
      {/* Modal header */}
      <div className="flex items-center justify-between border-b border-zinc-200 px-5 py-4 dark:border-zinc-700">
        <h2 className="font-semibold text-zinc-900 dark:text-zinc-100">
          {segment.title}
        </h2>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close"
          className="rounded-full p-1 text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
        >
          ✕
        </button>
      </div>

      {/* Modal body */}
      <div className="p-5">
        {isPlaceholder ? (
          <div className="flex h-48 items-center justify-center rounded-xl bg-zinc-100 dark:bg-zinc-800">
            <p className="text-center text-sm text-zinc-500 px-4">
              Video ID not added yet — replace{" "}
              <code className="rounded bg-zinc-200 px-1 py-0.5 font-mono text-xs dark:bg-zinc-700">
                {segment.youtube_id}
              </code>{" "}
              in <code className="font-mono text-xs">content.json</code>.
            </p>
          </div>
        ) : (
          /* 16:9 responsive wrapper */
          <div className="relative aspect-video w-full overflow-hidden rounded-xl bg-black">
            <iframe
              src={embedUrl!}
              title={segment.title}
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
              className="absolute inset-0 h-full w-full"
            />
          </div>
        )}

        {segment.end_sec != null && !isPlaceholder && (
          <p className="mt-3 text-xs text-zinc-400">
            Clip: {segment.start_sec}s – {segment.end_sec}s
          </p>
        )}
      </div>
    </dialog>
  );
}

// ---------------------------------------------------------------------------
// Page — slug comes from the params prop, not useParams(), to avoid the
// Next.js "URL data outside Suspense" warning on dynamic route pages.
// ---------------------------------------------------------------------------

type Props = {
  params: Promise<{ topicSlug: string }>;
};

export default function ConceptPage({ params }: Props) {
  const router = useRouter();

  const [topicSlug, setTopicSlug] = useState<string | null>(null);
  const [concept, setConcept] = useState<ConceptDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeSegment, setActiveSegment] = useState<SegmentOut | null>(null);

  // Unwrap the params Promise once on mount, then fetch the concept.
  useEffect(() => {
    params.then(({ topicSlug: slug }) => setTopicSlug(slug));
  }, [params]);

  useEffect(() => {
    if (topicSlug === null) return;

    const token = getToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    getConceptBySlug(topicSlug, token)
      .then(setConcept)
      .catch((err: unknown) => {
        if (err instanceof Error && err.message === "UNAUTHORIZED") {
          removeToken();
          router.replace("/login");
          return;
        }
        if (err instanceof Error && err.message === "NOT_FOUND") {
          setError("Concept not found.");
          return;
        }
        setError(
          err instanceof Error ? err.message : "Failed to load concept.",
        );
      })
      .finally(() => setLoading(false));
  }, [topicSlug, router]);

  const closeModal = useCallback(() => setActiveSegment(null), []);

  if (loading) {
    return (
      <main className="mx-auto w-full max-w-2xl px-6 py-16">
        <p className="text-sm text-zinc-500">Loading…</p>
      </main>
    );
  }

  if (error || !concept) {
    return (
      <main className="mx-auto w-full max-w-2xl px-6 py-16">
        <p className="text-sm text-red-600" role="alert">
          {error ?? "Something went wrong."}
        </p>
        <Link
          href="/learn"
          className="mt-4 inline-block text-sm text-zinc-500 underline underline-offset-4"
        >
          ← Back to Learning Path
        </Link>
      </main>
    );
  }

  return (
    <>
      <main className="mx-auto w-full max-w-2xl px-6 py-16">
        {/* Breadcrumb */}
        <Link
          href="/learn"
          className="text-sm text-zinc-500 hover:text-zinc-800 dark:hover:text-zinc-200"
        >
          ← Learning Path
        </Link>

        {/* Concept header */}
        <h1 className="mt-3 text-2xl font-semibold tracking-tight">
          {concept.name}
        </h1>

        {concept.description && (
          <p className="mt-3 text-sm leading-relaxed text-zinc-600 dark:text-zinc-400">
            {concept.description}
          </p>
        )}

        <p className="mt-2 text-xs text-zinc-400">
          {concept.question_count} practice question
          {concept.question_count !== 1 ? "s" : ""}
        </p>

        {/* Segments */}
        {concept.segments.length > 0 ? (
          <section className="mt-10">
            <h2 className="text-base font-semibold">Video Clips</h2>
            <ul className="mt-4 flex flex-col gap-3">
              {concept.segments.map((seg) => {
                const isPlaceholder = seg.youtube_id.startsWith("REPLACE_ME");
                return (
                  <li key={seg.id}>
                    <button
                      type="button"
                      onClick={() => setActiveSegment(seg)}
                      className="group flex w-full items-center gap-4 rounded-xl border border-zinc-200 bg-white px-4 py-3 text-left transition-colors hover:border-zinc-400 dark:border-zinc-800 dark:bg-zinc-950 dark:hover:border-zinc-600"
                    >
                      {/* Play icon */}
                      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-zinc-100 text-zinc-500 group-hover:bg-zinc-200 dark:bg-zinc-800 dark:group-hover:bg-zinc-700">
                        ▶
                      </span>

                      <div className="min-w-0 flex-1">
                        <p className="truncate font-medium text-zinc-900 dark:text-zinc-100">
                          {seg.title}
                        </p>
                        {isPlaceholder && (
                          <p className="text-xs text-amber-500">
                            Video ID not added yet
                          </p>
                        )}
                      </div>

                      <span className="shrink-0 text-sm text-zinc-400 transition-transform group-hover:translate-x-0.5">
                        →
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </section>
        ) : (
          <p className="mt-10 text-sm text-zinc-400">
            No video clips added yet.
          </p>
        )}
      </main>

      {/* Modal renders outside the main flow but inside the React tree */}
      {activeSegment && (
        <SegmentModal segment={activeSegment} onClose={closeModal} />
      )}
    </>
  );
}
