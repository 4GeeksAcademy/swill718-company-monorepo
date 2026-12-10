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
from collections import Counter


# ── Configuration ──────────────────────────────────────────────────
VALID_COUNTRIES = {"US", "ES"}

CARRIERS_BY_COUNTRY = {
    "US": {"UPS", "FEDEX", "DHL_US"},
    "ES": {"MRW", "SEUR", "DHL_ES", "LOCAL_ES"},
}

VALID_CATEGORIES = {
    "LOST_PARCEL",
    "DELAYED_DELIVERY",
    "WRONG_ADDRESS",
    "RETURN_REQUEST",
    "DAMAGE",
}

VALID_STATUSES = {"OPEN", "CLOSED", "DISCARDED"}

SATISFACTION_LABELS = {
    1: "Very dissatisfied",
    2: "Dissatisfied",
    3: "Neutral",
    4: "Satisfied",
    5: "Very satisfied",
}


# ── Validation rules ───────────────────────────────────────────────
def validate_record(rec):
    """
    Validate a single record against all rules.
    Returns a list of rule names that were triggered (empty = valid).
    """
    errors = []
    country = rec.get("country", "").strip()
    carrier = rec.get("carrier", "").strip()
    tracking = rec.get("tracking_number", "").strip()
    category = rec.get("category", "").strip()
    description = rec.get("description", "").strip()
    email = rec.get("customer_email", "").strip()
    status = rec.get("status", "").strip()
    score_raw = rec.get("satisfaction_score", "").strip()

    # 1. Invalid tracking number
    if not tracking or len(tracking) < 8:
        errors.append("Invalid tracking number")

    # 2. Carrier/country mismatch
    if country not in VALID_COUNTRIES:
        errors.append("Carrier/country mismatch")
    elif not carrier or carrier not in CARRIERS_BY_COUNTRY.get(country, set()):
        errors.append("Carrier/country mismatch")

    # 3. If country is missing/invalid and not caught above
    if not country or country not in VALID_COUNTRIES:
        if "Carrier/country mismatch" not in errors:
            errors.append("Carrier/country mismatch")

    # 4. Invalid or missing category
    if not category or category not in VALID_CATEGORIES:
        errors.append("Invalid or missing category")

    # 5. Empty or short description
    if not description or len(description) < 5:
        errors.append("Empty description")

    # 6. Invalid or missing email
    if not email or "@" not in email:
        errors.append("Invalid or missing email")

    # 7. CLOSED with no satisfaction_score
    score = None
    if score_raw:
        try:
            score = int(score_raw)
        except ValueError:
            score = None

    if status == "CLOSED" and score is None:
        errors.append("Closed incident, no score")

    # 8. satisfaction_score out of range
    if score is not None and (score < 1 or score > 5):
        errors.append("Satisfaction score out of range")

    return errors


