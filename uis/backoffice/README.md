# TrackFlow Backoffice

Internal operations UI. Sign in or register at `/login` and `/register`; authenticated sessions can manage a profile at `/profile` and use the incident analyzer at `/incidents`. The analyzer uploads CSV files to the FastAPI incident endpoints, displays aggregate validation metrics, and downloads a metrics-only CSV. Uploaded incident records are processed in memory by the API; customer emails are not displayed or included in exports.

## Run locally

Install dependencies with `npm install` in this directory. Start the API from `services/api` with `uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000`, then start this UI with `npm run dev -- --hostname 127.0.0.1 --port 3001`.

Next.js rewrites `/auth/...`, `/profiles/...`, `/users/...`, and `/api/incidents/...` to FastAPI at port 8000 by default. Access tokens are stored in localStorage and sent as Bearer tokens for protected requests. Set `TRACKFLOW_API_URL` to the API base URL when running against another environment.

Password recovery is available at `/forgot-password` and `/reset-password`; signed-in users can change their password at `/account/change-password`. Configure the API's `RESEND_API_KEY`, optional `RESEND_FROM_EMAIL`, and `FRONTEND_BASE_URL` environment variables to deliver reset links. Links expire after 30 minutes and are single-use. The forgot-password screen always displays a generic confirmation regardless of account existence.
