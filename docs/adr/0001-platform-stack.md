# ADR-0001: Platform stack
Status: PROPOSED for final stack; owner approved option 1 for spike only.
Candidates:
1. Django + Wagtail + templates/HTMX + PostgreSQL: integrated CMS and editorial administration; fewer custom integrations; requires explicit module boundaries.
2. Next.js + FastAPI + PostgreSQL: flexible API-first frontend; more custom CMS, auth integration and operational complexity.
3. Existing CMS plus separate intelligence service: rapid publishing; fragmented identity and data model.
Recommendation: evaluate option 1 first. Verify supported releases and licenses against primary documentation; prototype editorial workflow, permissions and SSR; public API deferred. Do not pin versions until verification. Redis/Celery, object storage and external forum deferred until justified.
Acceptance: owner approves decision after comparison and bounded proof of concept; supersede ADR if assumptions fail.

Final acceptance follows TASK-001 and AUDIT-001, not a prerequisite for spike.
