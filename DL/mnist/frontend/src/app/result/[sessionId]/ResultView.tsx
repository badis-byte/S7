"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import SiteHeader from "@/components/SiteHeader";
import { ApiError, api } from "@/lib/api";
import type { SessionResults } from "@/lib/types";

function formatTime(seconds: number | null): string {
  if (seconds === null) return "—";
  const m = Math.floor(seconds / 60);
  const s = Math.round(seconds % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

export default function ResultView() {
  const params = useParams<{ sessionId: string }>();
  const sessionId = params.sessionId;

  const [data, setData] = useState<SessionResults | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!sessionId) return;
    let alive = true;
    api
      .sessionResults(sessionId)
      .then((result) => {
        if (alive) setData(result);
      })
      .catch((e: unknown) => {
        if (!alive) return;
        setError(
          e instanceof ApiError && e.status === 404
            ? "We could not find that result. The link may be incorrect."
            : "Could not load this result right now.",
        );
      });
    return () => {
      alive = false;
    };
  }, [sessionId]);

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2500);
    } catch {
      setError("Could not copy the link.");
    }
  }

  return (
    <div className="flex min-h-full flex-1 flex-col">
      <SiteHeader />
      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-8">
        {!data && !error && <p className="text-sm text-muted">Loading result…</p>}

        {error && (
          <div className="card p-6">
            <p className="text-sm text-bad">{error}</p>
            <Link href="/play" className="btn btn-primary mt-4">
              Take the challenge
            </Link>
          </div>
        )}

        {data && (
          <div className="flex flex-col gap-5">
            <div className="card p-6 text-center">
              <p className="text-xs uppercase tracking-wide text-muted">
                {data.nickname ? `${data.nickname}'s BRAINVERSE result` : "BRAINVERSE result"}
              </p>
              <p className="mt-1 font-mono text-5xl font-black text-ink">
                {data.session.total_score}
              </p>
              <p className="mt-1 text-sm text-muted">
                {data.session.correct_answers} / {data.session.total_questions} correct ·{" "}
                {Math.round(data.session.accuracy)}% accuracy ·{" "}
                {formatTime(data.session.completion_time)}
                {data.rank !== null ? ` · Rank #${data.rank}` : ""}
              </p>
              <div className="mt-5 flex flex-wrap justify-center gap-3">
                <button type="button" className="btn btn-ghost" onClick={copyLink}>
                  {copied ? "Link copied!" : "Copy link"}
                </button>
                <Link href="/play" className="btn btn-primary">
                  Beat this score
                </Link>
              </div>

              <p className="mt-4 rounded-lg border border-line bg-panel2 px-3 py-2 text-xs text-muted">
                <span className="font-semibold text-ink">Want a higher score?</span> Scores add up
                across rounds — play another category to climb the leaderboard.
              </p>
            </div>

            <div className="flex flex-col gap-3">
              <h2 className="text-sm font-semibold text-ink">Question breakdown</h2>
              {data.results.length === 0 && (
                <p className="text-sm text-muted">No questions were answered in this session.</p>
              )}
              {data.results.map((item) => (
                <div key={item.question_id} className="card flex items-start gap-3 p-4">
                  <span
                    className={`mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full text-xs font-bold text-white ${
                      item.is_correct ? "bg-good" : "bg-bad"
                    }`}
                    aria-label={item.is_correct ? "correct" : "incorrect"}
                  >
                    {item.is_correct ? "✓" : "✗"}
                  </span>
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-ink">{item.title}</p>
                    <p className="text-xs text-muted">
                      Your answer{" "}
                      <span className="font-mono text-ink">{item.confirmed_answer || "—"}</span>
                      {!item.is_correct && (
                        <>
                          {" · correct "}
                          <span className="font-mono text-ink">{item.correct_answer}</span>
                        </>
                      )}
                      {" · "}
                      {item.points_awarded} pts
                    </p>
                    <p className="mt-1 text-xs text-muted">{item.explanation}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
