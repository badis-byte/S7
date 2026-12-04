import Link from "next/link";

import HomeLeaderboard from "@/components/HomeLeaderboard";
import PublicStatsStrip from "@/components/PublicStatsStrip";
import SiteHeader from "@/components/SiteHeader";

const STEPS = [
  {
    n: "01",
    title: "Read the challenge",
    body: "Short logic, maths, science and visual questions. One at a time, no rush.",
  },
  {
    n: "02",
    title: "Write your answer by hand",
    body: "Every digit gets its own square. A four-digit answer is four separate drawings.",
  },
  {
    n: "03",
    title: "Confirm the read-out",
    body: "The model suggests what it sees. You confirm or correct it — only then does it count.",
  },
];

export default function Home() {
  return (
    <div className="flex min-h-full flex-1 flex-col">
      <SiteHeader />

      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-10">
        <section className="mx-auto max-w-2xl text-center">
          <div className="flex flex-col items-center gap-5">
            <span className="chip w-fit">Handwritten intelligence challenge</span>
            <h1 className="text-4xl font-black leading-tight tracking-tight text-ink sm:text-5xl">
              Your brain is your
              <span className="text-brand"> best weapon.</span>
            </h1>
            <p className="text-base text-muted">
              Solve a short round of intellectual challenges and write each answer by
              hand. Compete with friends — and quietly help build a diverse, correctly
              labelled handwriting dataset.
            </p>
            <div className="flex flex-wrap justify-center gap-3">
              <Link href="/play" className="btn btn-primary">
                Start the challenge
              </Link>
              <a href="#how" className="btn btn-ghost">
                How it works
              </a>
            </div>
            <p className="text-xs text-muted">
              No account needed. Shareable results. You stay anonymous unless you opt in.
            </p>
          </div>
        </section>

        <section className="mt-16">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <h2 className="text-2xl font-bold tracking-tight text-ink">Join the glory</h2>
              <p className="mt-1 text-sm text-muted">
                Top players, ranked by total score across every round they play.
              </p>
            </div>
            <Link href="/leaderboard" className="btn btn-ghost">
              Full leaderboard
            </Link>
          </div>

          <div className="card mt-5 p-5">
            <p className="mb-4 rounded-lg border border-line bg-panel2 px-3 py-2 text-xs text-muted">
              <span className="font-semibold text-ink">The prize:</span> the top players
              win a special prize and a one-on-one meeting with Badis! — autographs and a discussion included.
            </p>
            <HomeLeaderboard />
          </div>
        </section>

        <section className="mt-12 card p-5">
          <h2 className="mb-3 text-sm font-semibold text-ink">The dataset so far</h2>
          <PublicStatsStrip />
        </section>

        <section id="how" className="mt-16">
          <h2 className="text-2xl font-bold tracking-tight text-ink">How it works</h2>
          <div className="mt-5 grid gap-4 md:grid-cols-3">
            {STEPS.map((step) => (
              <div key={step.n} className="card flex flex-col gap-2 p-5">
                <span className="font-mono text-sm text-brand">{step.n}</span>
                <h3 className="font-semibold text-ink">{step.title}</h3>
                <p className="text-sm text-muted">{step.body}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="mt-12 card p-5">
          <h2 className="text-sm font-semibold text-ink">Your drawing, how it is used</h2>
          <p className="mt-2 text-sm text-muted">
            Recognition only suggests a digit — you always confirm the final label. Every
            drawing is saved anonymously as its own image so the challenge can run. Only
            drawings you explicitly contribute are used for research and model training;
            you can play the full challenge without opting in.
          </p>
        </section>
      </main>

      <footer className="border-t border-line/60 py-6">
        <div className="mx-auto w-full max-w-5xl px-4 text-xs text-muted">
          BRAINVERSE — a gamified approach to crowdsourced handwriting data.
        </div>
      </footer>
    </div>
  );
}
