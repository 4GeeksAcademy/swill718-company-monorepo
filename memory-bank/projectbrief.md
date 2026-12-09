# TrackFlow Project Brief

## Business outcome

TrackFlow is a logistics company founded in 2009 that provides warehousing,
last-mile delivery, and returns services for e-commerce brands in the United
States and Spain. Its technology unit is building systems and intelligent
automation that unify disconnected logistics operations.

## Current problem

- The Los Angeles and Zaragoza warehouses use different systems and lack a
  shared inventory view.
- Carrier selection and tracking are largely manual across eight carriers.
- Returns require manual approval and inspection.
- Customer queries are handled through disconnected channels and documents.
- Commercial reporting and renewal tracking rely on spreadsheets and email.
- Executives receive manually assembled reports that are already outdated.

## Intended users

- Warehouse operatives and managers
- Carrier and logistics coordinators
- Returns specialists
- Customer experience agents
- Account managers and business development staff
- People operations staff
- Technology and executive teams

## Primary delivery areas

- Unified inventory and warehouse operations
- Carrier selection, tracking, and performance
- Automated returns approval and inspection support
- Multilingual customer support and knowledge retrieval
- CRM reporting and renewal risk
- People operations and onboarding
- Central telemetry and reporting
- Executive dashboards and natural-language reporting

## Scope principles

- Agree on the system of record for each entity; the existing warehouse systems
  are likely inventory authorities until confirmed otherwise. Analytics is a
  curated reporting path, not live operational truth.
- Use assistive AI with approved knowledge and APIs.
- Require human review or escalation for consequential decisions.
- Protect customer, employee, carrier, and cross-border data.
- Prefer a modular monolith and integration adapters until independent scaling
  or deployment requirements justify extraction.

## Source documents

The briefing contains conflicting CEO names; do not treat a name as settled.
These documents provide context and proposals, not evidence that the desired
systems have already been built.

- Company context: [CONTEXT.md](../CONTEXT.md)
- Company briefing: [BRIEFING.md](../BRIEFING.md)
- Proposed architecture: [architecture_proposal.md](../architecture_proposal.md)
- Repository orientation: [README.md](../README.md)
- Technical context and project rules: [techcontext.md](./techcontext.md)
- Current status: [progress.md](./progress.md)
