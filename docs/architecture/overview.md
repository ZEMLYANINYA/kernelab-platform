# Architecture (draft)
## Scope
Public server-rendered research, articles, project documentation, releases, searchable tracker dossiers, accounts, editorial administration, moderated community and versioned API.
## Modules
Identity owns accounts, sessions and permissions. Content owns articles, revisions and editorial workflow. Projects owns releases and download metadata. Intelligence owns organizations, domains, techniques, observations, evidence and reviewed classifications. Community owns threads, posts and moderation. Operations owns audit, notifications and import jobs.
Use a modular monolith with explicit interfaces and no cross-module writes. PostgreSQL is authoritative. Redis and workers are optional until justified. Storage abstraction for files. Stable canonical URLs, sitemaps, selective indexing and locale-aware routes.
## Deployment
Start with reverse proxy, application and private PostgreSQL on one VPS. Add workers, cache, object storage, separate DB and replicas based on measured latency, error rate, queue lag, disk and DB load. Encrypted off-host backups and tested restoration. Research and untrusted labs are separate trust zones. Publish validated, sanitized, versioned artifacts through restricted import; no direct collector access to production DB. Browser extension remains local-first and independently released.
## Data lifecycle
Observation is not classification or blocking rule. Preserve source, license, timestamps, detector version, confidence and evidence reference. Review classifications and signed rule releases; support corrections and rollback. Never publish raw identifiers or browsing histories. Define retention and deletion before collection.
