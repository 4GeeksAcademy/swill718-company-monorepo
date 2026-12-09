# Technical Context

## Repository placement

- Frontend projects: `uis/`
- Public customer website: `uis/website/`, with a home route at `/` and brand
  and copy aligned with the company briefing
- Future internal company app: `uis/backoffice/`, with its own layout and entry
  view at `/`, separate from the public website
- Central backend and services: `services/`
- Data ingestion and evaluation: `data/`
- AI agents: `agents/`
- Reusable agent capabilities: `skills/`
- MCP tool servers: `mcps/`
- Cross-system automation: `workflows/`
- Shared code: `packages/` and `shared/`
- Infrastructure: `infra/`
- Cross-cutting documentation: `docs/`

Follow the relevant folder READMEs before placing work in these locations; do
not create a parallel frontend or API tree. The separate talent-tracker demo
remains in place unless a migration is agreed.

## Proposed architecture

The [architecture proposal](../architecture_proposal.md) recommends a modular
monolith for the first centralized backend, with explicit domain boundaries
and integration adapters. This is proposed direction, not an implemented
system. Decide ownership for each entity and action before integration; the
existing warehouse systems are likely inventory authorities until confirmed.

Recommended baseline:

- Python and FastAPI for the central API
- PostgreSQL for application-owned records and migrations
- REST/JSON APIs with versioned OpenAPI contracts
- Adapter interfaces for external systems
- Durable background processing only when retry or request-independent work is
  required
- Curated pipelines and reporting data for dashboards
- Managed identity with role and client-scoped authorization
- Structured logs, correlation IDs, metrics, health checks, and actionable
  alerts

## Integration rules

- Record source, source identifier, observation time, and synchronization
  status for external data.
- Expose stale or unavailable data explicitly.
- Use bounded retries, duplicate protection, reconciliation, and idempotency.
- Do not report unknown remote operations as successful.
- Keep workflows on approved APIs rather than bypassing domain rules.

## Security and privacy

- Use HTTPS, least-privilege credentials, and managed secrets.
- Apply role- and client-scoped authorization.
- Limit public tracking endpoints to deliberately exposed information.
- Review US/Spain data residency and cross-border requirements.
- Do not send sensitive data to model providers without approved handling,
  retention, and terms.

## Validation priorities

- Domain rules and API contracts
- Authorization and client isolation
- External adapter behavior and failure recovery
- Database migrations and backup restoration
- Frontend CORS and environment-specific API configuration
- AI output quality, escalation, and human approval

## Project rules and delivery

The full repository instructions and approval requirements are in
[AGENTS.md](../AGENTS.md); more specific instructions also apply.

- Before changes, read the memory bank, company briefing, architecture proposal,
  applicable milestone briefing, and relevant folder and agent guidance.
- Inspect the working tree; preserve unrelated changes. Define scope and
  acceptance criteria before implementation, then verify and review the diff.
- Place work in its existing monorepo area. Before creating any folder, review
  every monorepo folder's `README.md` and applicable destination guidance;
  if a README is inaccessible, use the information available to position the
  folder. Document each new app, service, agent, or pipeline with a README.
- The website simulates inquiries, and the separate talent tracker uses a local
  demo store without production authentication. Use fictional data; do not
  describe either as a production integration or move the demo without an
  agreed migration.
- Ask for explicit confirmation before modifying protected briefing sources,
  sensitive data, credential configuration, production infrastructure, database
  schemas or migrations, or security and privacy policies. Do not commit unless
  requested, and follow the validation and confirmation rules in AGENTS.md.
- Update the memory bank when changes make it inaccurate; distinguish confirmed
  behavior from proposals and unresolved decisions.
