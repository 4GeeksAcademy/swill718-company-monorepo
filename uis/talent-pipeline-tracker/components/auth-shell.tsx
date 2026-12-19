"use client";

import { usePathname, useRouter } from "next/navigation";
import Link from "next/link";
import { useEffect, useState, type ReactNode } from "react";
import { apiRequest, signOut, type Account } from "@/services/auth";
import { Workspace } from "@/components/workspace";
import { messageOf } from "@/components/ui";

export function AuthShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const isPublic = pathname === "/login" || pathname === "/register" || pathname === "/forgot-password" || pathname === "/reset-password";
  const [validatedPath, setValidatedPath] = useState<string | null>(null);
  const [account, setAccount] = useState<Account | null>(null);
  const [sessionError, setSessionError] = useState("");

  useEffect(() => {
    let active = true;
    setSessionError("");
    if (isPublic) return () => { active = false; };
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
  }, [isPublic, pathname, router]);

  if (isPublic) return <>{children}</>;
  if (validatedPath !== pathname) return <main className="workspace">{sessionError
    ? <section className="directory"><p className="feedback error" role="alert">{sessionError}</p><button className="button secondary" type="button" onClick={() => window.location.reload()}>Try again</button><Link className="button secondary" href="/login">Back to sign in</Link></section>
    : <p role="status">Checking your session…</p>}</main>;
  return <>
    <div className="session-bar"><span>Signed in as {account?.email}</span><Link href="/profile">Profile</Link><Link href="/account/change-password">Change password</Link><button type="button" onClick={signOut}>Log out</button></div>
    {pathname === "/profile" ? children : <Workspace>{children}</Workspace>}
  </>;
}