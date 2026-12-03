"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import SiteHeader from "@/components/SiteHeader";
import { adminApi, ApiError, API_BASE_URL } from "@/lib/api";
import type {
  CampaignSettings,
  Dashboard,
  QuestionAdmin,
  Sample,
  SampleAuditEntry,
  SampleList,
  SampleStatus,
} from "@/lib/types";

const TOKEN_KEY = "brainverse.admin_token";
const INPUT =
  "w-full rounded-lg border border-line bg-panel2 px-3 py-2 text-sm text-ink outline-none focus:border-brand";

const STATUS_STYLE: Record<SampleStatus, string> = {
  accepted: "text-good",
  rejected: "text-bad",
  flagged: "text-amber-300",
  pending: "text-muted",
  unverified: "text-muted",
};

type Tab = "dashboard" | "samples" | "questions" | "campaign" | "export";

const TABS: { id: Tab; label: string }[] = [
  { id: "dashboard", label: "Dashboard" },
  { id: "samples", label: "Samples" },
  { id: "questions", label: "Questions" },
  { id: "campaign", label: "Campaign" },
  { id: "export", label: "Export" },
];

// --------------------------------------------------------------------------- shared bits

function StatCard({ label, value, hint }: { label: string; value: string | number; hint?: string }) {
  return (
    <div className="card p-4">
      <p className="text-xs uppercase tracking-wide text-muted">{label}</p>
      <p className="mt-1 text-2xl font-bold text-ink">{value}</p>
      {hint && <p className="mt-1 text-xs text-muted">{hint}</p>}
    </div>
  );
}

function BarList({ data, total }: { data: Record<string, number>; total: number }) {
  const entries = Object.entries(data).sort((a, b) => b[1] - a[1]);
  if (entries.length === 0) return <p className="text-sm text-muted">No data yet.</p>;
  const max = Math.max(...entries.map(([, v]) => v), 1);
  return (
    <div className="flex flex-col gap-2">
      {entries.map(([key, value]) => (
        <div key={key} className="flex items-center gap-3 text-sm">
          <span className="w-24 shrink-0 truncate text-muted">{key}</span>
          <span className="h-2 flex-1 overflow-hidden rounded-full bg-panel2">
            <span
              className="block h-full rounded-full bg-gradient-to-r from-brand to-brand2"
              style={{ width: `${(value / max) * 100}%` }}
            />
          </span>
          <span className="w-16 shrink-0 text-right font-mono text-ink">
            {value}
            <span className="ml-1 text-xs text-muted">
              {total ? `${Math.round((value / total) * 100)}%` : ""}
            </span>
          </span>
        </div>
      ))}
    </div>
  );
}

// --------------------------------------------------------------------------- dashboard

