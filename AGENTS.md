# TrackFlow agent instructions

These instructions apply throughout the repository. Follow more specific
`AGENTS.md` instructions as well; they do not replace this workflow.

## Context to read before work

1. Before making changes, read the memory bank:
   [projectbrief.md](memory-bank/projectbrief.md),
   [techContext.md](memory-bank/techContext.md), its detailed
   [techcontext.md](memory-bank/techcontext.md), and
   [progress.md](memory-bank/progress.md). Update them when a change makes
   their contents inaccurate.
2. Read [the company briefing](BRIEFING.md) for the business and
   [the architecture proposal](architecture_proposal.md) for technical
   direction. Read the applicable milestone briefing before changing its work.
3. Read applicable rules under `.agents/rules/` and use relevant skills under
   `.agents/skills/` when those directories exist.

TrackFlow provides warehousing, last-mile delivery, and returns for e-commerce
brands in the United States and Spain. The briefing describes disconnected
warehouse systems, manual carrier and returns workflows, and limited operational
visibility. The architecture proposal recommends a modular monolith and
integration adapters; it is a proposal, not proof those systems exist. The CEO's
name conflicts across briefing sections, so do not present it as settled.

## Placement and constraints

- Frontend projects belong in `uis/`: `uis/website/` is the public customer
  site, with brand and copy aligned with the company briefing;
  `uis/backoffice/` is the future internal company app. They have separate
  layouts and purposes, and each has its own entry view at `/`. Backend APIs
  and services belong in `services/`. Read and follow the relevant folder
  READMEs before placing work there; do not introduce a parallel application
  tree. The existing
  `uis/talent-pipeline-tracker/` is a separate demo; do not move or duplicate it
  without an agreed migration.
- The public website simulates inquiry submission; the talent tracker uses a
  local demo store without production authentication. Do not describe either
  as a production integration or use real personal data in the demos.
- Before creating a new folder, review the `README.md` in every folder
  of the monorepo that has one. If a README is inaccessible,ignore it and use the information gathered to best position that new folder. Also
  read the relevant parent and existing destination guidance before placing
  work there. Document each new app, service, agent, or pipeline with a README.
- Keep secrets out of the repository. Do not send sensitive information to
  external services without appropriate authorization and data-handling review.

## Mandatory delivery workflow

Follow these steps in order **before writing code and before each commit**.
Do not treat a commit as authorization to skip them.

1. **Understand:** read the required context and applicable guidance; inspect
   the request, existing implementation, and working-tree changes. Identify
   the business outcome, affected users, constraints, and existing behavior.
2. **Define:** specify a scoped delivery approach and observable acceptance
   criteria, including relevant failure and edge cases. Resolve material
   ambiguity with the developer before implementation.
3. **Implement:** make the smallest cohesive change in the correct existing
   location, preserving unrelated work and documenting relevant changes.
4. **Verify:** run the smallest appropriate tests, type checks, builds, and
   other checks for the change. Compare outcomes against every acceptance
   criterion; fix failures or report any unverified criteria and blockers.
5. **Review:** inspect the final diff for correctness, unintended changes,
   sensitive data, and documentation drift. Update relevant context and
   record the checks and results.
6. **Commit only if requested:** confirm the intended files and commit only
   after the preceding steps pass. If validation is blocked or fails, do not
   commit without explicit developer confirmation and disclose the limitation.

For documentation-only work, review links, consistency, and the final diff;
run documentation checks if the repository provides them.

## Changes requiring explicit developer confirmation

Do not modify or delete existing company or milestone briefing source files,
real or sensitive data, secrets or credential configuration, production
infrastructure or deployment configuration, database schemas or migrations,
or security and privacy policies without explicit confirmation. Do not
overwrite or discard someone else's work. Ask before irreversible, external,
or destructive operations, including publishing or committing when not
requested.
