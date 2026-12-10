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

    # 3. Invalid or missing country (combined with above for carrier)
    if not country or country not in VALID_COUNTRIES:
        # Only add this as a separate error if not already caught by carrier/country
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


# ── Classification of error types ──────────────────────────────────
ERROR_TYPE_MAP = {
    "Invalid tracking number": "Invalid tracking number",
    "Carrier/country mismatch": "Carrier/country mismatch",
    "Invalid or missing category": "Invalid or missing category",
    "Empty description": "Empty description",
    "Invalid or missing email": "Invalid or missing email",
    "Closed incident, no score": "Closed incident, no score",
    "Satisfaction score out of range": "Satisfaction score out of range",
}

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

    print(f"  ✅ Exported to: {out_path}")
    return out_path


# ── Main analysis routine ──────────────────────────────────────────
def analyze(filepath):
    """Read, validate, and analyze the CSV file."""
    # ── Read file ────────────────────────────────────────────────
    records = []
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(row)

    total = len(records)

    # ── Validate ─────────────────────────────────────────────────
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

    # ── Category breakdown ───────────────────────────────────────
    category_counter = Counter(r["category"] for r in valid_records)

    # ── Status breakdown ─────────────────────────────────────────
    status_counter = Counter(r["status"] for r in valid_records)

    # ── Country breakdown ────────────────────────────────────────
    country_counter = Counter(r["country"] for r in valid_records)

    # ── Satisfaction index (closed only) ─────────────────────────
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

    # ── Print report ─────────────────────────────────────────────
    filename = os.path.basename(filepath)
    bar = "=" * 60

    print()
    print(bar)
    print(f"  TRACKFLOW — INCIDENT REPORT ANALYSIS")
    print(f"  Source file: {filename}")
    print(bar)
    print()
    print(f"TOTAL RECORDS IN FILE .......... {total}")
    print(f"  ├─ Valid records ................ {valid_count}")
    print(f"  └─ Invalid / incomplete .......... {invalid_count}")
    print()

    # Invalid breakdown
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
    for err_type in error_order:
        count = error_counter.get(err_type, 0)
        if count > 0:
            print(f"  ├─ {err_type} ....... {count}")
    # Only show the last one with a different connector
    # (already handled if we track which was last)
    print()

    # Category breakdown
    print("BREAKDOWN BY CATEGORY (valid records)")
    cat_order = ["LOST_PARCEL", "DELAYED_DELIVERY", "WRONG_ADDRESS", "RETURN_REQUEST", "DAMAGE"]
    for i, cat in enumerate(cat_order):
        count = category_counter.get(cat, 0)
        pct = (count / valid_count * 100) if valid_count else 0
        prefix = "  └─" if i == len(cat_order) - 1 else "  ├─"
        print(f" {prefix} {cat:.<25} {count:>3}  ({pct:.1f}%)")
    print()

    # Status breakdown
    print("BREAKDOWN BY STATUS (valid records)")
    status_order = ["OPEN", "CLOSED", "DISCARDED"]
    for i, st in enumerate(status_order):
        count = status_counter.get(st, 0)
        pct = (count / valid_count * 100) if valid_count else 0
        prefix = "  └─" if i == len(status_order) - 1 else "  ├─"
        print(f" {prefix} {st:.<22} {count:>3}  ({pct:.1f}%)")
    print()

    # Country breakdown
    print("BREAKDOWN BY COUNTRY (valid records) — recommended, not required")
    country_order = ["US", "ES"]
    for i, co in enumerate(country_order):
        count = country_counter.get(co, 0)
        pct = (count / valid_count * 100) if valid_count else 0
        prefix = "  └─" if i == len(country_order) - 1 else "  ├─"
        print(f" {prefix} {co:.<25} {count:>3}  ({pct:.1f}%)")
    print()

    # Satisfaction index
    print("SATISFACTION INDEX (closed incidents)")
    print(f"  Scored incidents: {scored_count} of {total_closed}")
    print(f"  Average score: {avg_score:.2f} / 5.00")
    for score in range(1, 6):
        count = score_distribution.get(score, 0)
        label = SATISFACTION_LABELS[score]
        prefix = "  └─" if score == 5 else "  ├─"
        print(f" {prefix} Score {score} ({label}) ... {count}")
    print()
    print(bar)

    # ── Build metrics dict for CSV export ────────────────────────
    metrics = {
        "total_records": total,
        "valid_records": valid_count,
        "invalid_records": invalid_count,
    }
    for err_type in error_order:
        count = error_counter.get(err_type, 0)
        if count > 0:
            key = err_type.lower().replace(" ", "_").replace("/", "_")
            metrics[key] = count
    for cat in cat_order:
        metrics[f"category_{cat}"] = category_counter.get(cat, 0)
    for st in status_order:
        metrics[f"status_{st}"] = status_counter.get(st, 0)
    for co in country_order:
        metrics[f"country_{co}"] = country_counter.get(co, 0)
    metrics["closed_scored"] = scored_count
    metrics["closed_total"] = total_closed
    metrics["average_satisfaction"] = avg_score
    for score in range(1, 6):
        metrics[f"satisfaction_{score}"] = score_distribution.get(score, 0)

    # ── Ask user for export ──────────────────────────────────────
    answer = input("Export results to CSV? [y / n]: ").strip().lower()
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
        print(f"Error: file not found — {filepath}")
        sys.exit(1)

    analyze(filepath)