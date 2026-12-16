#!/usr/bin/env python3
"""
TrackFlow — Incident Validation Rules (Shared Module)
=======================================================
Single source of truth for incident data validation.
Used by: CLI analyzer, API endpoints, and future integrations.

Sensitive data (customer_email) is never printed, logged, or exported by callers.
"""

from collections import Counter
import csv
from pathlib import Path
from typing import Dict, List, Mapping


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

# Error ordering (consistent across all consumers)
ERROR_ORDER = [
    "Invalid tracking number",
    "Carrier/country mismatch",
    "Invalid or missing category",
    "Invalid or missing email",
    "Empty description",
    "Closed incident, no score",
    "Satisfaction score out of range",
]

CATEGORY_ORDER = ["LOST_PARCEL", "DELAYED_DELIVERY", "WRONG_ADDRESS", "RETURN_REQUEST", "DAMAGE"]
STATUS_ORDER = ["OPEN", "CLOSED", "DISCARDED"]
COUNTRY_ORDER = ["US", "ES"]


def _field_text(record: Mapping[str, object], field: str) -> str:
    """Return a trimmed string field without trusting CSV input types."""
    value = record.get(field)
    return value.strip() if isinstance(value, str) else ""


# ── Validation rules ───────────────────────────────────────────────
def validate_record(rec: Mapping[str, object]) -> List[str]:
    """
    Validate a single record against all rules.
    Returns a list of rule names that were triggered (empty = valid).
    """
    errors = []
    country = _field_text(rec, "country")
    carrier = _field_text(rec, "carrier")
    tracking = _field_text(rec, "tracking_number")
    category = _field_text(rec, "category")
    description = _field_text(rec, "description")
    email = _field_text(rec, "customer_email")
    status = _field_text(rec, "status")
    score_raw = _field_text(rec, "satisfaction_score")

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


def build_analysis_report(records: List[Mapping[str, object]]) -> Dict:
    """
    Analyze a list of records and return structured report.
    Returns dict with all analysis metrics (no sensitive data).
    """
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
    category_counter = Counter(_field_text(r, "category") for r in valid_records)

    # Status breakdown
    status_counter = Counter(_field_text(r, "status") for r in valid_records)

    # Country breakdown
    country_counter = Counter(_field_text(r, "country") for r in valid_records)

    # Satisfaction index
    closed_records = [r for r in valid_records if _field_text(r, "status") == "CLOSED"]
    scores = []
    for r in closed_records:
        s = _field_text(r, "satisfaction_score")
        if s:
            try:
                scores.append(int(s))
            except ValueError:
                pass

    scored_count = len(scores)
    total_closed = len(closed_records)
    avg_score = round(sum(scores) / scored_count, 2) if scored_count else 0.0
    score_distribution = Counter(scores)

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

    for err_type in ERROR_ORDER:
        count = error_counter.get(err_type, 0)
        if count > 0:
            report["invalidBreakdown"][err_type] = count

    for cat in CATEGORY_ORDER:
        count = category_counter.get(cat, 0)
        if count > 0 or valid_count == 0:
            report["categoryBreakdown"][cat] = count

    for st in STATUS_ORDER:
        report["statusBreakdown"][st] = status_counter.get(st, 0)

    for co in COUNTRY_ORDER:
        report["countryBreakdown"][co] = country_counter.get(co, 0)

    for score in range(1, 6):
        report["satisfaction"]["distribution"][str(score)] = score_distribution.get(score, 0)

    return report


def analyze_csv_file(filepath: str | Path) -> Dict:
    """Read and analyze a CSV file using the shared incident rules."""
    with open(filepath, "r", encoding="utf-8-sig", newline="") as source:
        records = list(csv.DictReader(source))
    return build_analysis_report(records)


def report_metrics(report: Mapping[str, object]) -> Dict[str, object]:
    """Flatten a report into stable CSV metric rows, excluding source records."""
    metrics: Dict[str, object] = {
        "total_records": report["totalRecords"],
        "valid_records": report["validRecords"],
        "invalid_records": report["invalidRecords"],
    }

    invalid = report["invalidBreakdown"]
    categories = report["categoryBreakdown"]
    statuses = report["statusBreakdown"]
    countries = report["countryBreakdown"]
    satisfaction = report["satisfaction"]
    assert isinstance(invalid, Mapping)
    assert isinstance(categories, Mapping)
    assert isinstance(statuses, Mapping)
    assert isinstance(countries, Mapping)
    assert isinstance(satisfaction, Mapping)

    for error in ERROR_ORDER:
        count = invalid.get(error, 0)
        if count:
            metrics[error.lower().replace(" ", "_").replace("/", "_")] = count
    for category in CATEGORY_ORDER:
        metrics[f"category_{category}"] = categories.get(category, 0)
    for status in STATUS_ORDER:
        metrics[f"status_{status}"] = statuses.get(status, 0)
    for country in COUNTRY_ORDER:
        metrics[f"country_{country}"] = countries.get(country, 0)

    metrics["closed_scored"] = satisfaction["scoredIncidents"]
    metrics["closed_total"] = satisfaction["totalClosed"]
    metrics["average_satisfaction"] = satisfaction["averageScore"]
    distribution = satisfaction["distribution"]
    assert isinstance(distribution, Mapping)
    for score in range(1, 6):
        metrics[f"satisfaction_{score}"] = distribution.get(str(score), 0)

    return metrics
