import type { Metadata } from "next";

import Challenge from "./Challenge";

export const metadata: Metadata = {
  title: "Challenge — BRAINVERSE",
  description: "Solve short intellectual challenges and write your answers by hand.",
};

export default function PlayPage() {
  return <Challenge />;
}
