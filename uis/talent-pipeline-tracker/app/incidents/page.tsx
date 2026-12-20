"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";

type Origin = "customer" | "branch" | "internal";
type Status = "open" | "in_progress" | "resolved" | "discarded";
type Branch = "central" | "la_warehouse" | "la_office" | "zaragoza_warehouse" | "zaragoza_office";
type Category = "lost_parcel" | "delivery_failure" | "inventory_discrepancy" | "carrier_issue" | "returns_issue" | "warehouse_incident" | "system_failure" | "client_complaint" | "other";

type Incident = {
  id: string; title: string; description: string; origin: Origin; reporter: string;
  branch: Branch; category: Category; customer_email: string | null;
  tracking_number: string | null; status: Status; created_at: string; updated_at: string;
};
type Summary = {
  total: number; open: number; in_progress: number; resolved: number; discarded: number;
  by_origin: Record<string, number>; by_branch: Record<string, number>; by_category: Record<string, number>;
};
type FormValues = Omit<Incident, "id" | "status" | "created_at" | "updated_at">;

const BRANCH_LABELS: Record<Branch, string> = {
  central: "Central",
  la_warehouse: "Los Angeles — Warehouse",
  la_office: "Los Angeles — Office",
  zaragoza_warehouse: "Zaragoza — Warehouse",
  zaragoza_office: "Zaragoza — Office",
};
const CATEGORY_LABELS: Record<Category, string> = {
  lost_parcel: "Lost parcel",
  delivery_failure: "Delivery failure",
  inventory_discrepancy: "Inventory discrepancy",
  carrier_issue: "Carrier issue",
  returns_issue: "Returns issue",
  warehouse_incident: "Warehouse incident",
  system_failure: "System failure",
  client_complaint: "Client complaint",
  other: "Other",
};
const CATEGORY_ENTRIES = Object.entries(CATEGORY_LABELS) as [Category, string][];
const BRANCH_ENTRIES = Object.entries(BRANCH_LABELS) as [Branch, string][];
const ORIGIN_LABELS: Record<Origin, string> = { customer: "Customer report", branch: "Operational branch", internal: "Internal" };

const emptyForm: FormValues = {
  title: "", description: "", origin: "customer", reporter: "",
  branch: "central", category: "delivery_failure", customer_email: "", tracking_number: "",
};
const statusLabels: Record<Status, string> = { open: "Open", in_progress: "In progress", resolved: "Resolved", discarded: "Discarded" };
const dateLabel = (value: string) => new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));

