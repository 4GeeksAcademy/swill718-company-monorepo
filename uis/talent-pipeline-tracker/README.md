# TrackFlow Talent Pipeline

A Next.js App Router and TypeScript workspace for reviewing candidates across TrackFlow's warehouse and logistics hiring pipeline.

## Run locally

From `uis/talent-pipeline-tracker`, run:

```bash
npm ci
npm run dev -- --hostname 127.0.0.1
```

Open [http://localhost:3000](http://localhost:3000). Sign in or register with a TrackFlow account to access the tracker.

- Search by name or email and combine status and stage filters. The URL stores those filters so the view can be bookmarked.
- Select a candidate to open their profile at `/candidates/[id]` without losing the filtered list. Update their status or stage, edit application details, and add or delete interview notes.
- Use **Add candidate** to register an application from another channel.

## Data and validation

The local demo implements `GET` and `POST` on `/records`, `GET`, `PATCH` and `PUT` on `/records/:id`, `GET` and `POST` on `/records/:id/notes`, and `DELETE` on `/records/:id/notes/:note_id`. The client adapter lives in `services/records.ts`; shared types live in `types/candidate.ts`.

The app starts with fictional candidates. Changes persist in `.tracker-data/records.json` by default. `TRACKER_DATA_DIR` can point a local server to a separate directory for testing. Candidate records are available only to authenticated sessions. Login, registration, and profile requests use the FastAPI service; set `TRACKFLOW_API_URL` when it is not running at `http://127.0.0.1:8000`.

Account recovery is available at `/forgot-password` and `/reset-password`; signed-in users can change their password at `/account/change-password`. The API sends reset links through Resend. Configure `RESEND_API_KEY`, optional `RESEND_FROM_EMAIL`, and `FRONTEND_BASE_URL` in the API environment. Reset tokens expire after 30 minutes and can only be used once. The forgot-password page always shows the same confirmation to avoid revealing whether an email has an account.

Run `npm run lint` and `npm run build` to validate the application.
