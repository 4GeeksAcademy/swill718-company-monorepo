# TrackFlow: Overall Architecture Proposal

## Purpose and status

This is a **proposed target architecture**, not an implementation plan or a
description of systems that already exist. It gives TrackFlow a common
structure for its website, logistics operations, integrations, reporting,
automation, and future AI capabilities. Technology choices are recommendations
unless identified as decisions to confirm.

The proposal is based on [the company context](./CONTEXT.md), the
[programming briefing](./BRIEFINGcontext.md), and the repository's existing
[organization](./README.md). The brief describes two warehouses with different
systems, an older ERP, multiple carriers, and operations in the United States
and Spain. The actual capabilities and interfaces of those external systems
still need discovery.

## 1. Architectural direction

**Recommend a modular monolith with integration adapters and a separate data
and analytics path.** Start with one centralized backend application organized
around business domains, rather than a collection of independently deployed
microservices. Use explicit interfaces for external systems and introduce
separate workers only where background processing requires them.

This pattern fits TrackFlow because:

- A small technology team can deploy, troubleshoot, and secure one primary
  application more easily than many services.
- Inventory, fulfillment, shipments, and returns share workflows that benefit
  from clear boundaries and, where appropriate, local database transactions.
- Adapters isolate differences between the two warehouse systems, the ERP,
  and individual carriers.
- The architecture supports later dashboards, automation, and AI without
  making them the source of truth for operational decisions.
- Domain boundaries make extraction possible later if an independently scaled
  or deployed component becomes necessary.

**Tradeoff:** a monolith does not provide independent deployment or isolation
for every domain. It requires discipline to avoid tight coupling. Extract a
component only when a demonstrated need, such as sustained scaling, a distinct
security boundary, or independent operations, outweighs the added complexity.

## 2. System view

```text
  People and external users
  Brands | Recipients | Warehouse staff | CX | Commercial | Leadership
                                  |
                                  v
  Interfaces: public website | tracking portal | internal operations UIs
                                  |
                         HTTPS / API contracts
                                  v
  +------------------------------------------------------------------+
  | Central backend: identity, authorization, domain modules, APIs   |
  | clients | inventory | orders | shipments | returns | CX | hiring |
  +------------------------------------------------------------------+
             |                  |                       |
             v                  v                       v
  Operational database   Integration adapters    Durable job processing*
                              |                       |
                    WMS / ERP / carriers / CRM   notifications / sync
             |
             v
  Data pipelines -> reporting store / curated data -> dashboards and reports
                                                       |
                         Knowledge sources -> retrieval / AI assistants*
                                                       |
                         approved backend APIs and human review

  Cross-cutting: identity, security, audit, monitoring, privacy, backups
  * Introduce when the corresponding use case is approved and ready.
```

The central backend owns TrackFlow application rules and exposes controlled
operations. External systems remain connected through adapters. Analytics
consumes operational data through a defined pipeline; it is not the authority
for live operational state. AI and workflows use authorized interfaces rather
than unrestricted database access.

## 3. Business domains and boundaries

These are logical boundaries, not a commitment to implement all of them at
once or deploy them separately.

| Domain | Owns or coordinates | Important boundaries |
| --- | --- | --- |
| Identity and access | Users, roles, permissions, service identities, and client membership | Authorization applies to every domain, including background jobs and AI tools |
| Clients and commercial | Brand profiles, leads, account relationships, and commercial workflows | A lead is not automatically an operational client; CRM ownership must be agreed |
| Catalog and inventory | Product identity, warehouse stock views, movements, and low-stock rules | WMS ownership and synchronization determine whether data is authoritative or a snapshot |
| Orders and fulfillment | Orders, order lines, and fulfillment progress | Coordinates with inventory and shipment capabilities without owning their internals |
| Shipments and carriers | Carrier capabilities, shipment lifecycle, tracking events, and selection recommendations | Carrier adapters translate external statuses and record their provenance |
| Returns | Return requests, approval policies, collection, inspection, and outcomes | Rules can differ by client; consequential decisions need defined human oversight |
| Customer experience | Support cases, conversations, escalation, and knowledge access | Access to customer data follows the same authorization rules as operations |
| Reporting and analytics | Defined metrics, historical trends, dashboards, and reports | Reads curated data; metric definitions and freshness must be documented |
| Hiring | Candidate applications and notes, if the existing talent UI is brought into scope | Separate access and retention policies from client and logistics data |

Within the backend, each domain should group its API contract, application
use cases, domain rules, and persistence or external adapters together.
Cross-domain calls use explicit interfaces; avoid direct access to another
module's private tables. Share common concepts only where they are genuinely
shared, rather than creating a large generic utility layer.

For example, fulfilling an order can request an inventory operation and then
create a shipment through the relevant module interfaces. A transaction can
protect changes within the application database, but cannot atomically commit
changes in a remote WMS or carrier. Cross-system operations therefore need
explicit success, pending, failure, retry, and reconciliation behavior.

