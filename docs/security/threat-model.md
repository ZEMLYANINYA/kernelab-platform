# Threat model (draft)
Assets: accounts, signing keys, editorial content, evidence, release artifacts, backups and infrastructure credentials.
Trust zones: public clients; proxy/application; private data services; restricted admin; isolated research; untrusted lab. Deny by default between zones.
- Account takeover: privileged MFA, rate limits, secure sessions and recovery.
- Broken access control: deny-by-default RBAC, object-level checks and negative tests.
- XSS/CSRF/injection: escaping, CSP, CSRF protection, parameterized queries, validation.
- SSRF: no arbitrary public URL fetch in production; restricted research egress and private-address blocking.
- Supply chain: locked dependencies, reviewed CI, minimal permissions, signed release manifests.
- Abuse: registration verification, moderation, upload limits, spam controls.
- Leakage: minimization, redaction, retention, private logs, no raw browsing telemetry by default.
- Research poisoning: provenance, quarantine, independent review, versioned rollback.
- Infrastructure compromise: private DB ports, VPN admin access, least privilege, encrypted off-host backups.
Before launch validate controls, document incident response and restoration, test authorization and recovery. No compliance claims without review.
