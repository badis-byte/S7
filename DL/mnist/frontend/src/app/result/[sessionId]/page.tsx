import type { Metadata } from "next";
import { Suspense } from "react";

import ResultView from "./ResultView";

export const metadata: Metadata = {
  title: "Result — BRAINVERSE",
  description: "See your BRAINVERSE score and share it with friends.",
};

export default function ResultPage() {
  return (
    <Suspense fallback={<p className="mx-auto w-full max-w-3xl px-4 py-8 text-sm text-muted">Loading result…</p>}>
      <ResultView />
    </Suspense>
  );
}
