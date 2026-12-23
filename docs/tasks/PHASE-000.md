# PHASE-000 — Foundation
Status: IN PROGRESS.
- [x] Initial scope and architecture draft
- [x] Proposed stack ADR
- [x] Initial threat model and agent workflow
- [ ] Owner review of scope, license, language and stack
- [ ] Verify supported dependencies and licenses
- [ ] Define module contracts, data model and retention
- [ ] Define deployment topology, backup RPO/RTO and operational targets
- [x] Independent architecture review for spike (AUDIT-000C documentary PASS; runtime review pending)
- [ ] Approve PHASE-001 task
Exit criteria: accepted stack ADR, explicit non-goals, reviewed security model, testable implementation tasks, spike evidence and no open CRITICAL or designated spike blockers; future findings tracked with explicit gates. Unresolved licensing remains a gate before distribution/import.
Sequence: TASK-000A (FIX) -> TASK-000B -> AUDIT-000B (FIX) -> TASK-000C -> AUDIT-000C -> owner merge and start approval -> TASK-001 local-only spike -> AUDIT-001 -> owner final stack and PHASE-000 acceptance -> PHASE-001 approval. Spike gate: no open CRITICAL or designated spike blockers. No deployment authorized.

Owner accepted AUDIT-000C at 82e18e378ef65ecb952f284762d36e1ec6d17cdc; PR #1 merged at aba0d382695b5eaf363b9ac98eef754e982fbcb4. Stack APPROVED FOR SPIKE only; TASK-001 preparation authorized. Licensing and final acceptance remain open.
