#!/usr/bin/env python3
"""
TrackFlow — Incident Report Analyzer
=====================================
Validates and analyzes a CSV file of customer incidents.
Sensitive data (customer_email) is never printed or exported.

Usage:
    python analyze.py <path-to-csv>

Output:
    Console report with totals, invalid breakdown, categories, status,
    countries, and satisfaction index.
    Optionally exports metric summary to CSV.
"""

import csv
import sys
import os
from pathlib import Path

# Keep the rules and report metrics identical across CLI and API consumers.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared.incident_validation import (
    CATEGORY_ORDER,
    COUNTRY_ORDER,
    ERROR_ORDER,
    SATISFACTION_LABELS,
    STATUS_ORDER,
    analyze_csv_file,
    report_metrics,
)

# ── Export to CSV ──────────────────────────────────────────────────
def export_to_csv(metrics, source_file):
    """Export analysis metrics to a CSV file."""
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "process")
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(source_file))[0]
    out_path = os.path.join(out_dir, f"{base}_analysis.csv")

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        for key, value in metrics.items():
            writer.writerow([key, value])

    print("  ✅ Analysis CSV exported successfully.")
    return out_path


# ── Main analysis routine ──────────────────────────────────────────
def analyze(filepath):
    """Read, validate, and analyze the CSV file."""
    report = analyze_csv_file(filepath)
    valid_count = report["validRecords"]

    # ── Print report ─────────────────────────────────────────────
    filename = os.path.basename(filepath)
    bar = "=" * 60

    print()
    print(bar)
    print(f"  TRACKFLOW — INCIDENT REPORT ANALYSIS")
    print(f"  Source file: {filename}")
    print(bar)
    print()
    print(f"TOTAL RECORDS IN FILE .......... {report['totalRecords']}")
    print(f"  ├─ Valid records ................ {valid_count}")
    print(f"  └─ Invalid / incomplete .......... {report['invalidRecords']}")
    print()

    # Invalid breakdown
    print("INVALID RECORDS BREAKDOWN")
    for err_type in ERROR_ORDER:
        count = report["invalidBreakdown"].get(err_type, 0)
        if count > 0:
            print(f"  ├─ {err_type} ....... {count}")
    # Only show the last one with a different connector
    # (already handled if we track which was last)
    print()

    # Category breakdown
    print("BREAKDOWN BY CATEGORY (valid records)")
    for i, cat in enumerate(CATEGORY_ORDER):
        count = report["categoryBreakdown"].get(cat, 0)
        pct = (count / valid_count * 100) if valid_count else 0
        prefix = "  └─" if i == len(CATEGORY_ORDER) - 1 else "  ├─"
        print(f" {prefix} {cat:.<25} {count:>3}  ({pct:.1f}%)")
    print()

    # Status breakdown
    print("BREAKDOWN BY STATUS (valid records)")
    for i, st in enumerate(STATUS_ORDER):
        count = report["statusBreakdown"].get(st, 0)
        pct = (count / valid_count * 100) if valid_count else 0
        prefix = "  └─" if i == len(STATUS_ORDER) - 1 else "  ├─"
        print(f" {prefix} {st:.<22} {count:>3}  ({pct:.1f}%)")
    print()

    # Country breakdown
    print("BREAKDOWN BY COUNTRY (valid records) — recommended, not required")
    for i, co in enumerate(COUNTRY_ORDER):
        count = report["countryBreakdown"].get(co, 0)
        pct = (count / valid_count * 100) if valid_count else 0
        prefix = "  └─" if i == len(COUNTRY_ORDER) - 1 else "  ├─"
        print(f" {prefix} {co:.<25} {count:>3}  ({pct:.1f}%)")
    print()

    # Satisfaction index
    print("SATISFACTION INDEX (closed incidents)")
    satisfaction = report["satisfaction"]
    print(f"  Scored incidents: {satisfaction['scoredIncidents']} of {satisfaction['totalClosed']}")
    print(f"  Average score: {satisfaction['averageScore']:.2f} / 5.00")
    for score in range(1, 6):
        count = satisfaction["distribution"].get(str(score), 0)
        label = SATISFACTION_LABELS[score]
        prefix = "  └─" if score == 5 else "  ├─"
        print(f" {prefix} Score {score} ({label}) ... {count}")
    print()
    print(bar)

    # ── Build metrics dict for CSV export ────────────────────────
    metrics = report_metrics(report)

    # ── Ask user for export ──────────────────────────────────────
    try:
        answer = input("Export results to CSV? [y / n]: ").strip().lower()
    except EOFError:
        print("\nNo interactive input is available; skipping CSV export.")
        return
    print(bar)
    if answer == "y" or answer == "yes":
        export_to_csv(metrics, filepath)
    else:
        print("  Skipped CSV export.")

    print()


# ── Entry point ────────────────────────────────────────────────────
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python analyze.py <path-to-csv>")
        sys.exit(1)

    filepath = sys.argv[1]
    if not os.path.isfile(filepath):
        print("Error: input file not found. Check the path and try again.", file=sys.stderr)
        sys.exit(1)

    try:
        analyze(filepath)
    except FileNotFoundError:
        print("Error: input file could not be opened. Check the path and try again.", file=sys.stderr)
        sys.exit(1)
    except PermissionError:
        print("Error: permission denied while reading or exporting data.", file=sys.stderr)
        sys.exit(1)
    except (UnicodeDecodeError, csv.Error):
        print("Error: the CSV is unreadable. Check that it is valid UTF-8 CSV and try again.", file=sys.stderr)
        sys.exit(1)
    except OSError:
        print("Error: a file operation failed. Check available storage and permissions.", file=sys.stderr)
        sys.exit(1)