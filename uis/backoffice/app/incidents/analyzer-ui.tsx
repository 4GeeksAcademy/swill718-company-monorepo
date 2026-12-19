"use client";

import { useCallback, useState } from "react";
import { Icon } from "@/components/ui";
import { apiRequest, authorizedFetch } from "@/services/auth";
import { messageOf } from "@/components/ui";

// ── Types matching the Python analyzer JSON output ────────────────
interface AnalysisReport {
  totalRecords: number;
  validRecords: number;
  invalidRecords: number;
  invalidBreakdown: Record<string, number>;
  categoryBreakdown: Record<string, number>;
  statusBreakdown: Record<string, number>;
  countryBreakdown: Record<string, number>;
  satisfaction: {
    scoredIncidents: number;
    totalClosed: number;
    averageScore: number;
    distribution: Record<string, number>;
  };
}

const SATISFACTION_LABELS: Record<number, string> = {
  1: "Very dissatisfied",
  2: "Dissatisfied",
  3: "Neutral",
  4: "Satisfied",
  5: "Very satisfied",
};

const CATEGORY_ORDER = [
  "LOST_PARCEL",
  "DELAYED_DELIVERY",
  "WRONG_ADDRESS",
  "RETURN_REQUEST",
  "DAMAGE",
] as const;

const STATUS_ORDER = ["OPEN", "CLOSED", "DISCARDED"] as const;

const COUNTRY_ORDER = ["US", "ES"] as const;

const ERROR_ORDER = [
  "Invalid tracking number",
  "Carrier/country mismatch",
  "Invalid or missing category",
  "Invalid or missing email",
  "Empty description",
  "Closed incident, no score",
  "Satisfaction score out of range",
] as const;

// ── Formatting helpers ────────────────────────────────────────────
function pct(part: number, total: number): string {
  if (!total) return "0.0";
  return ((part / total) * 100).toFixed(1);
}

// ── Sub-components ────────────────────────────────────────────────
function MetricCard({
  label,
  value,
  tone,
}: {
  label: string;
  value: string | number;
  tone: "mint" | "blue" | "lilac" | "gold" | "rose";
}) {
  const tones = { mint: "#14b8a6", blue: "#3b82f6", lilac: "#a78bfa", gold: "#f59e0b", rose: "#f43f5e" };
  return (
    <div className="metric" style={{ borderLeft: `3px solid ${tones[tone]}` }}>
      <span className="metric-label">{label}</span>
      <strong style={{ fontSize: "1.5rem" }}>{value}</strong>
    </div>
  );
}

