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

const SAFE_MESSAGES: Record<number, string> = {
  400: "Please check your information and try again.",
  401: "Your session may have expired. Please sign in again.",
  403: "You don’t have permission to do that.",
  404: "We couldn’t find that information.",
  409: "That information is already in use. Please review it and try again.",
  413: "This file is too large. Choose a smaller file and try again.",
  422: "Some information needs attention. Please review the form and try again.",
};

async function responseError(response: Response): Promise<ApiError> {
  return new ApiError(
    SAFE_MESSAGES[response.status] ?? "We couldn’t complete that request. Please try again or contact support.",
    response.status,
  );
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
  let response: Response;
  try { response = await fetch(path, { ...options, headers, cache: "no-store" }); }
  catch { throw new ApiError("We couldn’t connect. Check your connection and try again.", 0); }
  if (response.status === 401 && authenticated && typeof window !== "undefined") {
    clearToken();
    window.location.replace(`/login?next=${encodeURIComponent(window.location.pathname + window.location.search)}`);
  }
  return response;
}

export async function apiRequest<T>(path: string, options: RequestInit = {}, authenticated = true): Promise<T> {
  const response = await authorizedFetch(path, options, authenticated);
  if (!response.ok) {
    throw await responseError(response);
  }
  if (response.status === 204) return undefined as T;
  try { return await response.json() as T; }
  catch { throw new ApiError("We received an unexpected response. Please try again or contact support.", response.status); }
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