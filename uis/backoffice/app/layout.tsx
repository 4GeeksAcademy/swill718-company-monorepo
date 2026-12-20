import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthShell } from "@/components/auth-shell";
import "./globals.css";

export const metadata: Metadata = {
  title: "TrackFlow Operations",
  description: "Internal operations workspace for TrackFlow.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body><Suspense fallback={<main className="workspace" role="status">Loading…</main>}><AuthShell>{children}</AuthShell></Suspense></body>
    </html>
  );
}