function BreakdownTable({
  title,
  data,
  order,
  total,
}: {
  title: string;
  data: Record<string, number>;
  order: readonly string[];
  total: number;
}) {
  return (
    <div className="breakdown-section">
      <h3>{title}</h3>
      <table className="breakdown-table">
        <thead>
          <tr>
            <th>Item</th>
            <th className="num">Count</th>
            <th className="num">%</th>
          </tr>
        </thead>
        <tbody>
          {order.map((key) => {
            const count = data[key] ?? 0;
            return (
              <tr key={key}>
                <td>{key.replace(/_/g, " ")}</td>
                <td className="num">{count}</td>
                <td className="num">{pct(count, total)}%</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function SatisfactionBar({ score, count, max }: { score: number; count: number; max: number }) {
  const width = max > 0 ? (count / max) * 100 : 0;
  const colors = ["#f43f5e", "#fb923c", "#facc15", "#22c55e", "#14b8a6"];
  return (
    <div className="sat-bar-row">
      <span className="sat-label">
        <strong>{score}</strong> — {SATISFACTION_LABELS[score]}
      </span>
      <div className="sat-bar-track">
        <div
          className="sat-bar-fill"
          style={{ width: `${width}%`, backgroundColor: colors[score - 1] }}
        />
      </div>
      <span className="sat-count">{count}</span>
    </div>
  );
}

// ── Loading / Error / Empty states ──────────────────────────────
function EmptyState({ onSelect }: { onSelect: () => void }) {
  return (
    <div className="empty-state">
      <Icon name="inbox" size={48} />
      <h2>No analysis yet</h2>
      <p>Upload a CSV file of customer incidents to generate a report.</p>
      <p className="caption">
        The file must follow the TrackFlow incident schema.
        Customer email addresses will never be displayed.
      </p>
      <button className="button primary" onClick={onSelect}>
        <Icon name="plus" size={19} /> Select CSV file
      </button>
    </div>
  );
}

function LoadingState() {
  return (
    <div className="loading-state" role="status">
      <div className="spinner" />
      <p>Analyzing incidents…</p>
      <p className="caption">This usually takes a few seconds.</p>
    </div>
  );
}

function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="error-state" role="alert">
      <Icon name="close" size={48} />
      <h2>Analysis failed</h2>
      <p>{message}</p>
      <button className="button primary" onClick={onRetry}>
        Try again
      </button>
    </div>
  );
}

// ── Main component ────────────────────────────────────────────────
export function IncidentAnalyzer() {
  const [report, setReport] = useState<AnalysisReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [exportMessage, setExportMessage] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [fileName, setFileName] = useState<string | null>(null);
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);

  const handleFile = useCallback(async (file: File) => {
    setLoading(true);
    setError(null);
    setFileName(file.name);
    setUploadedFile(file);

    try {
      const formData = new FormData();
      formData.append("file", file);
      const response = await apiRequest<AnalysisReport>("/api/incidents/analyze", {
        method: "POST",
        body: formData,
      });
      setReport(response);
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setLoading(false);
    }
  }, []);

  const handleFileSelect = useCallback(() => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = ".csv";
    input.addEventListener("change", () => {
      const file = input.files?.[0];
      if (file) handleFile(file);
    });
    input.click();
  }, [handleFile]);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      const file = e.dataTransfer.files[0];
      if (file && file.name.endsWith(".csv")) {
        handleFile(file);
      } else {
        setError("Please drop a CSV file.");
      }
    },
    [handleFile],
  );

  const handleExportCSV = useCallback(async () => {
    if (!uploadedFile) return;
    
    setExporting(true);
    setExportMessage("");
    try {
      const formData = new FormData();
      formData.append("file", uploadedFile);
      const response = await authorizedFetch("/api/incidents/analyze/export", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        if (response.status === 401) throw new Error("Your session may have expired. Please sign in again.");
        if (response.status === 403) throw new Error("You do not have permission to export this report.");
        if (response.status === 413) throw new Error("This file is too large. Choose a smaller file and try again.");
        throw new Error("We could not export the report. Please try again or contact support.");
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `incident_analysis_${new Date().toISOString().split("T")[0]}.csv`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.setTimeout(() => window.URL.revokeObjectURL(url), 0);
      setExportMessage("Your report is ready to download.");
    } catch (err) {
      setExportMessage(err instanceof Error && !/\b(traceback|exception|stack|json|syntaxerror|typeerror|referenceerror| at [\w./:-]+:\d+)\b/i.test(err.message)
        ? err.message : "We could not export the report. Please try again or contact support.");
    } finally {
      setExporting(false);
    }
  }, [uploadedFile]);

  // ── Layout ──────────────────────────────────────────────────────
  return (
    <div className="incident-analyzer">
      {/* Header */}
      <div className="page-heading">
        <div>
          <div className="eyebrow">
            <Icon name="notes" size={16} /> OPERATIONS — INCIDENT ANALYSIS
          </div>
          <h1>Incident Report Analyzer</h1>
          <p>
            Upload a CSV of customer incidents to validate records, detect
            issues, and measure satisfaction. No email addresses are ever
            displayed.
          </p>
        </div>
        <button className="button primary" onClick={handleFileSelect} disabled={loading}>
          <Icon name="plus" size={19} />
          {loading ? "Analyzing…" : "Upload CSV"}
        </button>
      </div>

      {/* Drop zone when no report loaded */}
      {!report && !loading && !error && (
        <div
          className="drop-zone"
          onDragOver={(e) => e.preventDefault()}
          onDrop={handleDrop}
        >
          <EmptyState onSelect={handleFileSelect} />
        </div>
      )}

      {/* Loading spinner */}
      {loading && <LoadingState />}

      {/* Error state */}
      {error && <ErrorState message={error} onRetry={handleFileSelect} />}

      {/* Analysis report */}
      {report && !loading && (
        <div className="report-container">
          <div className="report-header">
            <span className="source-badge">
              Source: {fileName ?? "incidents-trackflow.csv"}
            </span>
            <div className="report-actions">
              <button 
                className="button secondary" 
                onClick={handleExportCSV} 
                disabled={exporting || !uploadedFile}
              >
                <Icon name="download" size={16} /> 
                {exporting ? "Exporting…" : "Export CSV"}
              </button>
              {exportMessage && <span role="status" className="feedback">{exportMessage}</span>}
              <button className="button secondary" onClick={() => { setReport(null); setUploadedFile(null); }}>
                <Icon name="close" size={16} /> Clear
              </button>
            </div>
          </div>

          {/* Summary metrics */}
          <div className="metrics-grid">
            <MetricCard label="Total records" value={report.totalRecords} tone="blue" />
            <MetricCard label="Valid records" value={report.validRecords} tone="mint" />
            <MetricCard label="Invalid records" value={report.invalidRecords} tone="rose" />
          </div>

          {/* Invalid breakdown */}
          <div className="breakdown-section">
            <h3>Invalid Records Breakdown</h3>
            <table className="breakdown-table">
              <thead>
                <tr>
                  <th>Rule</th>
                  <th className="num">Count</th>
                </tr>
              </thead>
              <tbody>
                {ERROR_ORDER.map((key) => {
                  const count = report.invalidBreakdown[key];
                  if (!count) return null;
                  return (
                    <tr key={key}>
                      <td>{key}</td>
                      <td className="num">{count}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {/* Two-column breakdowns */}
          <div className="report-columns">
            <BreakdownTable
              title="By Category"
              data={report.categoryBreakdown}
              order={CATEGORY_ORDER}
              total={report.validRecords}
            />
            <BreakdownTable
              title="By Status"
              data={report.statusBreakdown}
              order={STATUS_ORDER}
              total={report.validRecords}
            />
          </div>

          {/* Country breakdown */}
          <div className="report-columns">
            <BreakdownTable
              title="By Country"
              data={report.countryBreakdown}
              order={COUNTRY_ORDER}
              total={report.validRecords}
            />
          </div>

          {/* Satisfaction index */}
          <div className="breakdown-section">
            <h3>Satisfaction Index</h3>
            <p className="sat-summary">
              Scored incidents: <strong>{report.satisfaction.scoredIncidents}</strong> of{" "}
              {report.satisfaction.totalClosed} closed &middot; Average score:{" "}
              <strong>{report.satisfaction.averageScore.toFixed(2)}</strong> / 5.00
            </p>
            <div className="sat-bars">
              {[1, 2, 3, 4, 5].map((score) => {
                const count = report.satisfaction.distribution[String(score)] ?? 0;
                const maxCount = Math.max(
                  ...Object.values(report.satisfaction.distribution).map(Number),
                  1,
                );
                return (
                  <SatisfactionBar
                    key={score}
                    score={score}
                    count={count}
                    max={maxCount}
                  />
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
