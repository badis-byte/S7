import type { Metadata } from "next";

import LeaderboardView from "./LeaderboardView";

export const metadata: Metadata = {
  title: "Leaderboard — BRAINVERSE",
  description: "See the top BRAINVERSE scores from around the world.",
};

export default function LeaderboardPage() {
  return <LeaderboardView />;
}
