# TrackFlow Backoffice

Internal operations UI. Sign in or register at `/login` and `/register`; authenticated sessions can manage a profile at `/profile` and use the centralized incident manager at `/incidents`. Staff can log incidents from the browser, search and filter the shared register, update lifecycle status, and view aggregate metrics. Historical customer incidents are seeded from `data/raw/incidents-trackflow.csv`; browser entry is the ongoing workflow. The legacy CSV analyzer endpoints remain for API compatibility, but are not part of the interface.

## Run locally

Install dependencies with `npm install` in this directory. Start the API from `services/api` with `uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000`, then start this UI with `npm run dev -- --hostname 127.0.0.1 --port 3001`.

Next.js rewrites `/auth/...`, `/profiles/...`, `/users/...`, and `/api/incidents/...` to FastAPI at port 8000 by default. Access tokens are stored in localStorage and sent as Bearer tokens for protected requests. Set `TRACKFLOW_API_URL` to the API base URL when running against another environment. Incident records are stored in `services/api/data/incidents.json` using TinyDB for this local workspace.

Password recovery is available at `/forgot-password` and `/reset-password`; signed-in users can change their password at `/account/change-password`. Configure the API's `RESEND_API_KEY`, optional `RESEND_FROM_EMAIL`, and `FRONTEND_BASE_URL` environment variables to deliver reset links. Links expire after 30 minutes and are single-use. The forgot-password screen always displays a generic confirmation regardless of account existence.
