"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState, type FormEvent } from "react";
import { apiRequest } from "@/services/auth";
import { messageOf } from "@/components/ui";

export function ForgotPasswordForm() {
  const [email, setEmail] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      await apiRequest<{ message: string }>("/auth/forgot-password", {
        method: "POST", body: JSON.stringify({ email }),
      }, false);
      setSubmitted(true);
    } catch {
      setError("We couldn’t send the request just now. Please try again or contact support.");
    } finally { setBusy(false); }
  }

  return <main className="auth-page"><section className="auth-card">
    <div className="eyebrow">ACCOUNT RECOVERY</div><h1>Forgot your password?</h1>
    {submitted ? <p className="feedback success" role="status">If that address is in our system, you&apos;ll receive a password reset link.</p> : <>
      <p>Enter the email address associated with your account. We&apos;ll send a link if there&apos;s a matching account.</p>
      <form onSubmit={submit} className="auth-form"><label>Email address<input type="email" required autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} /></label>
        {error && <p className="feedback error" role="alert">{error}</p>}
        <button className="button primary" type="submit" disabled={busy}>{busy ? "Sending…" : "Send reset link"}</button>
      </form>
    </>}
    <p className="auth-switch"><Link href="/login">Back to sign in</Link></p>
  </section></main>;
}

export function ResetPasswordForm() {
  const router = useRouter();
  const query = useSearchParams();
  const token = query.get("token") ?? "";
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError("");
    if (!token) { setError("This reset link is missing its token. Request a new link."); return; }
    if (password !== confirmation) { setError("Passwords do not match."); return; }
    setBusy(true);
    try {
      await apiRequest<{ message: string }>("/auth/reset-password", {
        method: "POST", body: JSON.stringify({ token, new_password: password }),
      }, false);
      router.replace("/login?passwordReset=1");
    } catch (failure) { setError(messageOf(failure)); }
    finally { setBusy(false); }
  }

  return <main className="auth-page"><section className="auth-card">
    <div className="eyebrow">ACCOUNT RECOVERY</div><h1>Set a new password</h1>
    {!token ? <><p className="feedback error" role="alert">This reset link is incomplete or expired. Request a new link to continue.</p><Link className="button primary" href="/forgot-password">Request a new reset link</Link></> : <><p>Choose a new password for your account.</p>
    <form onSubmit={submit} className="auth-form">
      <label>New password<input type="password" required minLength={8} maxLength={72} autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} /></label>
      <label>Confirm new password<input type="password" required minLength={8} maxLength={72} autoComplete="new-password" value={confirmation} onChange={(event) => setConfirmation(event.target.value)} /></label>
      {error && <p className="feedback error" role="alert">{error}</p>}
      <button className="button primary" type="submit" disabled={busy}>{busy ? "Updating…" : "Update password"}</button>
    </form></>}
    <p className="auth-switch"><Link href="/login">Back to sign in</Link></p>
  </section></main>;
}

export function ChangePasswordForm() {
  const [currentPassword, setCurrentPassword] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setMessage(""); setError("");
    if (password !== confirmation) { setError("New password and confirmation do not match."); return; }
    setBusy(true);
    try {
      const result = await apiRequest<{ message: string }>("/auth/change-password", {
        method: "POST", body: JSON.stringify({ current_password: currentPassword, new_password: password }),
      });
      setMessage(result.message); setCurrentPassword(""); setPassword(""); setConfirmation("");
    } catch (failure) { setError(messageOf(failure)); }
    finally { setBusy(false); }
  }

  return <main className="workspace"><div className="page-heading"><div><div className="eyebrow">ACCOUNT</div><h1>Change password</h1><p>Use your current password to set a new one.</p></div></div>
    <section className="directory profile-card"><form onSubmit={submit} className="auth-form">
      <label>Current password<input type="password" required autoComplete="current-password" value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} /></label>
      <label>New password<input type="password" required minLength={8} maxLength={72} autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} /></label>
      <label>Confirm new password<input type="password" required minLength={8} maxLength={72} autoComplete="new-password" value={confirmation} onChange={(event) => setConfirmation(event.target.value)} /></label>
      {error && <p className="feedback error" role="alert">{error}</p>}{message && <p className="feedback success" role="status">{message}</p>}
      <button className="button primary" type="submit" disabled={busy}>{busy ? "Updating…" : "Change password"}</button>
    </form></section>
  </main>;
}