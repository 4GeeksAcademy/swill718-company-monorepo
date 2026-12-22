"""Structured incident registration, query, lifecycle and summary endpoints."""

from collections import Counter
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from auth_security import get_current_user
from database import create_incident, get_incident, list_incidents, update_incident
from packages.shared.incidents import IncidentInput, IncidentList, IncidentRecord, IncidentStatusUpdate
from packages.shared.incidents import IncidentSummary

router = APIRouter(prefix="/api/incidents", tags=["incident management"], dependencies=[Depends(get_current_user)])

# ── Lifecycle state machine ──────────────────────────────────────────
# Valid transitions between incident statuses. Terminal states (resolved,
# discarded) have no outgoing transitions.
VALID_TRANSITIONS: dict[str, set[str]] = {
    "open": {"in_progress", "discarded"},
    "in_progress": {"resolved", "discarded"},
    "resolved": set(),
    "discarded": set(),
}


def _record(raw: dict[str, Any]) -> IncidentRecord:
    return IncidentRecord.model_validate(raw)


@router.post("", response_model=IncidentRecord, status_code=status.HTTP_201_CREATED)
def register_incident(payload: IncidentInput, user: dict[str, Any] = Depends(get_current_user)) -> IncidentRecord:
    now = datetime.now(timezone.utc).isoformat()
    data = payload.model_dump()
    data.update({"status": "open", "created_at": now, "updated_at": now, "source": "browser", "reported_by_user_id": user.get("id")})
    return _record(create_incident(data))


@router.get("", response_model=IncidentList)
def query_incidents(
    search: str = Query(default="", max_length=160),
    status_filter: str | None = Query(default=None, alias="status"),
    origin: str | None = None,
    branch: str | None = None,
    category: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> IncidentList:
    records = [_record(item) for item in list_incidents()]
    needle = search.casefold().strip()
    filtered = [
        item for item in records
        if (not needle or needle in f"{item.title} {item.description} {item.branch} {item.category} {item.tracking_number or ''}".casefold())
        and (not status_filter or item.status == status_filter)
        and (not origin or item.origin == origin)
        and (not branch or item.branch == branch)
        and (not category or item.category == category)
    ]
    filtered.sort(key=lambda item: item.created_at, reverse=True)
    total = len(filtered)
    return IncidentList(items=filtered[offset:offset + limit], total=total)


@router.get("/summary", response_model=IncidentSummary)
def incident_summary() -> IncidentSummary:
    incidents = [_record(item) for item in list_incidents()]
    statuses = Counter(item.status for item in incidents)
    return IncidentSummary(
        total=len(incidents),
        open=statuses["open"],
        in_progress=statuses["in_progress"],
        resolved=statuses["resolved"],
        discarded=statuses["discarded"],
        by_origin=dict(Counter(item.origin for item in incidents)),
        by_branch=dict(Counter(item.branch for item in incidents)),
        by_category=dict(Counter(item.category for item in incidents)),
    )


@router.patch("/{incident_id}/status", response_model=IncidentRecord)
def change_incident_status(incident_id: str, payload: IncidentStatusUpdate, user: dict[str, Any] = Depends(get_current_user)) -> IncidentRecord:
    incident = get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="We couldn't find that incident.")
    current = incident["status"]
    allowed = VALID_TRANSITIONS.get(current, set())
    if payload.status not in allowed:
        desc = ", ".join(sorted(allowed)) if allowed else "none (terminal state)"
        raise HTTPException(
            status_code=422,
            detail=f"Cannot transition from '{current}' to '{payload.status}'. Allowed targets: {desc}.",
        )
    update = {"status": payload.status, "updated_at": datetime.now(timezone.utc).isoformat(), "updated_by_user_id": user.get("id")}
    changed = update_incident(incident_id, update)
    return _record(changed)  # type: ignore[arg-type]


@router.get("/{incident_id}", response_model=IncidentRecord)
def read_incident(incident_id: str) -> IncidentRecord:
    incident = get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="We couldn't find that incident.")
    return _record(incident)
