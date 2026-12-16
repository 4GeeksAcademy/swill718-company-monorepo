# TrackFlow Backoffice

Internal operations UI. The incident analyzer at `/incidents` uploads CSV files to the FastAPI incident endpoints, displays aggregate validation metrics, and downloads a metrics-only CSV. Uploaded incident records are processed in memory by the API; customer emails are not displayed or included in exports.

## Run locally

Install dependencies with `npm install` in this directory. Start the API from `services/api` with `uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000`, then start this UI with `npm run dev -- --hostname 127.0.0.1 --port 3001`.

Next.js rewrites `/api/incidents/...` to FastAPI at port 8000 by default. Set `TRACKFLOW_API_URL` to the API base URL when running against another environment.
