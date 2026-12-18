"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState, type FormEvent } from "react";
import { apiRequest, signIn, type Account } from "@/services/auth";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const query = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const resetComplete = query.get("passwordReset") === "1";

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      if (mode === "register") {
        await apiRequest<Account>("/auth/register", { method: "POST", body: JSON.stringify({ email, password }) }, false);
      }
      await signIn(email, password);
      const destination = query.get("next");
      router.replace(destination?.startsWith("/") && !destination.startsWith("//") ? destination : "/");
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Authentication failed. Please try again.");
    } finally { setBusy(false); }
  }

  return <main className="auth-page"><section className="auth-card">
    <div className="eyebrow">TRACKFLOW — OPERATIONS</div>
    <h1>{mode === "login" ? "Welcome back" : "Create your account"}</h1>
    <p>{mode === "login" ? "Sign in to continue to your workspace." : "Register an account to access TrackFlow tools."}</p>
    {mode === "login" && resetComplete && <p className="feedback success" role="status">Your password was updated. Sign in with your new password.</p>}
    <form onSubmit={submit} className="auth-form">
      <label>Email address<input type="email" required autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} /></label>
      <label>Password<input type="password" required minLength={8} autoComplete={mode === "login" ? "current-password" : "new-password"} value={password} onChange={(event) => setPassword(event.target.value)} /></label>
      {error && <p className="feedback error" role="alert">{error}</p>}
      <button className="button primary" type="submit" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Register"}</button>
    </form>
    {mode === "login" && <p className="auth-switch"><Link href="/forgot-password">Forgot your password?</Link></p>}
    <p className="auth-switch">{mode === "login" ? <>New to TrackFlow? <Link href="/register">Create an account</Link></> : <>Already registered? <Link href="/login">Sign in</Link></>}</p>
  </section></main>;
}