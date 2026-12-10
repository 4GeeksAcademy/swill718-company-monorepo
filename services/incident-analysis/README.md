# TrackFlow — Incident Report Analyzer

Internal analysis utility for the CX (Customer Experience) team.
Validates and analyzes CSV exports from the legacy helpdesk system.

## Security

The `customer_email` field contains PII (personally identifiable information).
**This file cannot be sent to external AI tools.** The analyzer never prints,
logs, or exports individual email addresses in any output format.

## Usage (CLI)

```bash
# Console report with interactive CSV export prompt
python analyze.py incidents.csv

# JSON output (for platform/API integration)
python analyze.py incidents.csv --json
```

## Output

- **Console**: Formatted tables showing totals, invalid records, breakdowns
  by category/status/country, and satisfaction scores.
- **CSV export** (optional): One row per metric — suitable for client reports.
- **JSON** (with `--json` flag): Structured data for the platform frontend.

## Integration

The Next.js API route at `POST /incidents/analyze` accepts a CSV file upload,
invokes this script with `--json`, and returns the structured report to the UI.

## File Locations

| Role | Path |
|------|------|
| Test data (100 records) | `data/raw/incidents-trackflow.csv` |
| Analysis output (CSV export) | `data/process/incidents-trackflow_analysis.csv` |
| Analysis script | `services/incident-analysis/analyze.py` |
| CLI entry point | `scripts/analyze.py` |
| Frontend UI | `uis/talent-pipeline-tracker/app/incidents/` |
| API route | `uis/talent-pipeline-tracker/app/incidents/analyze/route.ts` |
| Shared types | `packages/shared/types/incident.ts` |