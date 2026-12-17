import type { Candidate, CandidateInput, Note } from "@/types/candidate";
import { apiRequest } from "@/services/auth";

async function request<T>(path: string, method = "GET", body?: object, signal?: AbortSignal): Promise<T> {
  return apiRequest<T>(`/records${path}`, {
    method,
    signal,
    ...(body && { body: JSON.stringify(body) }),
  });
}

const record = (id: string) => `/${encodeURIComponent(id)}`;

export const records = {
  list: (signal?: AbortSignal) => request<Candidate[]>("", "GET", undefined, signal),
  get: (id: string, signal?: AbortSignal) => request<Candidate>(record(id), "GET", undefined, signal),
  create: (data: CandidateInput) => request<Candidate>("", "POST", data),
  replace: (id: string, data: CandidateInput) => request<Candidate>(record(id), "PUT", data),
  update: (id: string, data: Partial<Pick<CandidateInput, "status" | "stage">>) =>
    request<Candidate>(record(id), "PATCH", data),
  notes: (id: string, signal?: AbortSignal) => request<Note[]>(`${record(id)}/notes`, "GET", undefined, signal),
  addNote: (id: string, text: string) => request<Note>(`${record(id)}/notes`, "POST", { text }),
  deleteNote: (id: string, noteId: string) =>
    request<void>(`${record(id)}/notes/${encodeURIComponent(noteId)}`, "DELETE"),
};
