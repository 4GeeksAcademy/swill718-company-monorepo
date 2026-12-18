#!/usr/bin/env python3
"""
TrackFlow — Incident Report Analyzer (Service Module)
=====================================================
Dual-purpose: can run as CLI (console output) or as a Python module
returning structured data for platform integration.

Sensitive data (customer_email) is never printed, logged, or exported.
"""

import csv
import json
import sys
import os
from pathlib import Path

# Import shared validation rules
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from shared.incident_validation import (
    analyze_csv_file,
    SATISFACTION_LABELS,
    ERROR_ORDER,
    CATEGORY_ORDER,
    STATUS_ORDER,
    COUNTRY_ORDER,
    report_metrics,
)


# ── Analyze CSV and return structured report ──────────────────────
def analyze_csv(filepath):
    """
    Read and analyze a CSV file.
    Returns a dict with all analysis results (no sensitive data).
    """
    return analyze_csv_file(filepath)


# ── Console output ─────────────────────────────────────────────────
def print_report(report, filename, export_path=None):
    """Print the analysis report to console."""
    bar = "=" * 60

    print()
    print(bar)
    print(f"  TRACKFLOW — INCIDENT REPORT ANALYSIS")
    print(f"  Source file: {filename}")
    print(bar)
    print()
    print(f"TOTAL RECORDS IN FILE .......... {report['totalRecords']}")
    print(f"  ├─ Valid records ................ {report['validRecords']}")
    print(f"  └─ Invalid / incomplete .......... {report['invalidRecords']}")
    print()

    print("INVALID RECORDS BREAKDOWN")
    for i, err_type in enumerate(ERROR_ORDER):
        count = report["invalidBreakdown"].get(err_type, 0)
        if count > 0:
            prefix = "  └─" if i == len([e for e in ERROR_ORDER if report["invalidBreakdown"].get(e, 0) > 0]) - 1 else "  ├─"
            print(f" {prefix} {err_type} ....... {count}")
    print()

    print("BREAKDOWN BY CATEGORY (valid records)")
    for i, cat in enumerate(CATEGORY_ORDER):
        count = report["categoryBreakdown"].get(cat, 0)
        pct = (count / report["validRecords"] * 100) if report["validRecords"] else 0
        prefix = "  └─" if i == len(CATEGORY_ORDER) - 1 else "  ├─"
        print(f" {prefix} {cat:.<25} {count:>3}  ({pct:.1f}%)")
    print()

    print("BREAKDOWN BY STATUS (valid records)")
    for i, st in enumerate(STATUS_ORDER):
        count = report["statusBreakdown"].get(st, 0)
        pct = (count / report["validRecords"] * 100) if report["validRecords"] else 0
        prefix = "  └─" if i == len(STATUS_ORDER) - 1 else "  ├─"
        print(f" {prefix} {st:.<22} {count:>3}  ({pct:.1f}%)")
    print()

    print("BREAKDOWN BY COUNTRY (valid records) — recommended, not required")
    for i, co in enumerate(COUNTRY_ORDER):
        count = report["countryBreakdown"].get(co, 0)
        pct = (count / report["validRecords"] * 100) if report["validRecords"] else 0
        prefix = "  └─" if i == len(COUNTRY_ORDER) - 1 else "  ├─"
        print(f" {prefix} {co:.<25} {count:>3}  ({pct:.1f}%)")
    print()

    sat = report["satisfaction"]
    print("SATISFACTION INDEX (closed incidents)")
    print(f"  Scored incidents: {sat['scoredIncidents']} of {sat['totalClosed']}")
    print(f"  Average score: {sat['averageScore']:.2f} / 5.00")
    for score in range(1, 6):
        count = sat["distribution"].get(str(score), 0)
        label = SATISFACTION_LABELS[score]
        prefix = "  └─" if score == 5 else "  ├─"
        print(f" {prefix} Score {score} ({label}) ... {count}")
    print()
    print(bar)

    if export_path:
        print("  ✅ Analysis CSV exported successfully.")

    return report


# ── Export to CSV ──────────────────────────────────────────────────
def export_to_csv(report, source_path):
    """Export analysis metrics to a CSV file."""
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "process")
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(source_path))[0]
    out_path = os.path.join(out_dir, f"{base}_analysis.csv")

    metrics = report_metrics(report)

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        for key, value in metrics.items():
            writer.writerow([key, value])

    return out_path


# ── CLI entry point ────────────────────────────────────────────────
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python analyze.py <path-to-csv> [--json]")
        sys.exit(1)

    filepath = sys.argv[1]
    json_mode = "--json" in sys.argv

    if not os.path.isfile(filepath):
        print("Error: input file not found. Check the path and try again.", file=sys.stderr)
        sys.exit(1)

    try:
        report = analyze_csv(filepath)
    except FileNotFoundError:
        print("Error: input file could not be opened. Check the path and try again.", file=sys.stderr)
        sys.exit(1)
    except PermissionError:
        print("Error: permission denied while reading the input file.", file=sys.stderr)
        sys.exit(1)
    except (UnicodeDecodeError, csv.Error):
        print("Error: the CSV is unreadable. Check that it is valid UTF-8 CSV and try again.", file=sys.stderr)
        sys.exit(1)
    except OSError:
        print("Error: a file operation failed. Check permissions and available storage.", file=sys.stderr)
        sys.exit(1)

    if json_mode:
        print(json.dumps(report, indent=2))
    else:
        print_report(report, os.path.basename(filepath))
        try:
            answer = input("Export results to CSV? [y / n]: ").strip().lower()
        except EOFError:
            print("\nNo interactive input is available; skipping CSV export.")
            sys.exit(0)
        print("=" * 60)
        if answer in ("y", "yes"):
            try:
                export_to_csv(report, filepath)
                print("  ✅ Analysis CSV exported successfully.")
            except PermissionError:
                print("Error: permission denied while exporting the analysis.", file=sys.stderr)
                sys.exit(1)
            except OSError:
                print("Error: could not export the analysis. Check permissions and available storage.", file=sys.stderr)
                sys.exit(1)
        else:
            print("  Skipped CSV export.")
