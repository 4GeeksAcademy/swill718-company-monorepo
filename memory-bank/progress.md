# Progress

## Current state

- The repository is a starter monorepo with a public TrackFlow website and an
  existing talent-pipeline demo.
- Company context and the overall architecture proposal are present.
- The public website can simulate inquiry submission; this is not a production
  integration.
- The talent tracker and backoffice Next.js applications have login, registration,
  profile management, localStorage bearer-token handling, and client-side session
  guards. The legacy supplier directory also uses the API account/session contract.
- A local supplier-management API is present; centralized production logistics
  integrations are not confirmed.
- The memory bank summarizes business context, technical direction, project
  rules, and current status; update it as those change.

## Implemented areas

- Public website structure under `uis/website/`
- Website logistics utilities are milestone demonstrations; their carrier
  scoring can select an ineligible carrier and is not production policy.
- Talent-pipeline demo under `uis/talent-pipeline-tracker/`
- Shared package metadata under `packages/shared/`
- Supplier API under `services/api/` and supplier page under
  `uis/application/app/suppliers/`; the root uv workspace and API project make
  `uv run seed` available from the repository root, `services/`, and
  `services/api/`, without replacing existing supplier records.
- Repository-wide folder guidance and company briefings
- A reusable pre-commit verification skill under `.agents/skills/`
- AUTH-02 frontend flows across the Next.js talent tracker and backoffice, plus
  the legacy supplier directory; the public website remains unauthenticated.

## Known gaps

- Unified inventory API and warehouse synchronization
- Carrier selection and tracking aggregation
- Returns workflow automation
- Semantic knowledge base and customer support tooling
- CRM and commercial reporting
- People operations portal
- Centralized telemetry and reporting
- Executive dashboard and reporting assistant
- Confirmed system-of-record ownership and external API capabilities

These are business needs or open decisions, not a commitment to implement all
of them at once.

## Next validation

Before implementation, confirm a prioritized business outcome, stakeholders,
success measures, system owners, data ownership, NFR targets, and relevant
approval and privacy requirements.
