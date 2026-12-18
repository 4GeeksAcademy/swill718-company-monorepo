"use client";

import { usePathname, useRouter } from "next/navigation";
import Link from "next/link";
import { useEffect, useState, type ReactNode } from "react";
import { apiRequest, clearToken, signOut, type Account } from "@/services/auth";
import { Workspace } from "@/components/workspace";

export function AuthShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const isPublic = pathname === "/login" || pathname === "/register" || pathname === "/forgot-password" || pathname === "/reset-password";
  const [validatedPath, setValidatedPath] = useState<string | null>(null);
  const [account, setAccount] = useState<Account | null>(null);

  useEffect(() => {
    let active = true;
    if (isPublic) return () => { active = false; };
    if (!localStorage.getItem("trackflow_access_token")) {
      router.replace(`/login?next=${encodeURIComponent(pathname + window.location.search)}`);
      return () => { active = false; };
    }
    apiRequest<Account>("/auth/me").then((user) => {
      if (active) { setAccount(user); setValidatedPath(pathname); }
    }).catch(() => {
      clearToken();
      if (active) router.replace(`/login?next=${encodeURIComponent(pathname + window.location.search)}`);
    });
    return () => { active = false; };
  }, [isPublic, pathname, router]);

  if (isPublic) return <>{children}</>;
  if (validatedPath !== pathname) return <main className="workspace" role="status">Checking your session…</main>;
  return <>
    <div className="session-bar"><span>Signed in as {account?.email}</span><Link href="/profile">Profile</Link><Link href="/account/change-password">Change password</Link><button type="button" onClick={signOut}>Log out</button></div>
    {pathname === "/profile" ? children : <Workspace>{children}</Workspace>}
  </>;
}