async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = window.localStorage.getItem("trackflow_access_token");
  const headers: Record<string, string> = { ...(options.headers as Record<string, string> || {}) };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (!headers["Content-Type"]) headers["Content-Type"] = "application/json";
  const response = await fetch(path, { ...options, headers, cache: "no-store" });
  if (!response.ok) {
    const text = await response.text().catch(() => "");
    throw new Error(text || `Request failed (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as T;
}

function SummaryCard({ title, children }: { title: string; children: React.ReactNode }) {
  return <details className="incident-summary-group"><summary><strong>{title}</strong></summary><div className="incident-summary-grid">{children}</div></details>;
}

function SummaryBar({ label, count, total }: { label: string; count: number; total: number }) {
  return <div className="incident-bar"><span className="incident-bar-label">{label}</span><span className="incident-bar-fill" style={{ width: `${total ? Math.round(count / total * 100) : 0}%` }} /><span className="incident-bar-count">{count}</span></div>;
}

type IncidentsResponse = { items: Incident[]; total: number };

export default function IncidentManager() {
  const [incidents, setIncidents] = useState<IncidentsResponse>({ items: [], total: 0 });
  const [summary, setSummary] = useState<Summary | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [searchText, setSearchText] = useState("");
  const [filters, setFilters] = useState<Record<string, string>>({});
  const [page, setPage] = useState(0);
  const perPage = 20;

  const load = useCallback(() => {
    const params = new URLSearchParams({ limit: String(perPage), offset: String(page * perPage) });
    if (searchText) params.set("search", searchText);
    Object.entries(filters).forEach(([k, v]) => { if (v) params.set(k, v); });
    apiRequest<IncidentsResponse>(`/api/incidents?${params}`).then(setIncidents).catch(() => {});
    apiRequest<Summary>("/api/incidents/summary").then(setSummary).catch(() => {});
  }, [searchText, filters, page]);

  useEffect(() => { load(); }, [load]);

  const [form, setForm] = useState<FormValues>(emptyForm);
  const [error, setError] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const body = { ...form, customer_email: form.customer_email || null, tracking_number: form.tracking_number || null };
      await apiRequest<Incident>("/api/incidents", { method: "POST", body: JSON.stringify(body) });
      setForm(emptyForm);
      load();
    } catch (e) { setError(e instanceof Error ? e.message : "Failed to create incident"); }
    finally { setSubmitting(false); }
  }

  return (
    <main className="workspace">
      <div className="page-heading"><div><h1>Incident Manager</h1><p>Log and track operational incidents across TrackFlow.</p></div></div>

      {error && <div className="feedback error">{error}</div>}

      <details className="incident-form-section">
        <summary><strong>Report an incident</strong></summary>
        <form className="incident-form" onSubmit={submit}>
          <div className="incident-field"><label>Title *</label><input value={form.title} onChange={e => setForm({ ...form, title: e.target.value })} required minLength={3} /></div>
          <div className="incident-field"><label>Description *</label><textarea value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} required minLength={10} rows={4} /></div>
          <div className="incident-field"><label>Origin *</label><select value={form.origin} onChange={e => setForm({ ...form, origin: e.target.value as Origin, customer_email: e.target.value !== "customer" ? "" : form.customer_email, tracking_number: e.target.value !== "customer" ? "" : form.tracking_number })}>{Object.entries(ORIGIN_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
          <div className="incident-field"><label>Reporter *</label><input value={form.reporter} onChange={e => setForm({ ...form, reporter: e.target.value })} required minLength={2} /></div>
          <div className="incident-field"><label>Branch *</label><select value={form.branch} onChange={e => setForm({ ...form, branch: e.target.value as Branch })}>{BRANCH_ENTRIES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
          <div className="incident-field"><label>Category *</label><select value={form.category} onChange={e => setForm({ ...form, category: e.target.value as Category })}>{CATEGORY_ENTRIES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
          {form.origin === "customer" && <>
            <div className="incident-field"><label>Customer email</label><input type="email" value={form.customer_email} onChange={e => setForm({ ...form, customer_email: e.target.value })} /></div>
            <div className="incident-field"><label>Tracking number</label><input value={form.tracking_number} onChange={e => setForm({ ...form, tracking_number: e.target.value })} /></div>
          </>}
          <div className="incident-actions"><button type="submit" className="button primary" disabled={submitting}>{submitting ? "Saving…" : "Report incident"}</button></div>
        </form>
      </details>

      <div className="incident-filters">
        <input className="incident-search" placeholder="Search incidents…" value={searchText} onChange={e => { setSearchText(e.target.value); setPage(0); }} />
        <select value={filters.status || ""} onChange={e => { setFilters(f => ({ ...f, status: e.target.value })); setPage(0); }}><option value="">All statuses</option>{Object.entries(statusLabels).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
        <select value={filters.origin || ""} onChange={e => { setFilters(f => ({ ...f, origin: e.target.value })); setPage(0); }}><option value="">All origins</option>{Object.entries(ORIGIN_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
        <select value={filters.branch || ""} onChange={e => { setFilters(f => ({ ...f, branch: e.target.value })); setPage(0); }}><option value="">All branches</option>{BRANCH_ENTRIES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
        <select value={filters.category || ""} onChange={e => { setFilters(f => ({ ...f, category: e.target.value })); setPage(0); }}><option value="">All categories</option>{CATEGORY_ENTRIES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
      </div>

      {summary && <div className="incident-insights"><h3>Summary</h3>
        <SummaryCard title="By origin">{summary.by_origin && Object.entries(summary.by_origin).map(([k, v]) => <SummaryBar key={k} label={ORIGIN_LABELS[k as Origin] || k} count={v} total={summary.total} />)}</SummaryCard>
        <SummaryCard title="By branch">{summary.by_branch && Object.entries(summary.by_branch).map(([k, v]) => <SummaryBar key={k} label={BRANCH_LABELS[k as Branch] || k} count={v} total={summary.total} />)}</SummaryCard>
        <SummaryCard title="By category">{summary.by_category && Object.entries(summary.by_category).map(([k, v]) => <SummaryBar key={k} label={CATEGORY_LABELS[k as Category] || k} count={v} total={summary.total} />)}</SummaryCard>
        <p className="incident-summary-total">{summary.total} total ({summary.open} open, {summary.in_progress} in progress, {summary.resolved} resolved, {summary.discarded} discarded)</p>
      </div>}

      <table className="incident-table"><thead><tr><th>Title</th><th>Status</th><th>Branch</th><th>Category</th><th>Date</th></tr></thead><tbody>
        {incidents.items.map((inc) => <tr key={inc.id}><td><strong>{inc.title}</strong><br /><span className="incident-meta">{inc.origin} · {inc.reporter}</span></td>
          <td><span className={`status-badge ${inc.status}`}>{statusLabels[inc.status] || inc.status}</span></td><td>{BRANCH_LABELS[inc.branch] || inc.branch}</td><td>{CATEGORY_LABELS[inc.category] || inc.category}</td><td>{dateLabel(inc.created_at)}</td></tr>)}
      </tbody></table>
      {incidents.total > perPage && <div className="pagination"><button disabled={page === 0} onClick={() => setPage(p => p - 1)}>Previous</button><span>Page {page + 1} of {Math.ceil(incidents.total / perPage)}</span><button disabled={(page + 1) * perPage >= incidents.total} onClick={() => setPage(p => p + 1)}>Next</button></div>}
    </main>
  );
}