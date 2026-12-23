# Logical domain model
Status: PROPOSED future model; spike mapping below is approved for evaluation, not a physical schema.
Identity: User(id, normalized_email, status), Profile(user_id, display_name, locale), Role, Permission, RoleAssignment(user_id, role_id, scope), Session, Authenticator. Email private by default. Stable opaque identifiers; framework-managed credentials.
Content: Wagtail Page subclasses (Publication), Locale and translation_key (Translation), Revision, WorkflowState/TaskState (EditorialReview), Page.live and unpublish with audited reason; taxonomy via maintained relations. No duplicate CMS tables. Unique sibling slugs and canonical route namespace. Published revision separate from working draft.
Projects: Project, Release(project_id, version), Artifact(release_id, digest, signature_reference), DocumentationVersion. Unique project/version.
Intelligence: Organization, Domain(normalized ASCII hostname), Tracker, TrackerDomain, Technique, Observation(run_id, observed_at, detector_version), Evidence, Source, Classification, RuleRelease. Relationships and ownership claims carry evidence and validity intervals. Observation is immutable subject to lawful deletion; classification is versioned and reviewable. Never store raw personal identifiers in public records.
Community: Thread, Post, PostRevision, Report, ModerationAction, Subscription. Thread links to public entity through validated type/id reference. No direct writes into content or intelligence.
Operations: AuditEvent, ImportBatch, Job, OutboxEvent. Audit records exclude secrets and raw payloads.
## Invariants
Explicit foreign keys within modules; cross-module references validated by owner interface. UTC timestamps, uniqueness and transaction boundaries enforced. Deletion policy distinguishes personal data, public content and audit retention. No generic entity table for all domain objects. Physical schema, indexes and retention durations require separate approval.

Spike identity follows identity-and-access.md; future RoleAssignment etc. are logical concepts, not spike tables. Cross-module read-only references may use stable page IDs; writes through owner service. Withdrawn targets hide linked discussion pending community policy.
