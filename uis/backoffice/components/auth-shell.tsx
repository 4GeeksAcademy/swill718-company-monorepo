"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { apiRequest, clearToken, type Account } from "@/services/auth";
import { messageOf } from "@/components/ui";

export function AuthShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const publicRoute = pathname === "/login" || pathname === "/register" || pathname === "/forgot-password" || pathname === "/reset-password";
  const [validatedPath, setValidatedPath] = useState<string | null>(null);
  const [account, setAccount] = useState<Account | null>(null);
  const [sessionError, setSessionError] = useState("");

  useEffect(() => {
    let active = true;
    setSessionError("");
    if (publicRoute) {
      return () => { active = false; };
    }
    if (!localStorage.getItem("trackflow_access_token")) {
      router.replace(`/login?next=${encodeURIComponent(pathname + window.location.search)}`);
      return () => { active = false; };
    }
    apiRequest<Account>("/auth/me").then((user) => {
      if (active) { setAccount(user); setValidatedPath(pathname); }
    }).catch((failure) => {
      if (active) setSessionError(messageOf(failure));
    });
    return () => { active = false; };
  }, [pathname, publicRoute, router]);

  if (publicRoute) return <>{children}</>;
  if (validatedPath !== pathname) return <main className="workspace">{sessionError
    ? <section className="directory"><p className="feedback error" role="alert">{sessionError}</p><button className="button secondary" type="button" onClick={() => window.location.reload()}>Try again</button><Link className="button secondary" href="/login">Back to sign in</Link></section>
    : <p role="status">Checking your session…</p>}</main>;
  return <>
    <header className="topbar"><div className="topbar-inner">
      <Link href="/" className="brand"><span className="brand-mark">T</span>TrackFlow</Link>
      <span className="topbar-divider" /><span className="workspace-label">Operations</span>
      <nav className="topbar-nav"><Link href="/">Home</Link><Link href="/incidents">Incident analysis</Link><Link href="/profile">Profile</Link><Link href="/account/change-password">Change password</Link></nav>
      <span className="internal-label">{account?.email}</span>
      <button className="button secondary" onClick={() => { clearToken(); router.replace("/login"); }}>Log out</button>
    </div></header>
    {children}
  </>;
}