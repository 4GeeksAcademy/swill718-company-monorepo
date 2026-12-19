"""Incident analysis upload and CSV export endpoints."""

import csv
import io
import sys
from typing import Any
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

# The shared domain module is stored at the monorepo root and is not an API
# package dependency. Add the checkout root for direct route imports and runs.
REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from shared.incident_validation import build_analysis_report, report_metrics

router = APIRouter(prefix="/api/incidents", tags=["incidents"])
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
REQUIRED_COLUMNS = {
    "country",
    "carrier",
    "tracking_number",
    "category",
    "description",
    "customer_email",
    "status",
    "satisfaction_score",
}


async def _read_records(file: UploadFile) -> list[dict[str, str | None]]:
    """Validate and parse the uploaded CSV without persisting it to disk."""
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted.")

    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="CSV file exceeds the 10 MB limit.")

    try:
        text = content.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text, newline=""))
        if not reader.fieldnames:
            raise ValueError("CSV must include a header row.")
        if not REQUIRED_COLUMNS.issubset(reader.fieldnames):
            raise ValueError("CSV is missing one or more required incident columns.")
        return list(reader)
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="The CSV file must use UTF-8 encoding.") from exc
    except (csv.Error, ValueError) as exc:
        raise HTTPException(status_code=400, detail="The CSV file is invalid. Check its header and formatting.") from exc
    finally:
        await file.close()


def _report(records: list[dict[str, str | None]]) -> dict[str, Any]:
    """Build a report using shared domain validation and metrics."""
    return build_analysis_report(records)


@router.post("/analyze")
async def analyze_incidents(file: UploadFile = File(...)) -> dict[str, Any]:
    """Analyze an uploaded incident CSV and return aggregate metrics only."""
    records = await _read_records(file)
    return _report(records)


@router.post("/analyze/export", responses={200: {"content": {"text/csv": {}}}})
async def export_incident_analysis(file: UploadFile = File(...)) -> StreamingResponse:
    """Analyze an uploaded incident CSV and return a metrics-only CSV download."""
    records = await _read_records(file)
    metrics = report_metrics(_report(records))

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["metric", "value"])
    writer.writerows(metrics.items())
    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="incident_analysis.csv"'},
    )
