"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { ApiError, apiRequest } from "@/services/auth";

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

function friendlyError(error: unknown) {
  if (error instanceof ApiError) return error.message;
  return "We couldn't save this incident right now. Please try again.";
}

export function IncidentManager() {
  const [form, setForm] = useState<FormValues>(emptyForm);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [items, setItems] = useState<Incident[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [query, setQuery] = useState("");
  const [filterStatus, setFilterStatus] = useState("");
  const [filterOrigin, setFilterOrigin] = useState("");
  const [filterBranch, setFilterBranch] = useState("");
  const [filterCategory, setFilterCategory] = useState("");
  const [listTotal, setListTotal] = useState(0);
  const requestSequence = useRef(0);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [pageError, setPageError] = useState("");
  const [success, setSuccess] = useState("");

  const refresh = useCallback(async (silent = false) => {
    const currentRequest = ++requestSequence.current;
    if (!silent) setLoading(true);
    if (!silent) setPageError("");
    try {
      const params = new URLSearchParams();
      if (query.trim()) params.set("search", query.trim());
      if (filterStatus) params.set("status", filterStatus);
      if (filterOrigin) params.set("origin", filterOrigin);
      if (filterBranch) params.set("branch", filterBranch);
      if (filterCategory) params.set("category", filterCategory);
      const [list, metrics] = await Promise.all([
        apiRequest<{ items: Incident[]; total: number }>(`/api/incidents?${params.toString()}`),
        apiRequest<Summary>("/api/incidents/summary"),
      ]);
      if (currentRequest !== requestSequence.current) return;
      setItems(list.items);
      setListTotal(list.total);
      setSummary(metrics);
    } catch (error) {
      if (currentRequest === requestSequence.current) setPageError(friendlyError(error));
    } finally {
      if (!silent && currentRequest === requestSequence.current) setLoading(false);
    }
  }, [query, filterStatus, filterOrigin, filterBranch, filterCategory]);

  useEffect(() => {
    const timer = window.setTimeout(() => { void refresh(); }, query ? 250 : 0);
    const poll = window.setInterval(() => { void refresh(true); }, 15000);
    return () => { window.clearTimeout(timer); window.clearInterval(poll); };
  }, [refresh, query]);

  const validate = () => {
    const next: Record<string, string> = {};
    if (form.title.trim().length < 3) next.title = "Add a short title (at least 3 characters).";
    if (form.description.trim().length < 10) next.description = "Add a few details (at least 10 characters).";
    if (form.reporter.trim().length < 2) next.reporter = "Enter the name of the person reporting this incident.";
    if (!form.branch) next.branch = "Select the affected branch.";
    if (!form.category) next.category = "Choose a category for this incident.";
    if (form.customer_email && !/^\S+@\S+\.\S+$/.test(form.customer_email)) next.customer_email = "Enter a valid customer email address.";
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSuccess("");
    setPageError("");
    if (!validate()) return;
    setSaving(true);
    try {
      await apiRequest<Incident>("/api/incidents", {
        method: "POST",
        body: JSON.stringify({ ...form, customer_email: form.customer_email || null, tracking_number: form.tracking_number || null }),
      });
      setForm(emptyForm);
      setErrors({});
      setSuccess("Incident logged. It is now visible to your team.");
      await refresh();
    } catch (error) {
      setPageError(friendlyError(error));
    } finally {
      setSaving(false);
    }
  };

  const updateStatus = async (incident: Incident, status: Status) => {
    setPageError("");
    try {
      await apiRequest<Incident>(`/api/incidents/${incident.id}/status`, { method: "PATCH", body: JSON.stringify({ status }) });
      await refresh();
    } catch (error) {
      setPageError(friendlyError(error));
    }
  };

  const showCustomerFields = form.origin === "customer";

  return <main className="incident-manager">
    <header className="incident-hero">
      <div><span className="eyebrow">TRACKFLOW · OPERATIONS</span><h1>Incident manager</h1><p>One shared place to log, find, and follow operational and customer issues.</p></div>
      <div className="live-indicator"><span />Live team workspace</div>
    </header>

    {summary && <section className="incident-stats" aria-label="Incident overview">
      <article><span>Total incidents</span><strong>{summary.total}</strong><small>Across all teams and origins</small></article>
      <article><span>Open</span><strong>{summary.open}</strong><small>Awaiting attention</small></article>
      <article><span>In progress</span><strong>{summary.in_progress}</strong><small>Being worked on</small></article>
      <article><span>Resolved</span><strong>{summary.resolved}</strong><small>Closed successfully</small></article>
    </section>}

    {pageError && <div className="incident-alert error" role="alert"><strong>We couldn't complete that.</strong><span>{pageError}</span><button type="button" onClick={() => void refresh()}>Try again</button></div>}
    {success && <div className="incident-alert success" role="status">{success}</div>}

    <div className="incident-layout">
      <section className="incident-card incident-form-card" aria-labelledby="new-incident-heading">
        <div className="card-heading"><div><span className="section-kicker">NEW REPORT</span><h2 id="new-incident-heading">Log an incident</h2></div><span className="form-mark">+</span></div>
        <p className="card-intro">Share what happened so the right team can follow up.</p>
        <form onSubmit={submit} noValidate>
          <label className="incident-field">Incident title <span className="required">*</span>
            <input value={form.title} maxLength={160} aria-invalid={!!errors.title} aria-describedby={errors.title ? "title-error" : undefined} placeholder="e.g. Shipment delayed at Zaragoza hub" onChange={e => setForm({ ...form, title: e.target.value })} />
            {errors.title && <small id="title-error" className="field-error">{errors.title}</small>}
          </label>
          <label className="incident-field">What happened? <span className="required">*</span>
            <textarea rows={4} maxLength={5000} aria-invalid={!!errors.description} placeholder="Add useful details, impact, and any steps already taken…" value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} />
            {errors.description && <small className="field-error">{errors.description}</small>}
          </label>
          <div className="incident-field-grid">
            <label className="incident-field">Origin <span className="required">*</span>
              <select value={form.origin} onChange={e => setForm({ ...form, origin: e.target.value as Origin })}>
                <option value="customer">Customer report</option>
                <option value="branch">Operational branch</option>
                <option value="internal">Internal</option>
              </select>
            </label>
            <label className="incident-field">Reported by <span className="required">*</span>
              <input value={form.reporter} aria-invalid={!!errors.reporter} placeholder="Your name" onChange={e => setForm({ ...form, reporter: e.target.value })} />
              {errors.reporter && <small className="field-error">{errors.reporter}</small>}
            </label>
          </div>
          <div className="incident-field-grid">
            <label className="incident-field">Branch <span className="required">*</span>
              <select value={form.branch} onChange={e => setForm({ ...form, branch: e.target.value as Branch })}>
                {BRANCH_ENTRIES.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
              </select>
              {errors.branch && <small className="field-error">{errors.branch}</small>}
            </label>
            <label className="incident-field">Category <span className="required">*</span>
              <select value={form.category} onChange={e => setForm({ ...form, category: e.target.value as Category })}>
                {CATEGORY_ENTRIES.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
              </select>
              {errors.category && <small className="field-error">{errors.category}</small>}
            </label>
          </div>
          {showCustomerFields && <div className="incident-field-grid">
            <label className="incident-field">Customer email <span className="optional">Optional</span>
              <input type="email" value={form.customer_email ?? ""} aria-invalid={!!errors.customer_email} placeholder="customer@company.com" onChange={e => setForm({ ...form, customer_email: e.target.value })} />
              {errors.customer_email && <small className="field-error">{errors.customer_email}</small>}
            </label>
            <label className="incident-field">Tracking number <span className="optional">Optional</span>
              <input value={form.tracking_number ?? ""} placeholder="Shipment reference" onChange={e => setForm({ ...form, tracking_number: e.target.value })} />
            </label>
          </div>}
          <button type="submit" className="button primary incident-submit" disabled={saving}>{saving ? <><span className="button-spinner" />Saving incident…</> : "Submit incident report"}</button>
          <p className="form-footnote">Required fields are marked with <span className="required">*</span></p>
        </form>
      </section>

      <section className="incident-card incident-list-card" aria-labelledby="incident-list-heading">
        <div className="card-heading list-title"><div><span className="section-kicker">SHARED REGISTER</span><h2 id="incident-list-heading">Recent incidents <span className="list-count">{summary?.total ?? 0}</span></h2></div><button className="refresh-button" type="button" onClick={() => void refresh()} disabled={loading} aria-label="Refresh incidents">↻</button></div>
        <p className="card-intro">Search incidents and keep everyone up to date.</p>
        <div className="incident-filters">
          <label className="incident-search"><span aria-hidden="true">⌕</span><input aria-label="Search incidents" placeholder="Search title, details, branch, category…" value={query} onChange={e => setQuery(e.target.value)} /></label>
          <select aria-label="Filter by status" value={filterStatus} onChange={e => setFilterStatus(e.target.value)}>
            <option value="">All statuses</option>
            <option value="open">Open</option>
            <option value="in_progress">In progress</option>
            <option value="resolved">Resolved</option>
            <option value="discarded">Discarded</option>
          </select>
          <select aria-label="Filter by origin" value={filterOrigin} onChange={e => setFilterOrigin(e.target.value)}>
            <option value="">All origins</option>
            <option value="customer">Customer</option>
            <option value="branch">Branch</option>
            <option value="internal">Internal</option>
          </select>
          <select aria-label="Filter by branch" value={filterBranch} onChange={e => setFilterBranch(e.target.value)}>
            <option value="">All branches</option>
            {BRANCH_ENTRIES.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select>
          <select aria-label="Filter by category" value={filterCategory} onChange={e => setFilterCategory(e.target.value)}>
            <option value="">All categories</option>
            {CATEGORY_ENTRIES.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select>
        </div>
        {loading && <div className="incident-list-message" role="status"><span className="button-spinner" /> Loading incidents…</div>}
        {!loading && items.length === 0 && <div className="incident-list-message"><span className="empty-icon">⌕</span><strong>No incidents found</strong><span>Try another search or log a new report.</span></div>}
        {!loading && items.length > 0 && <div className="incident-list">
          {items.map(incident => <article className="incident-row" key={incident.id}>
            <div className="incident-row-main"><div className="incident-row-title"><h3>{incident.title}</h3></div><p>{incident.description}</p><div className="incident-meta"><span>{ORIGIN_LABELS[incident.origin]}</span><i>·</i><span>{BRANCH_LABELS[incident.branch]}</span><i>·</i><span>{CATEGORY_LABELS[incident.category]}</span><i>·</i><time dateTime={incident.created_at}>{dateLabel(incident.created_at)}</time></div><small className="reporter-line">Reported by {incident.reporter}{incident.tracking_number ? ` · ${incident.tracking_number}` : ""}</small></div>
            <div className="incident-row-actions"><span className={`lifecycle lifecycle-${incident.status}`}>{statusLabels[incident.status]}</span><label className="sr-only" htmlFor={`status-${incident.id}`}>Update status for {incident.title}</label><select id={`status-${incident.id}`} value={incident.status} onChange={e => void updateStatus(incident, e.target.value as Status)}><option value="open">Open</option><option value="in_progress">In progress</option><option value="resolved">Resolved</option><option value="discarded">Discarded</option></select></div>
          </article>)}
        </div>}
        <div className="list-footer"><span>Showing {items.length} of {listTotal} matching incidents</span><span>Updated just now</span></div>
      </section>
    </div>
    {summary && <section className="incident-insights" aria-label="Incident breakdown">
      <div><h2>At a glance</h2><p>Current incident mix across the company</p></div>
      <div className="insight-group"><span>By origin</span><strong>{summary.by_origin.customer ?? 0}<small>Customer</small></strong><strong>{summary.by_origin.branch ?? 0}<small>Branch</small></strong><strong>{summary.by_origin.internal ?? 0}<small>Internal</small></strong></div>
      <div className="insight-group"><span>By branch</span>
        {BRANCH_ENTRIES.map(([key, label]) => <strong key={key}>{(summary.by_branch[key] ?? 0)}<small>{label.replace(" — ", " ")}</small></strong>)}
      </div>
      <div className="insight-group"><span>Top categories</span>
        {CATEGORY_ENTRIES.slice(0, 4).map(([key, label]) => <strong key={key}>{(summary.by_category[key] ?? 0)}<small>{label}</small></strong>)}
      </div>
    </section>}
  </main>;
}
