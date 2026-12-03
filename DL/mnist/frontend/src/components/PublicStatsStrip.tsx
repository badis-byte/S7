"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { PublicStats } from "@/lib/types";

// Live campaign statistics — values come straight from the backend, never invented.
export default function PublicStatsStrip() {
  const [stats, setStats] = useState<PublicStats | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let alive = true;
    api
      .publicStats()
      .then((data) => {
        if (alive) setStats(data);
      })
      .catch(() => {
        if (alive) setFailed(true);
      });
    return () => {
      alive = false;
    };
  }, []);

  if (failed) {
    return (
      <p className="text-xs text-muted">
        Live statistics are unavailable right now.
      </p>
    );
  }

  if (!stats) {
    return <p className="text-xs text-muted">Loading live statistics…</p>;
  }

  const distributionMax = Math.max(1, ...Object.values(stats.digit_distribution));

  return (
    <div className="flex flex-col gap-3">
      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat label="Sessions" value={stats.total_sessions} />
        <Stat label="Completed" value={stats.completed_sessions} />
        <Stat label="Questions" value={stats.total_questions_in_bank} />
        <Stat label="Confirmed digits" value={stats.confirmed_samples} />
      </dl>

      <div>
        <p className="mb-1 text-[11px] uppercase tracking-wide text-muted">
          Confirmed digits by value
        </p>
        <div className="flex items-end gap-1">
          {Array.from({ length: 10 }).map((_, digit) => {
            const count = stats.digit_distribution[String(digit)] ?? 0;
            const height = Math.round((count / distributionMax) * 40) + 2;
            return (
              <div key={digit} className="flex flex-1 flex-col items-center gap-1">
                <div
                  className="w-full rounded-sm bg-brand/70"
                  style={{ height }}
                  title={`${digit}: ${count}`}
                />
                <span className="font-mono text-[10px] text-muted">{digit}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="card px-3 py-2">
      <dt className="text-[11px] uppercase tracking-wide text-muted">{label}</dt>
      <dd className="font-mono text-xl font-bold text-ink">{value}</dd>
    </div>
  );
}
