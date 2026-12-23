# Identity and access
Owner-approved baseline: custom AbstractUser without username, email USERNAME_FIELD, custom manager, bigint PK. Trim and lowercase email under explicit case-insensitive account policy; database unique constraint on Lower(email) plus unique email field. Validate email, no provider-specific alias collapsing. No public registration or email change in spike. Future verified email change and recovery require auth ADR. Deactivation revokes access; deletion per data category, preserve publications with nullable author reference or anonymized attribution, no cascading content deletion. Audit retention separately approved.
Spike roles use Django groups and Wagtail page-tree permissions; no custom RBAC engine. Matrix:
| Role | Read live | Edit own assigned draft | Submit | Publish assigned tree | Manage users/roles |
|---|---|---|---|---|---|
| Anonymous | yes | no | no | no | no |
| Contributor | yes | yes | yes | no | no |
| Editor | yes | yes (assigned tree, including others) | yes | yes, not own submission | no |
| Superuser | yes | yes | yes | yes | yes |
Contributor cannot edit other authors' drafts; enforce via Wagtail ownership and tests, explicit guard if needed. Editor review must differ from author; superuser break-glass exception logged with reason. No ordinary staff user-management permissions. Test direct endpoints, cross-tree access, role escalation, CSRF, anonymous drafts. Future scoped roles and MFA require separate ADR. Production admin on admin.kernelab.tech, host-only separate sessions, VPN and MFA; public admin routes 404.