import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthShell } from "@/components/auth-shell";
import "./globals.css";

export const metadata: Metadata = {
  title: "Talent Pipeline | TrackFlow",
  description: "TrackFlow People Operations recruiting workspace.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en">
      <body>
        <Suspense fallback={<main className="workspace" role="status">Loading the talent pipeline…</main>}>
          <AuthShell>{children}</AuthShell>
        </Suspense>
      </body>
    </html>
  );
}
