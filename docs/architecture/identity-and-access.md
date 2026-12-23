# Identity and access
Status: APPROVED FOR SPIKE for identity baseline; future controls PROPOSED
One identity authority. Prefer framework-supported authentication and maintained MFA integration; do not implement cryptography. Separate public profile from private account data. Staff MFA mandatory before launch; recovery codes protected and sessions revocable. Email verification before public posting.
## Authorization
Guest: published content only.
Member: own profile, own drafts/posts, reports.
Contributor: submit research or data for review, no publication.
Editor: review and publish assigned content.
Research reviewer: validate classifications, no rule signing by default.
Maintainer: manage assigned projects and release metadata.
Moderator: moderate assigned community scope; no access to private credentials.
Administrator: restricted platform operations; privileged actions audited.
Roles additive only within explicit scopes; deny by default. Object-level authorization on every mutation and private read. No client-side permission enforcement alone. Prevent self-escalation and unauthorized role assignment. Separate release approval and signing authority.
## Tests
Anonymous draft access denied; member cannot edit another member's data; editor cannot grant roles; moderator cannot access private evidence; revoked session cannot mutate; scoped maintainer cannot modify another project. Account deletion, recovery and rate-limit behavior tested.

## Spike identity (D3)
Separate accounts app without Wagtail dependency; custom AbstractUser without username, bigint PK, email USERNAME_FIELD, custom manager before first migration. Public UUID only where external reference needed. Normalize trim/lowercase in manager, clean and save, and login lookup (get_by_natural_key); database unique Lower(email), unique email and check email=lower(trim(email)). Reject invalid email; no provider alias collapsing. Bulk writes must satisfy DB constraints. Test Wagtail Users UI and mixed-case login. Deactivate and revoke sessions; deletion per category, nullable author references preserve content. No public registration or email changes in spike.

## Spike authorization (F004)
Django groups and Wagtail tree permissions, not custom RBAC engine. Owner means page.owner; conflicted reviewer is any of page owner, workflow initiator, target revision author, or author of any revision since the last approved publication (all revisions if never published). Missing identity/provenance fails closed.
| Operation | Anonymous | Contributor | Editor | Break-glass superuser |
|---|---|---|---|---|
| Read live | yes | yes | yes | yes |
| Create/edit draft | no | own in permitted tree | permitted tree | yes |
| Preview draft | no | own | permitted tree | yes |
| Submit review | no | own | permitted tree | yes |
| Approve/publish | no | no | permitted tree, independent reviewer only | explicit reason |
| Delete draft | no | no | no | explicit reason |
| Delete published or previously published page (single/bulk) | no | no | no | no |
| Withdraw | no | no | permitted tree, reason required | explicit reason |
| Images/documents upload | no | no | no | no |
| Manage roles/users | no | no | no | yes, audited |
All publication paths require mandatory server-side guard and approved exact revision; direct publish without approval denied, including bulk, scheduled, old revision, workflow approval and edit Publish. Disable unsupported paths server-side, not just hide buttons. Recheck authorization and revision atomically at publication; scheduled publishing disabled in spike. No implicit superuser bypass; explicit audited break-glass action with reason. Trusted maintenance code outside staff threat boundary must not expose bypass endpoints. Test every route and positive independent approval. Uploads disabled for all roles including superuser; private previews protected. Future production uploads require isolated origin and access controls.
Withdraw is the only way to remove published content in the spike. Deletion of published or previously published pages (single/bulk, including ancestor deletion affecting such pages) and scheduled expiry are disabled server-side for all roles. Alias and copy operations must not create live pages without approval. Withdraw requires an audited reason; break-glass cannot bypass these deletion/expiry restrictions.
D9 production: admin.kernelab.tech VPN plus MFA, separate host-only session cookies, no shared domain cookies, explicit CSRF origins, no permissive CORS; public host admin routes return 404. MFA package remains undecided.
