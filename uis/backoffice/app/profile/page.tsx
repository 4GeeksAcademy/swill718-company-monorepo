"use client";

import { useEffect, useState, type FormEvent } from "react";
import { ApiError, apiRequest, type Account, type Profile } from "@/services/auth";

export default function ProfilePage() {
  const [account, setAccount] = useState<Account | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [displayName, setDisplayName] = useState("");
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    apiRequest<Account>("/auth/me").then(async (user) => {
      if (!active) return;
      setAccount(user);
      try {
        const details = await apiRequest<Profile>(`/profiles/${encodeURIComponent(user.id)}`);
        if (!active) return;
        setProfile(details); setDisplayName(details.display_name); setPhone(details.phone ?? ""); setAddress(details.address ?? "");
      } catch (failure) {
        if (!(failure instanceof ApiError) || failure.status !== 404) {
          if (active) setError(failure instanceof Error ? failure.message : "Could not load profile.");
        }
      }
    }).catch((failure) => { if (active) setError(failure instanceof Error ? failure.message : "Could not load profile."); });
    return () => { active = false; };
  }, []);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setMessage(""); setError("");
    if (!account) return;
    const body = JSON.stringify({ display_name: displayName, phone, address });
    try {
      const saved = await apiRequest<Profile>(`/profiles/${encodeURIComponent(account.id)}`, {
        method: profile ? "PATCH" : "POST", body,
      });
      setProfile(saved); setMessage("Profile saved.");
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Could not save profile.");
    }
  }

  return <main className="workspace"><div className="page-heading"><div><div className="eyebrow">ACCOUNT</div><h1>Your profile</h1><p>Manage your contact details and account information.</p></div></div>
    <section className="directory profile-card">
      {account ? <><p><strong>Email</strong><br />{account.email}</p><p><strong>Role</strong><br />{account.role}</p>
        <form onSubmit={save} className="auth-form">
          <label>Display name<input required maxLength={120} value={displayName} onChange={(event) => setDisplayName(event.target.value)} /></label>
          <label>Phone<input maxLength={40} value={phone} onChange={(event) => setPhone(event.target.value)} /></label>
          <label>Address<textarea maxLength={250} value={address} onChange={(event) => setAddress(event.target.value)} /></label>
          {error && <p className="feedback error" role="alert">{error}</p>}{message && <p className="feedback success" role="status">{message}</p>}
          <button className="button primary" type="submit">Save profile</button>
        </form></> : <p role="status">Loading profile…</p>}
    </section>
  </main>;
}