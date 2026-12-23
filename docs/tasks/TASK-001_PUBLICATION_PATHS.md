# TASK-001 publication path inventory

Layers: **A** admin allowlist (`publication/middleware.py`, deny by default); **S** policy service (`publication/services.py`); **T** PostgreSQL triggers (`publication/migrations/0002_guard_triggers.py`); **X** feature not installed or routed.

Tests are in `tests/`. "Public unchanged" means the test also checks the anonymous URL and live revision afterwards.

| Path | Result | Layers | Test |
|---|---|---|---|
| Review screen approve (the only normal publish) | allowed for an independent editor, latest revision only | S, T | test_workflow, test_authorization |
| Publish button on edit / add | 403 | A, T | test_edit_view_publish_button, test_add_view_publish_button |
| Wagtail workflow approve action | 403 | A, S (finish action) | test_workflow_approval_outside_review_screen |
| `revision.publish()`, `save()`, queryset update, type table update | refused | T | test_direct_model_publish, test_queryset_and_specific_table_updates |
| Revision content or author rewrite | refused | T | test_revisions_cannot_be_rewritten |
| Old revision revert / approval of a stale revision id | refused | A, S | test_old_revision, test_stale_revision_is_refused |
| Scheduled publish, expiry, expiry job | refused / inert | A, T | test_scheduled_publishing_and_expiry, test_scheduled_revision_cannot_be_published_and_expiry_job_is_inert |
| Bulk publish / unpublish / move / delete | 403 | A, T | test_bulk_actions |
| Unpublish | 403; only `withdraw` with reason | A, S, T | test_direct_unpublish, test_withdraw_with_reason_gives_404_and_audit_event |
| Delete published or previously published, incl. ancestor | refused for every role | A, T | test_delete_published_previously_published_bulk_and_ancestor, test_delete_withdrawn_page_and_draft_ancestor_of_published_page |
| Delete never-published draft | superuser with reason, leaf only | S, T | test_break_glass_delete_is_limited_to_never_published_drafts |
| Alias, copy with publish | refused | A, T (alias, insert-as-published) | test_alias_and_copy |
| Move page or ancestor | refused | A, T | test_move_page_and_ancestor |
| Slug, site, locale route changes on published content | refused | T | test_slug_and_route_changes |
| Privacy restriction, direct or inherited | refused | A, T | test_direct_and_inherited_privacy_restrictions |
| Image and document upload, all roles | refused; no media route | A, T, X | test_uploads_are_denied_for_every_role, test_no_direct_private_media_route |
| Break-glass publish | superuser with reason; does not release authors | S | test_break_glass_requires_superuser_and_reason |
| Django admin, redirects app, REST API, frontend login | not present | X | - |
| User, group and page permission changes | superuser only for users; audited | A, signals | test_role_change_is_audited_with_the_acting_superuser |

## Transactions and locking

Every service operation runs in one `READ COMMITTED` transaction and locks, in this order:

1. the page row (`SELECT ... FOR UPDATE`);
2. the actor's user row, group membership rows and page permission rows;
3. for approve and reject, the in-progress workflow state row.

It then re-checks permission, latest revision and conflicts, and sets the transaction-local setting `kernelab.ticket` (`publish:<id>`, `withdraw:<id>`, `delete_draft:<id>`) that the triggers require. The setting is cleared after the guarded statement and disappears on commit or rollback.

Race tests (`tests/test_concurrency.py`): two reviewers publish once; a save during approval stays a draft; a revision committed first makes the approval stale; role revocation waits for a running approval.

## Where the guard stops

- The application connects as the database owner. Code that can run DDL, or that sets `kernelab.ticket` itself (server code, shell, SQL injection), bypasses layer T. Production needs a separate non-owner role.
- `TRUNCATE` does not fire these row triggers.
- Trusted ORM code can still create unpublished copies; copy is blocked at the admin layer.
- `publication/bootstrap.py` uses a `maintenance` ticket and must stay unreachable from requests.
- A Wagtail upgrade can add admin routes (denied by default) or public columns (not automatically covered by the column list in `kl_guard_page`). Re-review both on every upgrade.
