# Backup and recovery
Status: PROPOSED
Initial targets: RPO 24h, RTO 4h owner-approved; restore measurements required. Daily encrypted PostgreSQL logical backup and backup of uploaded files/configuration; coordinate database and file consistency. Keep backup credentials separate from application. Off-host storage with restricted deletion and encryption keys stored independently. Proposed retention: 7 daily, 4 weekly, 3 monthly copies, subject to privacy policy and cost review.
Verify checksums, backup age and job status; alert on failure. Monthly isolated restore exercise: provision clean environment, restore DB and files, verify migrations, sample records, permissions and smoke tests, measure recovery time. Record results. Never overwrite production for a test.
Recovery: contain incident, preserve evidence, choose known-good backup, restore isolated, rotate compromised secrets, verify integrity, obtain owner approval, switch traffic. Document data loss and reconciliation. Signing keys need separate recovery/revocation policy. Personal data deletion must account for backup expiry and re-deletion after restore.

Before production implement deletion ledger and reapply deletions after restore before exposure.