## 4. Data and integration architecture

- **Operational database:** recommend PostgreSQL for application-owned records,
  transactional updates, audit metadata, and normalized integration data. Use
  schema migrations and tested backups.
- **System of record:** decide ownership for each entity and action before
  integration. Until agreed otherwise, treat the existing warehouse systems as
  the likely inventory authorities, not the new database. Identify the owner of
  orders, client records, tracking events, and returns in the same way.
- **Freshness:** include source, source identifier, observation/update time,
  and synchronization status for externally sourced data. Expose stale or
  unavailable information explicitly. A unified view is not automatically a
  real-time view.
- **Integrations:** use one adapter per external system to translate formats,
  authentication, errors, and status values into internal contracts. Support
  webhooks, polling, or file imports according to actual vendor capabilities.
- **Reliability:** record integration failures; use bounded retries, duplicate
  protection, reconciliation, and operator-visible recovery. For durable
  asynchronous publishing, use a transactional outbox or equivalent when
  needed so committed changes and queued work cannot silently diverge.
- **Analytics:** define a pipeline from operational and external sources to
  curated reporting data. Specify metric definitions, refresh intervals, time
  zones, currency handling, and data quality checks. Choose a reporting store
  based on actual volume and query needs rather than assuming a data warehouse
  is immediately required.
- **Data governance:** classify personal and sensitive information, establish
  retention and deletion policies, and confirm US/Spain residency and
  cross-border requirements with the responsible privacy and legal teams.

## 5. Interfaces, automation, and AI

**Interfaces.** The public website captures commercial inquiries; internal
interfaces support operations and management; a future tracking portal serves
recipients with deliberately limited access. Expose a versioned REST API with
documented contracts, server-side validation, consistent errors, and
pagination. Generated client types can reduce drift between Python and
TypeScript.

**Frontend/backend seam.** Deploy the website and other frontends separately
from the API, with each frontend's API base URL supplied by environment-specific
configuration rather than hard-coded (for example, local, staging, and
production). Decide whether configuration is injected at build time or runtime
for each deployment; browser-visible configuration must not contain secrets.
When a frontend and API have different origins, configure FastAPI CORS with an
explicit allowlist of the frontend origins for that environment and only the
methods and headers required by the API, including preflight requests. If
credentials are used, allow only the intended origins and configure credential
handling explicitly; CORS does not replace authentication or authorization.
Validate the connection, preflight behavior, and error handling for each
frontend in its deployed environment.

**Automation.** Scheduled synchronization, alerts, reports, and notifications
are background work. Introduce a durable queue and worker when requirements
call for retries or work beyond the request lifecycle. Workflows should invoke
approved APIs, not bypass domain rules.

**AI.** Treat AI as an assistive layer: retrieval over approved knowledge,
recommendations, summaries, and controlled tool calls. Keep permissions at
least as restrictive as the requesting user's access. Define evaluation
datasets, monitor quality, and provide human escalation or approval for
consequential actions. Do not send sensitive information to a model provider
until data handling, retention, and provider terms are approved.

For carrier selection, distinguish **eligibility** from **ranking**: destination,
weight, priority, and handling requirements should be confirmed as hard
constraints before a recommendation is used operationally. The existing
milestone utilities use a scoring rule that can select an ineligible carrier;
see the [website documentation](./uis/website/README.md). Do not assume those
demonstration rules are production policy.

## 6. Cross-cutting requirements

- **Security:** use HTTPS, centralized authentication, role-based and
  client-scoped authorization, least-privilege service credentials, and
  managed secrets. Public tracking must not expose internal or other
  customers' data.
- **Auditability:** record who or what performed important actions, when,
  and the relevant outcome; protect audit records and avoid unnecessary
  personal data in logs.
- **Observability:** structured logs, correlation IDs, service and integration
  health, metrics, and actionable alerts. Distinguish application availability
  from the freshness or availability of upstream data.
- **Resilience:** define timeouts, retry limits, idempotency, backup restoration,
  incident procedures, and recovery targets. Do not report a remote operation
  as successful while its outcome is unknown.
- **Quality:** test domain rules, API contracts, authorization, integrations,
  and failure scenarios. Use representative synthetic data and verify
  migrations and recovery procedures.

## 7. Repository organization

The existing monorepo already provides suitable high-level boundaries:

| Location | Proposed responsibility |
| --- | --- |
| [uis/](./uis/) | Website, operations interfaces, tracking portal, and existing talent UI |
| [services/](./services/) | Central API and any genuinely separate background workers |
| [data/](./data/) | Data ingestion, transformations, and evaluation datasets, subject to privacy rules |
| [agents/](./agents/) and [skills/](./skills/) | AI agents and reusable capabilities |
| [mcps/](./mcps/) | Controlled tool interfaces where MCP is actually needed |
| [workflows/](./workflows/) | Cross-system automation definitions |
| [packages/](./packages/) and [shared/](./shared/) | Reusable packages and shared contracts when there is a real consumer |
| [infra/](./infra/) | Deployment, infrastructure, and operational configuration |
| [docs/](./docs/) | Cross-cutting architecture decisions and conventions |

