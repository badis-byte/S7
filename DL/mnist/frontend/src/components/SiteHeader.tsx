import Link from "next/link";

export default function SiteHeader() {
  return (
    <header className="sticky top-0 z-20 border-b border-line/70 bg-bg/80 backdrop-blur">
      <div className="mx-auto flex w-full max-w-5xl items-center justify-between px-4 py-3">
        <Link href="/" className="flex items-center gap-2">
          <span className="grid h-8 w-8 place-items-center rounded-lg bg-brand text-sm font-black text-white">
            B
          </span>
          <span className="font-black tracking-tight text-ink">
            BRAIN<span className="text-brand">VERSE</span>
          </span>
        </Link>
        <nav className="flex items-center gap-2 text-sm">
          <Link href="/" className="hidden rounded-lg px-3 py-2 text-muted transition hover:text-ink sm:block">
            Home
          </Link>
          <Link
            href="/leaderboard"
            className="hidden rounded-lg px-3 py-2 text-muted transition hover:text-ink sm:block"
          >
            Leaderboard
          </Link>
          <Link href="/play" className="btn btn-primary">
            Start challenge
          </Link>
        </nav>
      </div>
    </header>
  );
}
