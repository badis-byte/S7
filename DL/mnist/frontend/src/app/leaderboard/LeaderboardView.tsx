"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import SiteHeader from "@/components/SiteHeader";
import { api } from "@/lib/api";
import type { Leaderboard } from "@/lib/types";

function formatTime(seconds: number | null): string {
  if (seconds === null) return "—";
  const m = Math.floor(seconds / 60);
  const s = Math.round(seconds % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

const MEDALS = ["🥇", "🥈", "🥉"];

export default function LeaderboardView() {
  const [data, setData] = useState<Leaderboard | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let alive = true;
    api
      .leaderboard(50)
      .then((result) => {
        if (alive) setData(result);
      })
      .catch(() => {
        if (alive) setFailed(true);
      });
    return () => {
      alive = false;
    };
  }, []);

  return (
    <div className="flex min-h-full flex-1 flex-col">
      <SiteHeader />
      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold tracking-tight text-ink">Leaderboard</h1>
          <p className="mt-1 text-sm text-muted">
            One row per player. Every round you complete adds to your totals — rank is by total
            score, then correct answers, then fastest completion.
          </p>
        </div>

        {failed && (
          <div className="card p-6">
            <p className="text-sm text-bad">Could not load the leaderboard right now.</p>
          </div>
        )}

        {!data && !failed && <p className="text-sm text-muted">Loading leaderboard…</p>}

        {data && !data.leaderboard_enabled && (
          <div className="card p-6">
            <p className="text-sm text-muted">
              The leaderboard is currently closed by the organisers.
            </p>
          </div>
        )}

        {data && data.leaderboard_enabled && data.entries.length === 0 && (
          <div className="card p-6">
            <p className="text-sm text-muted">
              No completed rounds yet. Be the first to set a score.
            </p>
            <Link href="/play" className="btn btn-primary mt-4">
              Start the challenge
            </Link>
          </div>
        )}

        {data && data.leaderboard_enabled && data.entries.length > 0 && (
          <div className="card overflow-hidden p-0">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-line text-xs uppercase tracking-wide text-muted">
                <tr>
                  <th className="px-4 py-3 font-semibold">#</th>
                  <th className="px-2 py-3 font-semibold">Name</th>
                  <th className="px-2 py-3 text-right font-semibold">Score</th>
                  <th className="px-2 py-3 text-right font-semibold">Correct</th>
                  <th className="px-4 py-3 text-right font-semibold">Time</th>
                </tr>
              </thead>
              <tbody>
                {data.entries.map((entry) => (
                  <tr key={entry.entry_id} className="border-b border-line/60 last:border-0">
                    <td className="px-4 py-3 font-mono text-muted">
                      {entry.rank <= 3 ? MEDALS[entry.rank - 1] : entry.rank}
                    </td>
                    <td className="px-2 py-3 text-ink">
                      {entry.nickname || <span className="text-muted">Anonymous</span>}
                    </td>
                    <td className="px-2 py-3 text-right font-mono font-bold text-ink">
                      {entry.total_score}
                    </td>
                    <td className="px-2 py-3 text-right font-mono text-muted">
                      {entry.correct_answers}/{entry.total_questions}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-muted">
                      {formatTime(entry.completion_time)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}