Inside a proposed `services/api/`, organize by domain rather than placing all
routes, database models, and business logic in global folders. A domain can
contain routes and schemas, use cases, rules, and adapters; keep the structure
proportionate to its complexity. FastAPI's official
[Bigger Applications - Multiple Files](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
guide illustrates Python packages and `APIRouter` composition for a single
application; domain grouping is the additional recommendation here.

The current [website](./uis/website/README.md) simulates lead submission and
contains TypeScript milestone utilities. The [talent tracker](./uis/talent-pipeline-tracker/README.md)
uses a local demo store without production authentication. Neither is already
integrated with the proposed backend. Any transition requires an agreed
contract, data migration decision, and appropriate security controls.

## 8. Initial technical decisions

| Decision | Recommendation | Status / reason |
| --- | --- | --- |
| Backend pattern | Modular monolith | Proposed; minimizes operational complexity while preserving boundaries |
| Backend framework | Python and FastAPI | Proposed; aligns with the repository's centralized API guidance |
| Operational data | PostgreSQL with migrations | Proposed; supports relational data and transactional workflows |
| API style | REST/JSON with OpenAPI | Proposed; straightforward for the existing web clients and integrations |
| Authentication | A managed identity provider with role and client scoping | Proposed; provider and public-tracking mechanism remain open |
| Background processing | Durable queue and worker when needed | Proposed; choose technology based on workload and hosting |
| Analytics | Curated pipeline and reporting store | Proposed; implementation technology and freshness targets remain open |
| Hosting | Managed services where practical | Open; depends on budget, team capability, availability, and data location |
| External systems | Adapter per WMS, ERP, and carrier | Proposed; actual interfaces and ownership require discovery |
| AI | Controlled access to APIs and approved knowledge | Proposed; provider, evaluation, and approval policies remain open |

## 9. Risks and actions

| Risk | Action before or during validation |
| --- | --- |
| Unknown WMS, ERP, or carrier interfaces delay integration or constrain functionality | Inventory each system's supported interfaces, access, limits, and ownership with its provider; test a representative exchange before committing to a delivery scope. |
| Stale or conflicting data leads to incorrect operational decisions | Agree on an authority and freshness target per entity; expose source and synchronization status, and define reconciliation and escalation for discrepancies. |
| Cross-system failures leave partially completed work | Define pending and failure states, idempotent retries, and operator recovery for each workflow; exercise failure and reconciliation scenarios. |
| Weak access controls or inappropriate data transfers expose client or personal data | Define client-scoped permissions and retention requirements; review cross-border transfers and provider terms with privacy and legal stakeholders, and test authorization. |
| Tight coupling makes the monolith difficult to change or extract | Assign domain ownership, enforce explicit module interfaces, and review dependencies during representative workflow validation. |
| Incorrect deployment configuration breaks frontend access or exposes the API to unintended origins | Inventory frontend origins and API URLs per environment; verify CORS, credentials, and connectivity in each deployment before release. |
| Unvalidated automation or AI recommendations cause incorrect decisions | Define eligible actions, evaluation criteria, and human approval or escalation; test with representative cases before enabling consequential use. |

## 10. Sequence for architectural validation

This is an ordering for decisions and validation, not authorization to
implement:

1. **Agree on scope and priorities:** identify the first business outcome,
   stakeholders, users, and success measures.
2. **Map systems and data ownership:** inventory external systems, interfaces,
   entities, source-of-truth decisions, and integration constraints.
3. **Set nonfunctional requirements:** agree on access, privacy, freshness,
   availability, recovery, reporting, and expected workload targets.
4. **Validate the design:** trace a representative workflow end to end,
   including failures, ownership, authorization, and human intervention.
5. **Record decisions:** capture tradeoffs and unresolved questions as
   architecture decision records before choosing a first delivery slice.
6. **Revisit boundaries:** reassess the monolith, worker needs, and analytics
   infrastructure as actual requirements and operating evidence emerge.

## 11. Questions for stakeholders

- Which outcome should drive the first delivery: inventory visibility,
  commercial leads, shipment tracking, or another priority?
- Which systems are authoritative for each entity, and what interfaces,
  permissions, and synchronization frequencies are available?
- Which actions may the new backend initiate, and which remain in existing
  systems or require human approval?
- What data freshness, availability, recovery, and support targets are required?
- What client isolation, retention, cross-border transfer, and access rules
  apply, especially for recipients and candidates?
- Which integrations and AI capabilities are in scope, and what are the
  budget, hosting, and provider constraints?