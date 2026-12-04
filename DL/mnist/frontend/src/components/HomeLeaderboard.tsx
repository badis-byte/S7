"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { Leaderboard } from "@/lib/types";

const MEDALS = ["🥇", "🥈", "🥉"];

// Live top-players board for the home page. One row per player, with totals
// accumulated across every round they have completed.
export default function HomeLeaderboard() {
  const [data, setData] = useState<Leaderboard | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let alive = true;
    api
      .leaderboard(5)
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

  if (failed) {
    return <p className="text-xs text-muted">The leaderboard is unavailable right now.</p>;
  }

  if (!data) {
    return <p className="text-xs text-muted">Loading the leaderboard…</p>;
  }

  if (!data.leaderboard_enabled) {
    return (
      <p className="text-xs text-muted">The leaderboard is currently closed by the organisers.</p>
    );
  }

  if (data.entries.length === 0) {
    return (
      <div className="flex flex-col items-start gap-3">
        <p className="text-xs text-muted">No completed rounds yet. Be the first to set a score.</p>
        <Link href="/play" className="btn btn-primary">
          Start the challenge
        </Link>
      </div>
    );
  }

  return (
    <ol className="flex flex-col gap-2">
      {data.entries.map((entry) => (
        <li
          key={entry.entry_id}
          className="flex items-center gap-3 rounded-lg border border-line/60 px-3 py-2"
        >
          <span className="w-6 shrink-0 text-center font-mono text-sm text-muted">
            {entry.rank <= 3 ? MEDALS[entry.rank - 1] : entry.rank}
          </span>
          <span className="min-w-0 flex-1 truncate text-sm text-ink">
            {entry.nickname || <span className="text-muted">Anonymous</span>}
          </span>
          <span className="shrink-0 font-mono text-xs text-muted">
            {entry.correct_answers}/{entry.total_questions}
          </span>
          <span className="w-14 shrink-0 text-right font-mono text-sm font-bold text-ink">
            {entry.total_score}
          </span>
        </li>
      ))}
    </ol>
  );
}
