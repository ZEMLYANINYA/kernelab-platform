# Identity and access
Status: PROPOSED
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
