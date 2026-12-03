import type { Metadata } from "next";

import AdminView from "./AdminView";

export const metadata: Metadata = {
  title: "Admin — BRAINVERSE",
  description: "Campaign dashboard, dataset inspection and export.",
  robots: { index: false, follow: false },
};

export default function AdminPage() {
  return <AdminView />;
}
