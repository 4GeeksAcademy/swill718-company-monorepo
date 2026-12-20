# `scripts` folder

This folder contains **helper scripts** for the monorepo: development automation, maintenance utilities, repetitive tasks (setup, lint, migrations, data generation, etc.), and internal tooling.

- **Main purpose**: group support tools that do not belong to a specific app, agent, or pipeline but make the team’s work easier.
- **Recommendation**: document each script (what it does, parameters, requirements, usage examples) and keep them reproducible (and safe) across environments.

## Historical incident seed

Run `python scripts/seed_incidents.py` from the repository root to load
`data/raw/incidents-trackflow.csv` into the API's separate operational
incidents TinyDB store. A CSV path can be supplied as the first argument.
Records are tagged as customer-origin historical incidents; the import is
idempotent by source incident ID and leaves existing records unchanged. The
CSV itself remains the read-only historical source; new incidents are entered
through the browser panel.

> _Spanish version: [README.es.md](./README.es.md)._
