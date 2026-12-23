# AUDIT-000 register
Source: Claude report 2026-12-23, base 35e5d54a5d132b0eb63e02809e20f51b2e66f0d6. All entries remain open until independent verification. Severity as reported; summary and entries agree.
| ID | Severity | Finding | Gate / disposition |
|---|---|---|---|
| F001 | HIGH | Circular approval | Spike / remediation proposed |
| F002 | HIGH | Wagtail mapping | Spike / remediation proposed |
| F003 | HIGH | Identity baseline | Spike / remediation proposed |
| F004 | HIGH | Authorization mapping | Spike / remediation proposed; runtime tests |
| F005 | HIGH | Admin origin | Production |
| F006 | MEDIUM | CSP | Spike evaluation; production enforcement |
| F007 | HIGH | Private media | Spike test or disabled; production |
| F008 | HIGH | MFA and recovery | Spike evaluation; production |
| F009 | HIGH | Rule signing | First rule release |
| F010 | HIGH | Import boundary | Intelligence |
| F011 | HIGH | Evidence lineage | Intelligence |
| F012 | MEDIUM | Locale routes | Spike / remediation proposed |
| F013 | MEDIUM | MVP scope | Phase exit / staged scope proposed |
| F014 | MEDIUM | Search | CMS launch |
| F015 | MEDIUM | SLO and recovery | Production / SLO updated |
| F016 | MEDIUM | Deployment gaps | Staging/production |
| F017 | MEDIUM | Audit integrity | Production |
| F018 | MEDIUM | Retention | Before real data |
| F019 | MEDIUM | Source licenses | First import |
| F020 | MEDIUM | Support windows | Spike evaluation |
| F021 | MEDIUM | Agent discovery | Before phase exit |
| F022 | MEDIUM | Acceptance ambiguity | Spike / remediation proposed |
| F023 | LOW | Ignore files | Spike |
| F024 | MEDIUM | Forum cost | Community |
| F025 | LOW | Incident response | Production |
| F026 | INFO | Pillow advisory unverified | Spike dependency verification |
No finding is self-closed. Claude verifies documentary fixes; runtime and later gates require evidence. Original full report retained by owner. Counts verified by AUDIT-000A: 10 HIGH, 13 MEDIUM, 2 LOW, 1 INFO. Full reports remain with owner pending publication approval.

## AUDIT-000A follow-up
F004/F022 remain spike blockers pending documentary review; F021 regression addressed pending verification. F007/F008/F010/F015 partial findings addressed in specification; production/runtime gates remain. New findings N01 HIGH (baseline preservation), N02 MEDIUM (production gates), N03 MEDIUM (email), N04 MEDIUM (consistency), N05 LOW (register), N06 MEDIUM (withdraw/break-glass) all pending AUDIT-000B. N01 blocks merge/spike; N03/N06 require runtime tests. N02/N04/N05/F021 verify before merge. No self-closure.

## AUDIT-000B disposition (2026-12-23)
Reviewed HEAD 685266b486d07e26a4dc8956ea26fde7292d97d2; verdict FIX. This section supersedes earlier pending dispositions, not historical evidence.
- RESOLVED (documentary): F001, F002, F003, F012, F021, N01, N02, N03, N04, N05. Runtime obligations remain, including identity tests in TASK-001.
- PARTIALLY RESOLVED / spike blockers: F004, F022, N06. TASK-000C proposes intermediate-revision conflict coverage, deletion/expiry/alias/copy restrictions and matching acceptance tests. Pending AUDIT-000C; runtime proof remains TASK-001/AUDIT-001.
- DEFERRED WITH VALID GATE: F005-F011, F013-F020, F023-F026, retaining original table gates. F010 manual schema/digest validation explicitly required at Intelligence gate.
- AUDIT-000B-N07 (MEDIUM): Stage 2 Markdown heading regression; targeted fix proposed, verify before merge.
All 26 original findings and seven follow-up findings retained. No self-closure of TASK-000C fixes.

## AUDIT-000C disposition and owner approval (2026-12-23)
Claude documentary PASS at 82e18e378ef65ecb952f284762d36e1ec6d17cdc, accepted by owner. PR #1 merged at aba0d382695b5eaf363b9ac98eef754e982fbcb4. F004/F022/N06/N07 documentary RESOLVED; runtime obligations remain. F010 DEFERRED WITH VALID GATE (trusted expected digest source separate from artifact). Other dispositions and gates unchanged. No runtime PASS; Claude Code /memory not verified. Full report retained by owner. Owner approved spike baseline and TASK-001 preparation, not production or final stack acceptance.
