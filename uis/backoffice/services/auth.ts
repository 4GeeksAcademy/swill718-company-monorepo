"use client";

export const TOKEN_KEY = "trackflow_access_token";

export interface Account {
  id: string;
  email: string;
  role: string;
  is_active: boolean;
}

export interface Profile {
  id: string;
  user_uuid: string;
  display_name: string;
  phone: string | null;
  address: string | null;
}

export class ApiError extends Error {
  constructor(message: string, readonly status: number) { super(message); }
}

export function getToken() {
  return typeof window === "undefined" ? null : window.localStorage.getItem(TOKEN_KEY);
}

export function clearToken() {
  if (typeof window !== "undefined") window.localStorage.removeItem(TOKEN_KEY);
}

export async function authorizedFetch(path: string, options: RequestInit = {}, authenticated = true) {
  const headers = new Headers(options.headers);
  if (authenticated) {
    const token = getToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
  }
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(path, { ...options, headers, cache: "no-store" });
  if (response.status === 401 && authenticated && typeof window !== "undefined") {
    clearToken();
    window.location.replace(`/login?next=${encodeURIComponent(window.location.pathname + window.location.search)}`);
  }
  return response;
}

export async function apiRequest<T>(path: string, options: RequestInit = {}, authenticated = true): Promise<T> {
  const response = await authorizedFetch(path, options, authenticated);
  if (!response.ok) {
    const result = await response.json().catch(() => null);
    const detail = result?.detail;
    throw new ApiError(typeof detail === "string" ? detail : `Request failed (${response.status}).`, response.status);
  }
  return response.status === 204 ? undefined as T : await response.json() as T;
}

export async function signIn(email: string, password: string) {
  const body = new URLSearchParams({ username: email, password });
  const result = await apiRequest<{ access_token: string }>('/auth/login', {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  }, false);
  window.localStorage.setItem(TOKEN_KEY, result.access_token);
}

export function signOut() {
  clearToken();
  window.location.replace("/login");
}