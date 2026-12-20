# Shared incident contracts

`incidents.py` defines Pydantic input and record contracts used by the incident
API and historical CSV seed script. It holds cross-consumer validation and
canonical origin, status, and priority types. Import with
`from packages.shared.incidents import ...` from the repository root.

Run its consumers with the repository root on `PYTHONPATH` (the API and seed
script already arrange this when run from the checkout).