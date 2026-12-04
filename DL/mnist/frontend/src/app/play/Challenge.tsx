"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import DigitInputs, {
  type CollectedDigit,
  type DigitInputsHandle,
} from "@/components/DigitInputs";
import DigitReview, { type ReviewItem } from "@/components/DigitReview";
import SiteHeader from "@/components/SiteHeader";
import { API_BASE_URL, ApiError, api, detectDeviceType } from "@/lib/api";
import type { AnswerResult, Category, PlayerStats, Question, Session } from "@/lib/types";

type Stage = "setup" | "quiz" | "summary";
type QuizStep = "draw" | "review" | "feedback";

type Answered = { question: Question; result: AnswerResult };
type RecognizeMeta = { provider: string; modelVersion: string; devStub: boolean };

const LENGTH_OPTIONS = [5, 10];

// Anonymous player identity: the browser mints a UUID once and remembers it, so a
// returning player keeps the same profile (nickname + cumulative stats) with no signup.
const PLAYER_STORAGE_KEY = "brainverse_player_id";

function loadPlayerId(): string | null {
  try {
    return window.localStorage.getItem(PLAYER_STORAGE_KEY);
  } catch {
    return null;
  }
}

function savePlayerId(id: string): void {
  try {
    window.localStorage.setItem(PLAYER_STORAGE_KEY, id);
  } catch {
    /* storage may be unavailable (private mode) — play continues anonymously */
  }
}

