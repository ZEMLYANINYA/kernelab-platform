# Platform requirements
Status: PROPOSED future requirements; stage order owner-approved.
## Stage 1 CMS (MVP)
Public home, articles, research, project pages, documentation, release metadata, editorial CMS, staff authentication, audit, search and SEO. Public registration and community are designed now but enabled only after abuse controls and moderation are ready.
## Stage 2 Intelligence
Tracker catalog starts with reviewed manually quarantined imported records, not live scanning. Provenance/license gate before import; signing gate before rule release.
## Stage 3 Accounts
Member accounts, subscriptions, verification and abuse controls.
## Stage 4 Community
Moderated discussions and contributions; forum build-vs-buy ADR. Public versioned API, datasets and signed extension rules remain future Intelligence deliverables.
## Non-goals
No public arbitrary URL scanner, malware execution, advertising trackers, mandatory extension account, automatic publication of crawler findings, Kubernetes or paid subscriptions in MVP.
## Acceptance
Anonymous visitors can read published content without login or nonessential cookies. Drafts are inaccessible to anonymous users. Staff can create, review, publish and withdraw content with audit records. Public routes render meaningful HTML without client JavaScript. Backup restoration and authorization tests pass before launch.

Stage 0 is local TASK-001 spike only, no production approval.
