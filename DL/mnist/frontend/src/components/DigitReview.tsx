"use client";

// Confirmation / correction UI.
//
// The model prediction is shown for reference only. What gets recorded is the
// user-confirmed label, kept separate from the prediction (spec PART 7.2).

export type ReviewItem = {
  position: number;
  image: string;
  predicted_digit: number;
  confidence: number;
  sample_id: string | null;
  confirmed_label: number;
};

type Props = {
  items: ReviewItem[];
  devStub: boolean;
  unavailable?: boolean;
  onChange: (position: number, label: number) => void;
};

const DIGITS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9];

export default function DigitReview({ items, devStub, unavailable = false, onChange }: Props) {
  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold text-ink">Confirm what you wrote</h3>
        <span className="chip">
          {items.length} image{items.length === 1 ? "" : "s"} · one per square
        </span>
      </div>

      <p className="text-xs text-muted">
        {unavailable
          ? "Recognition is temporarily unavailable. A digit is pre-filled as a guess — tap the one you actually wrote."
          : "The model only suggests a reading. Your selection is the label we record — the two are stored separately."}
      </p>

      {unavailable ? (
        <p className="rounded-lg border border-line bg-panel2 px-3 py-2 text-xs text-muted">
          <span className="font-semibold text-ink">Recognition is offline.</span> Your answer
          still counts — only the model reading is missing.
        </p>
      ) : (
        devStub && (
          <p className="rounded-lg border border-line bg-panel2 px-3 py-2 text-xs text-muted">
            <span className="font-semibold text-ink">Development stub active.</span> These
            predictions are not from a real model and must not be treated as labels.
          </p>
        )
      )}

      <div className="grid gap-3 sm:grid-cols-2">
        {items.map((item) => {
          const percent = Math.round(item.confidence * 100);
          const changed = item.confirmed_label !== item.predicted_digit;
          return (
            <div key={item.position} className="card flex gap-3 p-3">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={item.image}
                alt={`Digit ${item.position + 1}`}
                className="h-20 w-20 shrink-0 rounded-lg bg-white object-contain ring-1 ring-line"
              />

              <div className="flex min-w-0 flex-1 flex-col gap-2">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="chip">square {item.position + 1}</span>
                  {unavailable ? (
                    <span className="text-muted">no model reading — pick the digit</span>
                  ) : (
                    <span className="text-muted">
                      model read <span className="font-mono text-ink">{item.predicted_digit}</span>{" "}
                      · {percent}%
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  <span className="text-xs text-muted">your label</span>
                  <span
                    className={`font-mono text-lg font-bold ${
                      changed ? "text-cyan" : "text-ink"
                    }`}
                  >
                    {item.confirmed_label}
                  </span>
                  {changed && <span className="chip">corrected</span>}
                </div>

                <div className="flex flex-wrap gap-1">
                  {DIGITS.map((digit) => {
                    const selected = item.confirmed_label === digit;
                    const predicted = item.predicted_digit === digit;
                    return (
                      <button
                        key={digit}
                        type="button"
                        onClick={() => onChange(item.position, digit)}
                        className={`h-8 w-8 rounded-md border text-sm font-semibold transition ${
                          selected
                            ? "border-brand bg-brand text-white"
                            : "border-line bg-panel2 text-muted hover:border-brand hover:text-ink"
                        } ${predicted && !selected ? "ring-1 ring-cyan/60" : ""}`}
                        aria-pressed={selected}
                        aria-label={`Label digit ${item.position + 1} as ${digit}`}
                      >
                        {digit}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