function clearPlayerId(): void {
  try {
    window.localStorage.removeItem(PLAYER_STORAGE_KEY);
  } catch {
    /* ignore */
  }
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${String(s).padStart(2, "0")}`;
}

function resolveAsset(path: string): string {
  if (/^https?:\/\//i.test(path)) return path;
  return `${API_BASE_URL}${path.startsWith("/") ? "" : "/"}${path}`;
}

function errMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 503) {
      return "Recognition is temporarily unavailable. Please try again in a moment.";
    }
    if (error.status === 422) {
      const detail = error.detail as { error?: string } | null;
      if (detail && typeof detail === "object" && detail.error === "blank_canvas") {
        return "One of the squares is empty. Draw a digit in every square.";
      }
      return error.message || "That drawing could not be processed.";
    }
    if (error.status === 0) return "Could not reach the server. Is the backend running?";
    return error.message || "Something went wrong.";
  }
  if (error instanceof Error) return error.message;
  return "Something went wrong.";
}

// Recognition returning 503 (model_unavailable) must not block the round — the
// player can still answer by picking the digits themselves.
function isRecognitionUnavailable(error: unknown): boolean {
  return error instanceof ApiError && error.status === 503;
}

export default function Challenge() {
  const [stage, setStage] = useState<Stage>("setup");

  // setup
  const [nickname, setNickname] = useState("");
  const [consent, setConsent] = useState(true);
  const [joinLeaderboard, setJoinLeaderboard] = useState(true);
  const [categorySlug, setCategorySlug] = useState<string | null>(null);
  const [length, setLength] = useState(LENGTH_OPTIONS[0]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [playerId, setPlayerId] = useState<string | null>(null);
  const [player, setPlayer] = useState<PlayerStats | null>(null);

  // runtime
  const [session, setSession] = useState<Session | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [index, setIndex] = useState(0);
  const [step, setStep] = useState<QuizStep>("draw");
  const [hintUsed, setHintUsed] = useState(false);
  const [hintShown, setHintShown] = useState(false);
  const [reviewItems, setReviewItems] = useState<ReviewItem[]>([]);
  const [recognizeMeta, setRecognizeMeta] = useState<RecognizeMeta | null>(null);
  const [recognizeUnavailable, setRecognizeUnavailable] = useState(false);
  const [feedback, setFeedback] = useState<AnswerResult | null>(null);
  const [answered, setAnswered] = useState<Answered[]>([]);
  const [copied, setCopied] = useState(false);
  const [, forceTick] = useState(0);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const digitInputsRef = useRef<DigitInputsHandle>(null);
  const sessionStartedAt = useRef(0);
  const questionStartedAt = useRef(0);

  const currentQuestion = questions[index] as Question | undefined;

  useEffect(() => {
    let alive = true;
    api
      .categories()
      .then((list) => {
        if (alive) setCategories(list);
      })
      .catch(() => {
        /* categories are optional — Mixed still works */
      });
    return () => {
      alive = false;
    };
  }, []);

  // Restore the returning player's profile (if this browser has played before).
  useEffect(() => {
    const id = loadPlayerId();
    if (!id) return;
    setPlayerId(id);
    api
      .playerStats(id)
      .then((stats) => {
        setPlayer(stats);
        setNickname((current) => current || stats.player.nickname || "");
      })
      .catch((e) => {
        // A stale id (e.g. backend reset) should not block play — forget it.
        if (e instanceof ApiError && e.status === 404) {
          clearPlayerId();
          setPlayerId(null);
        }
      });
  }, []);

  // Question timer.
  useEffect(() => {
    if (stage !== "quiz" || step !== "draw") return;
    const id = window.setInterval(() => forceTick((n) => n + 1), 1000);
    return () => window.clearInterval(id);
  }, [stage, step]);

  const elapsedSeconds = questionStartedAt.current
    ? Math.max(0, Math.floor((Date.now() - questionStartedAt.current) / 1000))
    : 0;

  function beginQuestion() {
    setStep("draw");
    setHintUsed(false);
    setHintShown(false);
    setReviewItems([]);
    setRecognizeMeta(null);
    setRecognizeUnavailable(false);
    setFeedback(null);
    setError(null);
    questionStartedAt.current = Date.now();
  }

  async function startChallenge() {
    setBusy(true);
    setError(null);
    try {
      const nicknameValue = nickname.trim() || null;

      // Attach this round to the player's profile. If identity can't be created,
      // the challenge still runs — just without grouping.
      let pid = playerId;
      if (!pid) {
        try {
          const created = await api.createPlayer({ nickname: nicknameValue });
          pid = created.id;
          savePlayerId(pid);
          setPlayerId(pid);
        } catch {
          pid = null;
        }
      }

      const created = await api.createSession({
        nickname: nicknameValue,
        device_type: detectDeviceType(),
        consent_status: consent,
        player_id: pid,
      });
      const set = await api.randomQuestions({
        category: categorySlug,
        mode: "mixed",
        limit: length,
      });
      if (set.questions.length === 0) {
        throw new Error("No questions are available for that selection yet.");
      }
      setSession(created);
      setQuestions(set.questions);
      setIndex(0);
      setAnswered([]);
      sessionStartedAt.current = Date.now();
      beginQuestion();
      setStage("quiz");
    } catch (e) {
      setError(errMessage(e));
    } finally {
      setBusy(false);
    }
  }

  async function checkAnswer() {
    if (!currentQuestion || !session) return;
    const collected = digitInputsRef.current?.collect();
    if (!collected) return;
    if (collected.missing.length > 0) {
      setError(
        `Please fill every square before checking (missing ${collected.missing
          .map((i) => i + 1)
          .join(", ")}).`,
      );
      return;
    }

    setBusy(true);
    setError(null);
    try {
      const response = await api.recognize({
        session_id: session.id,
        question_id: currentQuestion.id,
        device_type: detectDeviceType(),
        digits: collected.digits,
      });

      const byPosition = new Map<number, CollectedDigit>(
        collected.digits.map((d) => [d.position, d]),
      );
      const items: ReviewItem[] = [...response.predictions]
        .sort((a, b) => a.position - b.position)
        .map((prediction) => ({
          position: prediction.position,
          image: byPosition.get(prediction.position)?.image ?? "",
          predicted_digit: prediction.predicted_digit,
          confidence: prediction.confidence,
          sample_id: prediction.sample_id,
          confirmed_label: prediction.predicted_digit,
        }));

      setReviewItems(items);
      setRecognizeMeta({
        provider: response.provider,
        modelVersion: response.model_version,
        devStub: response.dev_stub,
      });
      setStep("review");
    } catch (e) {
      if (isRecognitionUnavailable(e)) {
        // Recognition is down, but the round must go on. Pre-fill each square
        // with a random digit the player then corrects; no model reading and no
        // sample is recorded, so nothing is fabricated on the backend.
        const items: ReviewItem[] = collected.digits
          .map((d) => {
            const guess = Math.floor(Math.random() * 10);
            return {
              position: d.position,
              image: d.image,
              predicted_digit: guess,
              confidence: 0,
              sample_id: null,
              confirmed_label: guess,
            };
          })
          .sort((a, b) => a.position - b.position);
        setReviewItems(items);
        setRecognizeMeta(null);
        setRecognizeUnavailable(true);
        setStep("review");
        return;
      }
      setError(errMessage(e));
    } finally {
      setBusy(false);
    }
  }

  async function submitAnswer() {
    if (!currentQuestion || !session || reviewItems.length === 0) return;
    setBusy(true);
    setError(null);
    try {
      const timeTaken = Math.max(0, Math.round((Date.now() - questionStartedAt.current) / 1000));
      const result = await api.submitAnswer({
        session_id: session.id,
        question_id: currentQuestion.id,
        digits: [...reviewItems]
          .sort((a, b) => a.position - b.position)
          .map((item) => ({
            sample_id: item.sample_id,
            position: item.position,
            confirmed_label: item.confirmed_label,
          })),
        time_taken: timeTaken,
        hint_used: hintUsed,
      });
      setFeedback(result);
      setAnswered((prev) => [...prev, { question: currentQuestion, result }]);
      setStep("feedback");
    } catch (e) {
      setError(errMessage(e));
    } finally {
      setBusy(false);
    }
  }

  async function finish() {
    if (!session) return;
    setBusy(true);
    try {
      const total = Math.max(0, Math.round((Date.now() - sessionStartedAt.current) / 1000));
      const updated = await api.completeSession(session.id, {
        completion_time: total,
        leaderboard_eligible: joinLeaderboard,
      });
      setSession(updated);
      if (playerId) {
        // Refresh cumulative profile stats so "Play more" shows the new totals.
        api
          .playerStats(playerId)
          .then(setPlayer)
          .catch(() => {});
      }
    } catch {
      /* completion is best-effort; the summary is still valid */
    } finally {
      setBusy(false);
      setStage("summary");
    }
  }

  function nextQuestion() {
    setError(null);
    if (index + 1 < questions.length) {
      setIndex((i) => i + 1);
      beginQuestion();
    } else {
      void finish();
    }
  }

  async function share() {
    if (!session) return;
    const url = `${window.location.origin}/result/${session.id}`;
    const text = `I scored ${session.total_score} points on BRAINVERSE (${session.correct_answers}/${session.total_questions} correct). Beat me:`;
    if (typeof navigator !== "undefined" && navigator.share) {
      try {
        await navigator.share({ title: "BRAINVERSE", text, url });
        return;
      } catch {
        /* fall through to clipboard */
      }
    }
    try {
      await navigator.clipboard.writeText(`${text} ${url}`);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2500);
    } catch {
      setError("Could not copy the link. You can copy it from the address bar after opening your result.");
    }
  }

  function restart() {
    setStage("setup");
    setSession(null);
    setQuestions([]);
    setIndex(0);
    setAnswered([]);
    setFeedback(null);
    setReviewItems([]);
    setError(null);
    // Keep the returning player's nickname so the next round joins the same profile.
    setNickname(player?.player.nickname ?? "");
  }

  return (
    <div className="flex min-h-full flex-1 flex-col">
      <SiteHeader />
      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-8">
        {stage === "setup" && (
          <SetupPanel
            nickname={nickname}
            setNickname={setNickname}
            consent={consent}
            setConsent={setConsent}
            joinLeaderboard={joinLeaderboard}
            setJoinLeaderboard={setJoinLeaderboard}
            categories={categories}
            categorySlug={categorySlug}
            setCategorySlug={setCategorySlug}
            length={length}
            setLength={setLength}
            player={player}
            onStart={startChallenge}
            busy={busy}
            error={error}
          />
        )}

        {stage === "quiz" && currentQuestion && (
          <div className="flex flex-col gap-5">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex items-center gap-2">
                <span className="chip">
                  Question {index + 1} / {questions.length}
                </span>
                <span className="chip">{currentQuestion.difficulty}</span>
                <span className="chip">{currentQuestion.category}</span>
              </div>
              <span className="font-mono text-muted">{formatTime(elapsedSeconds)}</span>
            </div>

            <div className="card p-5">
              <h2 className="text-lg font-semibold text-ink">{currentQuestion.title}</h2>
              <p className="mt-2 whitespace-pre-line text-sm text-muted">
                {currentQuestion.prompt}
              </p>
              {currentQuestion.image_path && (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={resolveAsset(currentQuestion.image_path)}
                  alt="Question figure"
                  className="mt-3 max-h-72 rounded-lg bg-white object-contain ring-1 ring-line"
                />
              )}

              {currentQuestion.hint && (
                <div className="mt-3 text-sm">
                  {hintShown ? (
                    <p className="rounded-lg border border-line bg-panel2 px-3 py-2 text-muted">
                      <span className="font-semibold text-ink">Hint:</span> {currentQuestion.hint}
                    </p>
                  ) : (
                    <button
                      type="button"
                      className="text-xs text-brand hover:underline"
                      onClick={() => {
                        setHintShown(true);
                        setHintUsed(true);
                      }}
                    >
                      Show a hint (costs the no-hint bonus)
                    </button>
                  )}
                </div>
              )}
            </div>

            <div className="card p-5">
              <p className="mb-3 text-xs text-muted">
                Write your answer below — one digit per square
                {currentQuestion.expected_digit_count > 1
                  ? ` (${currentQuestion.expected_digit_count} digits).`
                  : "."}
              </p>

              {step !== "feedback" && (
                <DigitInputs
                  key={currentQuestion.id}
                  ref={digitInputsRef}
                  count={currentQuestion.expected_digit_count}
                  locked={step === "review"}
                />
              )}

              {step === "draw" && (
                <div className="mt-5 flex flex-wrap items-center gap-3">
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={checkAnswer}
                    disabled={busy}
                  >
                    {busy ? "Reading your digits…" : "Check my answer"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost"
                    onClick={() => digitInputsRef.current?.clearAll()}
                    disabled={busy}
                  >
                    Clear all
                  </button>
                </div>
              )}

              {step === "review" && (recognizeMeta || recognizeUnavailable) && (
                <div className="mt-5 flex flex-col gap-4">
                  <DigitReview
                    items={reviewItems}
                    devStub={recognizeMeta?.devStub ?? false}
                    unavailable={recognizeUnavailable}
                    onChange={(position, label) =>
                      setReviewItems((prev) =>
                        prev.map((item) =>
                          item.position === position ? { ...item, confirmed_label: label } : item,
                        ),
                      )
                    }
                  />
                  <div className="flex flex-wrap items-center gap-3">
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={submitAnswer}
                      disabled={busy}
                    >
                      {busy ? "Submitting…" : "Confirm & submit"}
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost"
                      onClick={() => setStep("draw")}
                      disabled={busy}
                    >
                      Redraw
                    </button>
                    <span className="text-xs text-muted">
                      {recognizeMeta
                        ? `model: ${recognizeMeta.provider} · ${recognizeMeta.modelVersion}`
                        : "recognition offline — labels are yours"}
                    </span>
                  </div>
                </div>
              )}
            </div>

            {step === "feedback" && feedback && (
              <FeedbackPanel
                result={feedback}
                isLast={index + 1 >= questions.length}
                busy={busy}
                onNext={nextQuestion}
              />
            )}

            {error && (
              <p className="rounded-lg border border-bad/40 bg-bad/10 px-3 py-2 text-sm text-bad">
                {error}
              </p>
            )}
          </div>
        )}

        {stage === "summary" && session && (
          <SummaryPanel
            session={session}
            answered={answered}
            consent={consent}
            joinLeaderboard={joinLeaderboard}
            copied={copied}
            onShare={share}
            onRestart={restart}
            error={error}
          />
        )}
      </main>
    </div>
  );
}

// --------------------------------------------------------------------------- setup

type SetupProps = {
  nickname: string;
  setNickname: (v: string) => void;
  consent: boolean;
  setConsent: (v: boolean) => void;
  joinLeaderboard: boolean;
  setJoinLeaderboard: (v: boolean) => void;
  categories: Category[];
  categorySlug: string | null;
  setCategorySlug: (v: string | null) => void;
  length: number;
  setLength: (v: number) => void;
  player: PlayerStats | null;
  onStart: () => void;
  busy: boolean;
  error: string | null;
};

function SetupPanel(props: SetupProps) {
  const {
    nickname,
    setNickname,
    consent,
    setConsent,
    joinLeaderboard,
    setJoinLeaderboard,
    categories,
    categorySlug,
    setCategorySlug,
    length,
    setLength,
    player,
    onStart,
    busy,
    error,
  } = props;

  return (
    <div className="flex flex-col gap-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-ink">Set up your challenge</h1>
        <p className="mt-1 text-sm text-muted">
          A short round of questions. Write every answer by hand when you are ready.
        </p>
      </div>

      {player && (
        <div className="rounded-lg border border-brand/40 bg-brand/10 px-4 py-3 text-sm">
          <span className="font-semibold text-ink">
            Welcome back{player.player.nickname ? `, ${player.player.nickname}` : ""}.
          </span>{" "}
          <span className="text-muted">
            {player.completed_sessions} round{player.completed_sessions === 1 ? "" : "s"} played ·{" "}
            {player.total_score} total points · {Math.round(player.accuracy)}% accuracy. This next
            round will be added to the same profile.
          </span>
        </div>
      )}

      <div className="card flex flex-col gap-4 p-5">
        <label className="flex flex-col gap-1 text-sm">
          <span className="font-medium text-ink">Nickname (optional)</span>
          <input
            value={nickname}
            onChange={(e) => setNickname(e.target.value)}
            maxLength={32}
            placeholder="Anonymous"
            className="rounded-lg border border-line bg-panel2 px-3 py-2 text-ink outline-none focus:border-brand"
          />
        </label>

        <div className="flex flex-col gap-2 text-sm">
          <span className="font-medium text-ink">Category</span>
          <div className="flex flex-wrap gap-2">
            <CategoryButton
              active={categorySlug === null}
              label="Mixed"
              sub="All categories"
              onClick={() => setCategorySlug(null)}
            />
            {categories.map((category) => (
              <CategoryButton
                key={category.slug}
                active={categorySlug === category.slug}
                label={category.name}
                sub={`${category.question_count} · ${category.difficulty_range}`}
                onClick={() => setCategorySlug(category.slug)}
              />
            ))}
          </div>
        </div>

        <div className="flex flex-col gap-2 text-sm">
          <span className="font-medium text-ink">Round length</span>
          <div className="flex gap-2">
            {LENGTH_OPTIONS.map((option) => (
              <button
                key={option}
                type="button"
                onClick={() => setLength(option)}
                className={`rounded-lg border px-4 py-2 font-semibold transition ${
                  length === option
                    ? "border-brand bg-brand text-white"
                    : "border-line bg-panel2 text-muted hover:border-brand hover:text-ink"
                }`}
              >
                {option} questions
              </button>
            ))}
          </div>
        </div>

        <label className="flex items-start gap-3 rounded-lg border border-line bg-panel2 p-3 text-sm">
          <input
            type="checkbox"
            checked={consent}
            onChange={(e) => setConsent(e.target.checked)}
            className="mt-0.5 h-4 w-4 accent-[color:var(--color-brand)]"
          />
          <span className="text-muted">
            <span className="font-medium text-ink">
              Allow my drawings to be used for research and training.
            </span>{" "}
            Every digit is stored anonymously as its own image, tagged with the label you
            confirm. Leaving this unchecked still saves your drawings to run the challenge,
            but they are excluded from the research dataset.
          </span>
        </label>

        <label className="flex items-start gap-3 rounded-lg border border-line bg-panel2 p-3 text-sm">
          <input
            type="checkbox"
            checked={joinLeaderboard}
            onChange={(e) => setJoinLeaderboard(e.target.checked)}
            className="mt-0.5 h-4 w-4 accent-[color:var(--color-brand)]"
          />
          <span className="text-muted">
            <span className="font-medium text-ink">
              Show my score on the public leaderboard.
            </span>{" "}
            Only your nickname and score are shown — never your drawings. You can still play
            without appearing on the leaderboard.
          </span>
        </label>

        <button type="button" className="btn btn-primary" onClick={onStart} disabled={busy}>
          {busy ? "Preparing…" : "Start challenge"}
        </button>

        {error && (
          <p className="rounded-lg border border-bad/40 bg-bad/10 px-3 py-2 text-sm text-bad">
            {error}
          </p>
        )}
      </div>
    </div>
  );
}

function CategoryButton({
  active,
  label,
  sub,
  onClick,
}: {
  active: boolean;
  label: string;
  sub?: string;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`flex flex-col items-start rounded-lg border px-3 py-2 text-left transition ${
        active
          ? "border-brand bg-brand/15"
          : "border-line bg-panel2 hover:border-brand"
      }`}
    >
      <span className={`text-sm font-semibold ${active ? "text-ink" : "text-muted"}`}>
        {label}
      </span>
      {sub && <span className="text-[11px] text-muted">{sub}</span>}
    </button>
  );
}

// --------------------------------------------------------------------------- feedback

function FeedbackPanel({
  result,
  isLast,
  busy,
  onNext,
}: {
  result: AnswerResult;
  isLast: boolean;
  busy: boolean;
  onNext: () => void;
}) {
  return (
    <div
      className={`card border p-5 ${
        result.is_correct ? "border-good/50" : "border-bad/50"
      }`}
    >
      <div className="flex items-center justify-between gap-3">
        <h3 className={`text-lg font-bold ${result.is_correct ? "text-good" : "text-bad"}`}>
          {result.is_correct ? "Correct!" : "Not quite"}
        </h3>
        <span className="chip">+{result.points_awarded} points</span>
      </div>

      <p className="mt-3 text-sm text-muted">
        Your answer: <span className="font-mono text-ink">{result.confirmed_answer || "—"}</span>
        {!result.is_correct && (
          <>
            {" · "}Correct answer:{" "}
            <span className="font-mono text-ink">{result.correct_answer}</span>
          </>
        )}
      </p>

      <p className="mt-3 text-sm text-muted">{result.explanation}</p>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-line pt-4">
        <span className="text-xs text-muted">
          Score {result.session_total_score} · {result.session_correct_answers}/
          {result.session_total_questions} correct · {Math.round(result.accuracy)}% accuracy
        </span>
        <button type="button" className="btn btn-primary" onClick={onNext} disabled={busy}>
          {isLast ? (busy ? "Finishing…" : "See my results") : "Next question"}
        </button>
      </div>
    </div>
  );
}

// --------------------------------------------------------------------------- summary

function SummaryPanel({
  session,
  answered,
  consent,
  joinLeaderboard,
  copied,
  onShare,
  onRestart,
  error,
}: {
  session: Session;
  answered: Answered[];
  consent: boolean;
  joinLeaderboard: boolean;
  copied: boolean;
  onShare: () => void;
  onRestart: () => void;
  error: string | null;
}) {
  return (
    <div className="flex flex-col gap-5">
      <div className="card p-6 text-center">
        <p className="text-xs uppercase tracking-wide text-muted">
          {session.nickname ? `${session.nickname}'s result` : "Your result"}
        </p>
        <p className="mt-1 font-mono text-5xl font-black text-ink">{session.total_score}</p>
        <p className="mt-1 text-sm text-muted">
          {session.correct_answers} / {session.total_questions} correct ·{" "}
          {Math.round(session.accuracy)}% accuracy
          {session.completion_time ? ` · ${formatTime(Math.round(session.completion_time))}` : ""}
        </p>

        <div className="mt-5 flex flex-wrap justify-center gap-3">
          <button type="button" className="btn btn-primary" onClick={onShare}>
            {copied ? "Link copied!" : "Share my score"}
          </button>
          <Link href="/leaderboard" className="btn btn-ghost">
            Leaderboard
          </Link>
          <button type="button" className="btn btn-ghost" onClick={onRestart}>
            Play again
          </button>
          <Link href="/" className="btn btn-ghost">
            Home
          </Link>
        </div>

        <p className="mt-4 rounded-lg border border-line bg-panel2 px-3 py-2 text-xs text-muted">
          <span className="font-semibold text-ink">Want a higher score?</span> Scores add up
          across rounds — play another category to climb the leaderboard.
        </p>

        <p className="mt-3 text-xs text-muted">
          {consent
            ? "Thanks — your drawings were saved and may be used for research and training."
            : "Your drawings were saved to run the challenge but excluded from the research dataset."}{" "}
          You can change this next round.
          {joinLeaderboard
            ? " Your score is listed on the public leaderboard."
            : " Your score was kept off the leaderboard."}
        </p>
      </div>

      <div className="flex flex-col gap-3">
        <h2 className="text-sm font-semibold text-ink">Question breakdown</h2>
        {answered.map(({ question, result }) => (
          <div key={question.id} className="card flex items-start gap-3 p-4">
            <span
              className={`mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full text-xs font-bold text-white ${
                result.is_correct ? "bg-good" : "bg-bad"
              }`}
              aria-label={result.is_correct ? "correct" : "incorrect"}
            >
              {result.is_correct ? "✓" : "✗"}
            </span>
            <div className="min-w-0">
              <p className="text-sm font-semibold text-ink">{question.title}</p>
              <p className="text-xs text-muted">
                Your answer{" "}
                <span className="font-mono text-ink">{result.confirmed_answer || "—"}</span>
                {!result.is_correct && (
                  <>
                    {" · correct "}
                    <span className="font-mono text-ink">{result.correct_answer}</span>
                  </>
                )}
                {" · "}
                {result.points_awarded} pts
              </p>
            </div>
          </div>
        ))}
      </div>

      {error && (
        <p className="rounded-lg border border-bad/40 bg-bad/10 px-3 py-2 text-sm text-bad">
          {error}
        </p>
      )}
    </div>
  );
}
