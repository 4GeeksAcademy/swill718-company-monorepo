#!/usr/bin/env python3
"""Load historical TrackFlow CSV incidents into the API's operational store.

Usage: python scripts/seed_incidents.py [path/to/incidents.csv]
The import is idempotent and labels every imported record as customer-origin.
Records that fail validation or cannot be mapped are discarded and reported
to stderr.
"""

import argparse
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
API_ROOT = ROOT / "services" / "api"
for path in (str(ROOT), str(API_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from shared.incident_validation import validate_record as shared_validate_record  # noqa: E402
from packages.shared.incidents import IncidentInput  # noqa: E402
from database import seed_incidents  # noqa: E402

DEFAULT_CSV = ROOT / "data" / "raw" / "incidents-trackflow.csv"
STATUS_MAP = {"OPEN": "open", "CLOSED": "resolved", "DISCARDED": "discarded"}
CATEGORY_MAP = {
    "LOST_PARCEL": "lost_parcel",
    "DELAYED_DELIVERY": "carrier_issue",
    "WRONG_ADDRESS": "delivery_failure",
    "RETURN_REQUEST": "returns_issue",
    "DAMAGE": "carrier_issue",
}
BRANCH_MAP = {"US": "la_office", "ES": "zaragoza_office"}


def _convert(row: dict[str, str], index: int) -> dict[str, Any] | None:
    country = row.get("country", "").strip().upper()
    description = row.get("description", "").strip()
    category_key = row.get("category", "").strip().upper()
    identifier = row.get("incident_id", "").strip()
    csv_status = row.get("status", "").strip().upper()

    # ── Shared validation (same rules as the analyzer) ──────────────
    shared_errors = shared_validate_record(row)
    if shared_errors:
        reasons = "; ".join(shared_errors)
        print(f"Skipping row {index} ({identifier or 'no-id'}): shared validation failed — {reasons}", file=sys.stderr)
        return None

    # Derive title as first 120 chars of description per BRIEFING
    title = description[:120].strip()

    # ── Domain mapping ───────────────────────────────────────────────
    branch = BRANCH_MAP.get(country)
    category = CATEGORY_MAP.get(category_key)
    status = STATUS_MAP.get(csv_status)

    errors: list[str] = []
    if not branch:
        errors.append(f"unknown country '{country}'")
    if not category:
        errors.append(f"unknown category '{category_key}'")
    if not status:
        errors.append(f"unknown status '{csv_status}'")
    if not identifier:
        errors.append("missing incident_id")
    if errors:
        print(f"Skipping row {index}: {'; '.join(errors)}", file=sys.stderr)
        return None

    created = row.get("date", "").strip()
    try:
        created_at = datetime.fromisoformat(created.replace("Z", "+00:00"))
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
    except ValueError:
        created_at = datetime.now(timezone.utc)

    raw_email = row.get("customer_email", "").strip()
    data = {
        "title": title,
        "description": description,
        "origin": "customer",
        "reporter": "Historical customer report",
        "branch": branch,
        "category": category,
        "customer_email": raw_email or None,
        "tracking_number": row.get("tracking_number", "").strip() or None,
    }

    try:
        validated = IncidentInput.model_validate(data).model_dump()
    except Exception as exc:
        print(f"Skipping row {index} ({identifier}): validation error — {exc}", file=sys.stderr)
        return None

    return {
        **validated,
        "status": status,
        "created_at": created_at.isoformat(),
        "updated_at": created_at.isoformat(),
        "source": "historical_csv",
        "historical_id": identifier,
    }


def seed_csv(path: Path = DEFAULT_CSV) -> int:
    if not path.is_file():
        raise FileNotFoundError(f"CSV not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        required = {"incident_id", "date", "country", "tracking_number", "category", "description", "status"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError("CSV is missing required incident columns.")
        records: list[dict[str, Any]] = []
        for index, row in enumerate(reader, start=1):
            converted = _convert(row, index)
            if converted is not None:
                records.append(converted)
    return seed_incidents(records)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", nargs="?", type=Path, default=DEFAULT_CSV)
    args = parser.parse_args()
    try:
        inserted = seed_csv(args.csv_path)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Seeded {inserted} historical incident(s). Existing records were left unchanged.")


if __name__ == "__main__":
    main()
