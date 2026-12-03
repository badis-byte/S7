"use client";

import { forwardRef, useImperativeHandle, useRef, useState } from "react";

import DigitCanvas, { CANVAS_SIZE, type DigitCanvasHandle } from "./DigitCanvas";

export type CollectedDigit = {
  position: number;
  image: string;
  canvas_width: number;
  canvas_height: number;
  input_method: string;
};

export type DigitInputsHandle = {
  collect: () => { digits: CollectedDigit[]; missing: number[] };
  clearAll: () => void;
};

type Props = {
  count: number;
  locked?: boolean;
};

// Renders one independent square canvas per digit. A 4-digit answer produces
// four separate 280x280 PNG exports — never a single wide canvas.
const DigitInputs = forwardRef<DigitInputsHandle, Props>(function DigitInputs(
  { count, locked = false },
  ref,
) {
  const canvasRefs = useRef<(DigitCanvasHandle | null)[]>([]);
  const [active, setActive] = useState(0);
  const [ink, setInk] = useState<boolean[]>(() => Array.from({ length: count }, () => false));

  useImperativeHandle(ref, () => ({
    collect: () => {
      const digits: CollectedDigit[] = [];
      const missing: number[] = [];
      for (let i = 0; i < count; i += 1) {
        const canvas = canvasRefs.current[i];
        const url = canvas?.toDataURL() ?? null;
        if (!url) {
          missing.push(i);
          continue;
        }
        digits.push({
          position: i,
          image: url,
          canvas_width: CANVAS_SIZE,
          canvas_height: CANVAS_SIZE,
          input_method: canvas?.getInputMethod() ?? "mouse",
        });
      }
      return { digits, missing };
    },
    clearAll: () => {
      canvasRefs.current.forEach((c) => c?.clear());
    },
  }));

  const setInkAt = (index: number, value: boolean) =>
    setInk((prev) => {
      const next = [...prev];
      next[index] = value;
      return next;
    });

  const filled = ink.filter(Boolean).length;

  return (
    <div className="flex flex-col gap-3">
      <div
        className={`flex flex-wrap justify-center gap-3 transition ${
          locked ? "pointer-events-none opacity-60" : ""
        }`}
      >
        {Array.from({ length: count }).map((_, i) => (
          <div key={i} className="flex flex-col items-center gap-1.5">
            <DigitCanvas
              ref={(el) => {
                canvasRefs.current[i] = el;
              }}
              active={active === i}
              onFocus={() => setActive(i)}
              onInkChange={(value) => setInkAt(i, value)}
            />
            <div className="flex items-center gap-2 text-[11px] text-muted">
              <span className="font-mono">
                {i + 1}/{count}
              </span>
              {!locked && (
                <>
                  <button
                    type="button"
                    className="hover:text-ink transition"
                    onClick={() => canvasRefs.current[i]?.undo()}
                  >
                    undo
                  </button>
                  <button
                    type="button"
                    className="hover:text-ink transition"
                    onClick={() => canvasRefs.current[i]?.clear()}
                  >
                    clear
                  </button>
                </>
              )}
            </div>
          </div>
        ))}
      </div>
      <p className="text-center text-xs text-muted">
        {locked
          ? "Drawing locked while you confirm the read-out below."
          : `Draw one digit per square (${filled}/${count} filled). Mouse, touch and stylus all work.`}
      </p>
    </div>
  );
});

export default DigitInputs;
