# Production readiness checklist
Status: DRAFT — no deployment authorized
- Verify actual VPS inventory, existing services, disk and firewall.
- Approve stack, supported versions, licenses and data retention.
- Validate DNS, TLS, proxy and IPv4/IPv6 exposure.
- Verify VPN and independent recovery access before restricting SSH.
- Provision least-privilege runtime/migration/backup identities.
- Validate secrets handling, MFA, authorization, CSRF, uploads and rate limits.
- Test backup restore, migration compatibility and rollback.
- Verify image digest, dependency inventory, health checks and monitoring.
- Obtain independent security review and owner approval.
- Deploy approved artifact; smoke test; monitor; record release.
Stop on any open CRITICAL/HIGH, any unclosed finding gated to production (see docs/audits/AUDIT-000-register.md), missing backup or unavailable recovery access. No live infrastructure changes in PHASE-000.