# ── Analyze CSV and return structured report ──────────────────────
def analyze_csv(filepath):
    """
    Read and analyze a CSV file.
    Returns a dict with all analysis results (no sensitive data).
    """
    records = []
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(row)

    total = len(records)

    # Validate
    valid_records = []
    invalid_recs = []
    error_counter = Counter()

    for rec in records:
        errors = validate_record(rec)
        if errors:
            invalid_recs.append(rec)
            for err in errors:
                error_counter[err] += 1
        else:
            valid_records.append(rec)

    valid_count = len(valid_records)
    invalid_count = len(invalid_recs)

    # Category breakdown
    category_counter = Counter(r["category"] for r in valid_records)

    # Status breakdown
    status_counter = Counter(r["status"] for r in valid_records)

    # Country breakdown
    country_counter = Counter(r["country"] for r in valid_records)

    # Satisfaction index
    closed_records = [r for r in valid_records if r["status"] == "CLOSED"]
    scores = []
    for r in closed_records:
        s = r.get("satisfaction_score", "").strip()
        if s:
            try:
                scores.append(int(s))
            except ValueError:
                pass

    scored_count = len(scores)
    total_closed = len(closed_records)
    avg_score = round(sum(scores) / scored_count, 2) if scored_count else 0.0
    score_distribution = Counter(scores)

    # Error type display mapping
    error_type_map = {
        "Invalid tracking number": "Invalid tracking number",
        "Carrier/country mismatch": "Carrier/country mismatch",
        "Invalid or missing category": "Invalid or missing category",
        "Invalid or missing email": "Invalid or missing email",
        "Empty description": "Empty description",
        "Closed incident, no score": "Closed incident, no score",
        "Satisfaction score out of range": "Satisfaction score out of range",
    }

    # Build structured report
    report = {
        "totalRecords": total,
        "validRecords": valid_count,
        "invalidRecords": invalid_count,
        "invalidBreakdown": {},
        "categoryBreakdown": {},
        "statusBreakdown": {},
        "countryBreakdown": {},
        "satisfaction": {
            "scoredIncidents": scored_count,
            "totalClosed": total_closed,
            "averageScore": avg_score,
            "distribution": {},
        },
    }

    error_order = [
        "Invalid tracking number",
        "Carrier/country mismatch",
        "Invalid or missing category",
        "Invalid or missing email",
        "Empty description",
        "Closed incident, no score",
        "Satisfaction score out of range",
    ]
    for err_type in error_order:
        count = error_counter.get(err_type, 0)
        if count > 0:
            report["invalidBreakdown"][err_type] = count

    cat_order = ["LOST_PARCEL", "DELAYED_DELIVERY", "WRONG_ADDRESS", "RETURN_REQUEST", "DAMAGE"]
    for cat in cat_order:
        count = category_counter.get(cat, 0)
        if count > 0 or valid_count == 0:
            report["categoryBreakdown"][cat] = count

    status_order = ["OPEN", "CLOSED", "DISCARDED"]
    for st in status_order:
        report["statusBreakdown"][st] = status_counter.get(st, 0)

    country_order = ["US", "ES"]
    for co in country_order:
        report["countryBreakdown"][co] = country_counter.get(co, 0)

    for score in range(1, 6):
        report["satisfaction"]["distribution"][str(score)] = score_distribution.get(score, 0)

    return report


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
    error_order = [
        "Invalid tracking number",
        "Carrier/country mismatch",
        "Invalid or missing category",
        "Invalid or missing email",
        "Empty description",
        "Closed incident, no score",
        "Satisfaction score out of range",
    ]
    for i, err_type in enumerate(error_order):
        count = report["invalidBreakdown"].get(err_type, 0)
        if count > 0:
            prefix = "  └─" if i == len([e for e in error_order if report["invalidBreakdown"].get(e, 0) > 0]) - 1 else "  ├─"
            print(f" {prefix} {err_type} ....... {count}")
    print()

    print("BREAKDOWN BY CATEGORY (valid records)")
    cat_order = ["LOST_PARCEL", "DELAYED_DELIVERY", "WRONG_ADDRESS", "RETURN_REQUEST", "DAMAGE"]
    for i, cat in enumerate(cat_order):
        count = report["categoryBreakdown"].get(cat, 0)
        pct = (count / report["validRecords"] * 100) if report["validRecords"] else 0
        prefix = "  └─" if i == len(cat_order) - 1 else "  ├─"
        print(f" {prefix} {cat:.<25} {count:>3}  ({pct:.1f}%)")
    print()

    print("BREAKDOWN BY STATUS (valid records)")
    status_order = ["OPEN", "CLOSED", "DISCARDED"]
    for i, st in enumerate(status_order):
        count = report["statusBreakdown"].get(st, 0)
        pct = (count / report["validRecords"] * 100) if report["validRecords"] else 0
        prefix = "  └─" if i == len(status_order) - 1 else "  ├─"
        print(f" {prefix} {st:.<22} {count:>3}  ({pct:.1f}%)")
    print()

    print("BREAKDOWN BY COUNTRY (valid records) — recommended, not required")
    country_order = ["US", "ES"]
    for i, co in enumerate(country_order):
        count = report["countryBreakdown"].get(co, 0)
        pct = (count / report["validRecords"] * 100) if report["validRecords"] else 0
        prefix = "  └─" if i == len(country_order) - 1 else "  ├─"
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
        print(f"  ✅ Exported to: {export_path}")

    return answer


# ── Export to CSV ──────────────────────────────────────────────────
def export_to_csv(report, source_path):
    """Export analysis metrics to a CSV file."""
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "process")
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(source_path))[0]
    out_path = os.path.join(out_dir, f"{base}_analysis.csv")

    metrics = {
        "total_records": report["totalRecords"],
        "valid_records": report["validRecords"],
        "invalid_records": report["invalidRecords"],
    }
    error_order = [
        "Invalid tracking number",
        "Carrier/country mismatch",
        "Invalid or missing category",
        "Invalid or missing email",
        "Empty description",
        "Closed incident, no score",
        "Satisfaction score out of range",
    ]
    for err_type in error_order:
        count = report["invalidBreakdown"].get(err_type, 0)
        if count > 0:
            key = err_type.lower().replace(" ", "_").replace("/", "_")
            metrics[key] = count
    cat_order = ["LOST_PARCEL", "DELAYED_DELIVERY", "WRONG_ADDRESS", "RETURN_REQUEST", "DAMAGE"]
    for cat in cat_order:
        metrics[f"category_{cat}"] = report["categoryBreakdown"].get(cat, 0)
    status_order = ["OPEN", "CLOSED", "DISCARDED"]
    for st in status_order:
        metrics[f"status_{st}"] = report["statusBreakdown"].get(st, 0)
    country_order = ["US", "ES"]
    for co in country_order:
        metrics[f"country_{co}"] = report["countryBreakdown"].get(co, 0)
    sat = report["satisfaction"]
    metrics["closed_scored"] = sat["scoredIncidents"]
    metrics["closed_total"] = sat["totalClosed"]
    metrics["average_satisfaction"] = sat["averageScore"]
    for score in range(1, 6):
        metrics[f"satisfaction_{score}"] = sat["distribution"].get(str(score), 0)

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
        print(f"Error: file not found — {filepath}")
        sys.exit(1)

    report = analyze_csv(filepath)

    if json_mode:
        print(json.dumps(report, indent=2))
    else:
        print_report(report, os.path.basename(filepath))
        answer = input("Export results to CSV? [y / n]: ").strip().lower()
        print("=" * 60)
        if answer in ("y", "yes"):
            export_to_csv(report, filepath)
        else:
            print("  Skipped CSV export.")
        print()