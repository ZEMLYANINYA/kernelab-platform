# PHASE-000 — Foundation
Status: IN PROGRESS.
- [x] Initial scope and architecture draft
- [x] Proposed stack ADR
- [x] Initial threat model and agent workflow
- [ ] Owner review of scope, license, language and stack
- [ ] Verify supported dependencies and licenses
- [ ] Define module contracts, data model and retention
- [ ] Define deployment topology, backup RPO/RTO and operational targets
- [ ] Independent architecture review
- [ ] Approve PHASE-001 task
Exit criteria: accepted stack ADR, explicit non-goals, reviewed security model, testable implementation tasks, spike evidence and no open CRITICAL or designated spike blockers; future findings tracked with explicit gates. Unresolved licensing remains a gate before distribution/import.
Sequence: TASK-000A (FIX) -> TASK-000B -> AUDIT-000B (FIX) -> TASK-000C -> AUDIT-000C -> owner merge and start approval -> TASK-001 local-only spike -> AUDIT-001 -> owner final stack and PHASE-000 acceptance -> PHASE-001 approval. Spike gate: no open CRITICAL or designated spike blockers. No deployment authorized.