function DashboardTab({ token }: { token: string }) {
  const [data, setData] = useState<Dashboard | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    adminApi
      .dashboard(token)
      .then((d) => alive && setData(d))
      .catch((e) => alive && setError(e instanceof ApiError ? e.message : "Failed to load"));
    return () => {
      alive = false;
    };
  }, [token]);

  if (error) return <p className="text-sm text-bad">{error}</p>;
  if (!data) return <p className="text-sm text-muted">Loading dashboard…</p>;

  const digitTotal = Object.values(data.samples_per_digit).reduce((a, b) => a + b, 0);
  const categoryTotal = Object.values(data.samples_per_category).reduce((a, b) => a + b, 0);

  return (
    <div className="flex flex-col gap-6">
      {data.model_dev_stub && (
        <div className="card border-bad/60 p-4 text-sm text-bad">
          The recognition model is running in <strong>development stub</strong> mode. Predictions
          are not from a real classifier — do not use this data for release.
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <StatCard label="Participants" value={data.total_participants} hint={`${data.completed_sessions} completed`} />
        <StatCard label="Completion rate" value={`${data.completion_rate}%`} />
        <StatCard label="Avg. score" value={data.average_score} />
        <StatCard
          label="Recognition acc."
          value={data.recognition_accuracy === null ? "—" : `${data.recognition_accuracy}%`}
          hint="on human-confirmed samples"
        />
        <StatCard label="Total samples" value={data.total_samples} />
        <StatCard label="Confirmed labels" value={data.confirmed_samples} />
        <StatCard label="Unverified" value={data.unverified_samples} />
        <StatCard label="Rejected" value={data.rejected_samples} />
      </div>

      <div className="card p-4 text-sm">
        <p className="text-muted">
          Model provider <span className="font-mono text-ink">{data.model_provider}</span> · version{" "}
          <span className="font-mono text-ink">{data.model_version}</span>
        </p>
      </div>

      <section className="card p-5">
        <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-muted">
          Samples per digit
        </h3>
        <BarList data={data.samples_per_digit} total={digitTotal} />
      </section>

      <section className="card p-5">
        <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-muted">
          Samples per category
        </h3>
        <BarList data={data.samples_per_category} total={categoryTotal} />
      </section>

      <section className="card p-5">
        <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-muted">
          Device / input method
        </h3>
        <div className="grid gap-6 sm:grid-cols-2">
          <div>
            <p className="mb-2 text-xs uppercase text-muted">Device</p>
            <BarList data={data.device_distribution} total={data.total_samples} />
          </div>
          <div>
            <p className="mb-2 text-xs uppercase text-muted">Input</p>
            <BarList data={data.input_method_distribution} total={data.total_samples} />
          </div>
        </div>
      </section>

      {data.samples_per_question.length > 0 && (
        <section className="card p-5">
          <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-muted">
            Top questions by samples
          </h3>
          <ul className="flex flex-col gap-1 text-sm">
            {data.samples_per_question.slice(0, 10).map((q) => (
              <li key={q.question_id} className="flex justify-between gap-3">
                <span className="truncate text-muted">
                  <span className="font-mono text-ink">{q.question_id}</span> {q.title}
                </span>
                <span className="font-mono text-ink">{q.count}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {data.daily_participation.length > 0 && (
        <section className="card p-5">
          <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-muted">
            Daily participation
          </h3>
          <ul className="flex flex-col gap-1 text-sm">
            {data.daily_participation.map((d) => (
              <li key={d.date} className="flex justify-between">
                <span className="text-muted">{d.date}</span>
                <span className="font-mono text-ink">{d.count}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

// --------------------------------------------------------------------------- samples

function SampleCard({
  sample,
  token,
  onUpdated,
}: {
  sample: Sample;
  token: string;
  onUpdated: (s: Sample) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [audit, setAudit] = useState<SampleAuditEntry[] | null>(null);
  const [relabel, setRelabel] = useState<string>(sample.confirmed_label?.toString() ?? "");

  const patch = async (body: { sample_status?: SampleStatus; confirmed_label?: number }) => {
    setBusy(true);
    setError(null);
    try {
      const updated = await adminApi.updateSample(token, sample.id, body);
      onUpdated(updated);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Update failed");
    } finally {
      setBusy(false);
    }
  };

  const loadAudit = async () => {
    if (audit) {
      setAudit(null);
      return;
    }
    try {
      setAudit(await adminApi.sampleAudit(token, sample.id));
    } catch {
      setError("Could not load history");
    }
  };

  return (
    <div className="card flex flex-col gap-3 p-3">
      <div className="flex gap-3">
        <figure className="flex flex-col items-center gap-1">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={sample.original_image_url}
            alt="Original drawing"
            className="h-24 w-24 rounded-lg bg-white object-contain ring-1 ring-line"
          />
          <figcaption className="text-[10px] uppercase tracking-wide text-muted">original</figcaption>
        </figure>
        <figure className="flex flex-col items-center gap-1">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={sample.processed_image_url}
            alt="Processed 28x28"
            className="h-12 w-12 rounded bg-white object-contain ring-1 ring-line"
            style={{ imageRendering: "pixelated" }}
          />
          <figcaption className="text-[10px] uppercase tracking-wide text-muted">28×28</figcaption>
        </figure>

        <div className="flex min-w-0 flex-1 flex-col gap-1 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <span className="chip">{sample.question_id}</span>
            <span className="chip">pos {sample.digit_position + 1}</span>
            <span className={`chip ${STATUS_STYLE[sample.sample_status]}`}>{sample.sample_status}</span>
          </div>
          <p className="text-muted">
            model read{" "}
            <span className="font-mono text-ink">
              {sample.model_prediction ?? "—"}
              {sample.model_confidence !== null
                ? ` (${Math.round(sample.model_confidence * 100)}%)`
                : ""}
            </span>
          </p>
          <p className="text-muted">
            confirmed{" "}
            <span className="font-mono text-ink">{sample.confirmed_label ?? "—"}</span> ·{" "}
            <span className="font-mono">{sample.label_source}</span>
          </p>
          <p className="text-muted">
            {sample.device_type ?? "—"} · {sample.input_method ?? "—"} ·{" "}
            {new Date(sample.created_at).toLocaleString()}
          </p>
        </div>
      </div>

      {error && <p className="text-xs text-bad">{error}</p>}

      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          className="btn btn-ghost px-3 py-1 text-xs"
          disabled={busy}
          onClick={() => patch({ sample_status: "accepted" })}
        >
          Accept
        </button>
        <button
          type="button"
          className="btn btn-ghost px-3 py-1 text-xs"
          disabled={busy}
          onClick={() => patch({ sample_status: "rejected" })}
        >
          Reject
        </button>
        <button
          type="button"
          className="btn btn-ghost px-3 py-1 text-xs"
          disabled={busy}
          onClick={() => patch({ sample_status: "flagged" })}
        >
          Flag
        </button>

        <label className="ml-2 flex items-center gap-1 text-xs text-muted">
          relabel
          <select
            className="rounded border border-line bg-panel2 px-2 py-1 text-xs text-ink"
            value={relabel}
            disabled={busy}
            onChange={(e) => {
              const value = e.target.value;
              setRelabel(value);
              if (value !== "") patch({ confirmed_label: Number(value) });
            }}
          >
            <option value="">—</option>
            {Array.from({ length: 10 }, (_, i) => (
              <option key={i} value={i}>
                {i}
              </option>
            ))}
          </select>
        </label>

        <button
          type="button"
          className="ml-auto text-xs text-muted underline-offset-2 hover:text-ink hover:underline"
          onClick={loadAudit}
        >
          {audit ? "hide history" : "history"}
        </button>
      </div>

      {audit && (
        <ul className="rounded-lg border border-line bg-panel2 p-2 text-xs">
          {audit.length === 0 && <li className="text-muted">No manual changes yet.</li>}
          {audit.map((entry) => (
            <li key={entry.id} className="flex justify-between gap-2 py-0.5">
              <span className="text-ink">{entry.action}</span>
              <span className="text-muted">
                {entry.previous_label ?? "—"} → {entry.new_label ?? "—"} · {entry.previous_status ?? "—"}{" "}
                → {entry.new_status ?? "—"}
              </span>
              <span className="text-muted">{new Date(entry.created_at).toLocaleString()}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function SamplesTab({ token }: { token: string }) {
  const [digit, setDigit] = useState("");
  const [status, setStatus] = useState("");
  const [questionId, setQuestionId] = useState("");
  const [offset, setOffset] = useState(0);
  const [data, setData] = useState<SampleList | null>(null);
  const [error, setError] = useState<string | null>(null);
  const limit = 24;

  const load = useCallback(() => {
    adminApi
      .samples(token, {
        digit: digit === "" ? null : Number(digit),
        status: status === "" ? null : (status as SampleStatus),
        question_id: questionId.trim() || null,
        limit,
        offset,
      })
      .then((result) => {
        setData(result);
        setError(null);
      })
      .catch((e) => setError(e instanceof ApiError ? e.message : "Failed to load samples"));
  }, [token, digit, status, questionId, offset]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="flex flex-col gap-4">
      <div className="card grid gap-3 p-4 sm:grid-cols-4">
        <label className="flex flex-col gap-1 text-xs text-muted">
          Digit
          <select className={INPUT} value={digit} onChange={(e) => { setDigit(e.target.value); setOffset(0); }}>
            <option value="">all</option>
            {Array.from({ length: 10 }, (_, i) => (
              <option key={i} value={i}>
                {i}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-xs text-muted">
          Status
          <select className={INPUT} value={status} onChange={(e) => { setStatus(e.target.value); setOffset(0); }}>
            <option value="">all</option>
            {(["pending", "accepted", "rejected", "flagged", "unverified"] as const).map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-xs text-muted">
          Question id
          <input
            className={INPUT}
            value={questionId}
            placeholder="e.g. T01"
            onChange={(e) => { setQuestionId(e.target.value); setOffset(0); }}
          />
        </label>
        <div className="flex items-end">
          <button type="button" className="btn btn-ghost w-full" onClick={load}>
            Refresh
          </button>
        </div>
      </div>

      {error && <p className="text-sm text-bad">{error}</p>}
      {!data && !error && <p className="text-sm text-muted">Loading samples…</p>}

      {data && (
        <>
          <p className="text-sm text-muted">
            {data.total} matching sample{data.total === 1 ? "" : "s"} · showing{" "}
            {data.items.length === 0 ? 0 : offset + 1}–{offset + data.items.length}
          </p>
          <div className="grid gap-3 lg:grid-cols-2">
            {data.items.map((sample) => (
              <SampleCard
                key={sample.id}
                sample={sample}
                token={token}
                onUpdated={(updated) =>
                  setData((prev) =>
                    prev
                      ? { ...prev, items: prev.items.map((s) => (s.id === updated.id ? updated : s)) }
                      : prev,
                  )
                }
              />
            ))}
          </div>
          {data.items.length === 0 && <p className="text-sm text-muted">No samples match these filters.</p>}

          <div className="flex items-center gap-3">
            <button
              type="button"
              className="btn btn-ghost"
              disabled={offset === 0}
              onClick={() => setOffset((o) => Math.max(0, o - limit))}
            >
              Previous
            </button>
            <button
              type="button"
              className="btn btn-ghost"
              disabled={offset + limit >= data.total}
              onClick={() => setOffset((o) => o + limit)}
            >
              Next
            </button>
          </div>
        </>
      )}
    </div>
  );
}

// --------------------------------------------------------------------------- questions

function toUpsert(q: QuestionAdmin) {
  let accepted: string[] = [];
  try {
    const parsed = JSON.parse(q.accepted_answers);
    if (Array.isArray(parsed)) accepted = parsed.map(String);
  } catch {
    accepted = [];
  }
  return {
    title: q.title,
    prompt: q.prompt,
    category: q.category,
    difficulty: q.difficulty,
    correct_answer: q.correct_answer,
    accepted_answers: accepted.filter((a) => a !== q.correct_answer),
    expected_digit_count: q.expected_digit_count,
    explanation: q.explanation,
    hint: q.hint,
    image_path: q.image_path,
    source_reference: q.source_reference,
    is_active: q.is_active,
    display_order: q.display_order,
  };
}

function QuestionsTab({ token }: { token: string }) {
  const [questions, setQuestions] = useState<QuestionAdmin[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    adminApi
      .questions(token)
      .then((q) => alive && setQuestions(q))
      .catch((e) => alive && setError(e instanceof ApiError ? e.message : "Failed to load"));
    return () => {
      alive = false;
    };
  }, [token]);

  const toggle = async (q: QuestionAdmin) => {
    setError(null);
    try {
      const updated = await adminApi.updateQuestion(token, q.id, {
        ...toUpsert(q),
        is_active: !q.is_active,
      });
      setQuestions((prev) => prev?.map((item) => (item.id === updated.id ? updated : item)) ?? prev);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Update failed");
    }
  };

  if (error && !questions) return <p className="text-sm text-bad">{error}</p>;
  if (!questions) return <p className="text-sm text-muted">Loading questions…</p>;

  return (
    <div className="flex flex-col gap-3">
      {error && <p className="text-sm text-bad">{error}</p>}
      <p className="text-sm text-muted">
        {questions.length} questions · {questions.filter((q) => q.is_active).length} active. Review
        every answer and explanation before release — especially logic puzzles and visual counting.
      </p>
      <div className="card overflow-x-auto p-0">
        <table className="w-full min-w-[720px] text-left text-sm">
          <thead className="border-b border-line text-xs uppercase tracking-wide text-muted">
            <tr>
              <th className="px-3 py-3">ID</th>
              <th className="px-3 py-3">Title</th>
              <th className="px-3 py-3">Category</th>
              <th className="px-3 py-3">Diff.</th>
              <th className="px-3 py-3 text-right">Answer</th>
              <th className="px-3 py-3 text-right">Digits</th>
              <th className="px-3 py-3 text-center">Active</th>
            </tr>
          </thead>
          <tbody>
            {questions.map((q) => (
              <tr key={q.id} className="border-b border-line/60 last:border-0">
                <td className="px-3 py-3 font-mono text-muted">{q.id}</td>
                <td className="px-3 py-3 text-ink">
                  {q.title}
                  {!q.explanation.trim() && <span className="ml-2 chip text-bad">no explanation</span>}
                </td>
                <td className="px-3 py-3 text-muted">{q.category}</td>
                <td className="px-3 py-3 text-muted">{q.difficulty}</td>
                <td className="px-3 py-3 text-right font-mono text-ink">{q.correct_answer}</td>
                <td className="px-3 py-3 text-right font-mono text-muted">{q.expected_digit_count}</td>
                <td className="px-3 py-3 text-center">
                  <button
                    type="button"
                    className={`btn px-3 py-1 text-xs ${q.is_active ? "btn-primary" : "btn-ghost"}`}
                    onClick={() => toggle(q)}
                  >
                    {q.is_active ? "Active" : "Disabled"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// --------------------------------------------------------------------------- campaign

function CampaignTab({ token }: { token: string }) {
  const [data, setData] = useState<CampaignSettings | null>(null);
  const [target, setTarget] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    let alive = true;
    adminApi
      .campaign(token)
      .then((c) => {
        if (!alive) return;
        setData(c);
        setTarget(c.sample_target?.toString() ?? "");
      })
      .catch((e) => alive && setError(e instanceof ApiError ? e.message : "Failed to load"));
    return () => {
      alive = false;
    };
  }, [token]);

  const save = async (patch: Partial<CampaignSettings> & { sample_target?: number | null }) => {
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      const updated = await adminApi.updateCampaign(token, patch);
      setData(updated);
      setSaved(true);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Save failed");
    } finally {
      setBusy(false);
    }
  };

  if (error && !data) return <p className="text-sm text-bad">{error}</p>;
  if (!data) return <p className="text-sm text-muted">Loading campaign settings…</p>;

  return (
    <div className="card flex max-w-xl flex-col gap-5 p-5">
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="font-semibold text-ink">Participation open</p>
          <p className="text-xs text-muted">When closed, new challenges are refused (403).</p>
        </div>
        <button
          type="button"
          className={`btn px-4 py-2 ${data.participation_open ? "btn-primary" : "btn-ghost"}`}
          disabled={busy}
          onClick={() => save({ participation_open: !data.participation_open })}
        >
          {data.participation_open ? "Open" : "Closed"}
        </button>
      </div>

      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="font-semibold text-ink">Leaderboard enabled</p>
          <p className="text-xs text-muted">Hides the public leaderboard when off.</p>
        </div>
        <button
          type="button"
          className={`btn px-4 py-2 ${data.leaderboard_enabled ? "btn-primary" : "btn-ghost"}`}
          disabled={busy}
          onClick={() => save({ leaderboard_enabled: !data.leaderboard_enabled })}
        >
          {data.leaderboard_enabled ? "On" : "Off"}
        </button>
      </div>

      <div className="flex items-end gap-3">
        <label className="flex flex-1 flex-col gap-1 text-xs text-muted">
          Sample target
          <input
            className={INPUT}
            type="number"
            min={0}
            value={target}
            placeholder="no target"
            onChange={(e) => setTarget(e.target.value)}
          />
        </label>
        <button
          type="button"
          className="btn btn-primary"
          disabled={busy}
          onClick={() => save({ sample_target: target === "" ? null : Number(target) })}
        >
          Save target
        </button>
      </div>

      {error && <p className="text-sm text-bad">{error}</p>}
      {saved && <p className="text-sm text-good">Saved.</p>}
    </div>
  );
}

// --------------------------------------------------------------------------- export

function ExportTab({ token }: { token: string }) {
  const [digit, setDigit] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const download = async (scope: "all" | "accepted" | "confirmed") => {
    setBusy(true);
    setError(null);
    try {
      await adminApi.exportDataset(token, scope, { digit: digit === "" ? null : Number(digit) });
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Export failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex max-w-xl flex-col gap-4">
      <div className="card p-5 text-sm text-muted">
        <p>
          Each export is a ZIP containing <span className="font-mono text-ink">raw/</span>,{" "}
          <span className="font-mono text-ink">processed/</span> and{" "}
          <span className="font-mono text-ink">metadata.csv</span>. Unconfirmed samples export with a
          blank label — never a guess.
        </p>
      </div>

      <label className="flex flex-col gap-1 text-xs text-muted">
        Restrict to digit (optional)
        <select className={`${INPUT} max-w-xs`} value={digit} onChange={(e) => setDigit(e.target.value)}>
          <option value="">all digits</option>
          {Array.from({ length: 10 }, (_, i) => (
            <option key={i} value={i}>
              {i}
            </option>
          ))}
        </select>
      </label>

      <div className="flex flex-wrap gap-3">
        <button type="button" className="btn btn-primary" disabled={busy} onClick={() => download("all")}>
          Export all samples
        </button>
        <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => download("accepted")}>
          Export accepted
        </button>
        <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => download("confirmed")}>
          Export confirmed
        </button>
      </div>

      {error && <p className="text-sm text-bad">{error}</p>}
      {busy && <p className="text-sm text-muted">Preparing download…</p>}
    </div>
  );
}

// --------------------------------------------------------------------------- page

export default function AdminView() {
  const [token, setToken] = useState<string | null>(null);
  const [tokenInput, setTokenInput] = useState("");
  const [gateError, setGateError] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);
  const [tab, setTab] = useState<Tab>("dashboard");

  useEffect(() => {
    const stored = window.sessionStorage.getItem(TOKEN_KEY);
    // Restoring persisted state after mount is intentional: reading sessionStorage
    // during render would break static prerendering and cause a hydration mismatch.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (stored) setToken(stored);
  }, []);

  const unlock = async () => {
    if (!tokenInput.trim()) return;
    setChecking(true);
    setGateError(null);
    try {
      await adminApi.dashboard(tokenInput);
      window.sessionStorage.setItem(TOKEN_KEY, tokenInput);
      setToken(tokenInput);
      setTokenInput("");
    } catch (e) {
      if (e instanceof ApiError && e.status === 503) {
        setGateError(
          "The admin API is disabled on the server. Set ADMIN_API_TOKEN in the backend environment, then retry.",
        );
      } else if (e instanceof ApiError && e.status === 401) {
        setGateError("That token was rejected. Check ADMIN_API_TOKEN and try again.");
      } else {
        setGateError(e instanceof ApiError ? e.message : "Could not reach the server.");
      }
    } finally {
      setChecking(false);
    }
  };

  const lock = () => {
    window.sessionStorage.removeItem(TOKEN_KEY);
    setToken(null);
  };

  if (!token) {
    return (
      <div className="flex min-h-full flex-1 flex-col">
        <SiteHeader />
        <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center px-4 py-10">
          <div className="card flex flex-col gap-4 p-6">
            <div>
              <h1 className="text-xl font-bold text-ink">Admin access</h1>
              <p className="mt-1 text-sm text-muted">
                Enter the shared admin token (the value of{" "}
                <span className="font-mono text-ink">ADMIN_API_TOKEN</span> on the backend).
              </p>
            </div>
            <input
              className={INPUT}
              type="password"
              value={tokenInput}
              placeholder="Admin token"
              autoComplete="off"
              onChange={(e) => setTokenInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && unlock()}
            />
            {gateError && <p className="text-sm text-bad">{gateError}</p>}
            <button type="button" className="btn btn-primary" disabled={checking} onClick={unlock}>
              {checking ? "Checking…" : "Unlock"}
            </button>
            <p className="text-xs text-muted">
              Requests go to <span className="font-mono">{API_BASE_URL}</span>.
            </p>
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="flex min-h-full flex-1 flex-col">
      <SiteHeader />
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-ink">Admin</h1>
            <p className="mt-1 text-sm text-muted">Campaign monitoring, dataset review and export.</p>
          </div>
          <div className="flex items-center gap-2">
            <Link href="/" className="btn btn-ghost">
              Back to site
            </Link>
            <button type="button" className="btn btn-ghost" onClick={lock}>
              Lock
            </button>
          </div>
        </div>

        <div className="mb-6 flex flex-wrap gap-2">
          {TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              className={`btn px-4 py-2 text-sm ${tab === t.id ? "btn-primary" : "btn-ghost"}`}
              onClick={() => setTab(t.id)}
            >
              {t.label}
            </button>
          ))}
        </div>

        {tab === "dashboard" && <DashboardTab token={token} />}
        {tab === "samples" && <SamplesTab token={token} />}
        {tab === "questions" && <QuestionsTab token={token} />}
        {tab === "campaign" && <CampaignTab token={token} />}
        {tab === "export" && <ExportTab token={token} />}
      </main>
    </div>
  );
}
