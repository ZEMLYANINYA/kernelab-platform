"""The only code allowed to change what anonymous visitors can read.

Every operation runs in one transaction, locks the page and the actor, checks the
policy again, and only then sets a transaction-local ticket that the database
triggers require (see migrations/0002_guard_triggers.py).
"""
from contextlib import contextmanager
from contextvars import ContextVar

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import connection, transaction
from wagtail.models import GroupPagePermission, Page, WorkflowState

from .models import Approval, AuditEvent, RevisionAuthor

_intent = ContextVar("publication_intent", default=None)


class Denied(PermissionDenied):
    pass


@contextmanager
def ticket(value):
    """Allow one guarded database operation inside the current transaction."""
    if not connection.in_atomic_block:
        raise RuntimeError("ticket() needs a transaction")
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('kernelab.ticket', %s, true)", [value])
    try:
        yield
    finally:
        # After a database error the transaction is aborted and the setting is rolled back anyway.
        if not connection.needs_rollback:
            with connection.cursor() as cursor:
                cursor.execute("SELECT set_config('kernelab.ticket', '', true)")


def _lock_page(page_id):
    return Page.objects.select_for_update().get(pk=page_id).specific


def _lock_actor(user_id):
    """Reload the actor and lock the rows that grant permissions."""
    User = get_user_model()
    user = User.objects.select_for_update().get(pk=user_id)
    if not user.is_active:
        raise Denied("Account is inactive.")
    list(User.groups.through.objects.select_for_update().filter(user_id=user.pk))
    list(GroupPagePermission.objects.select_for_update().filter(group__user=user.pk))
    return user


def _require_reason(reason):
    reason = (reason or "").strip()
    if not reason:
        raise Denied("A reason is required.")
    return reason


def _require_latest(page, revision_id):
    if not revision_id or page.latest_revision_id != int(revision_id):
        raise Denied("The page changed after you opened it. Review the new revision.")
    return page.revisions.get(pk=page.latest_revision_id)


def conflicted_users(page, revision_id, initiator_id):
    """Owner, initiator, target author and every author since the last approval.
    Raises when any identity or provenance is missing."""
    target = RevisionAuthor.objects.filter(page_id=page.pk, revision_id=revision_id).first()
    if target is None:
        raise Denied("Revision provenance is missing.")
    last = Approval.objects.filter(page_id=page.pk).order_by("-id").first()
    since = RevisionAuthor.objects.filter(page_id=page.pk)
    if last:
        since = since.filter(id__gt=last.provenance_id)
    users = {page.owner_id, initiator_id, target.user_id}
    users.update(since.values_list("user_id", flat=True))
    if None in users:
        raise Denied("An author, owner or initiator is unknown.")
    return users


def _publish(page, revision, actor):
    with ticket(f"publish:{page.pk}"):
        revision.publish(user=actor)


def _state_for(page):
    state = (WorkflowState.objects.for_instance(page)
             .filter(status=WorkflowState.STATUS_IN_PROGRESS)
             .select_for_update(of=("self",)).first())
    if state is None or state.current_task_state is None:
        raise Denied("No review is in progress.")
    return state


@transaction.atomic
def approve(page_id, revision_id, user_id):
    """Independent approval of one exact revision."""
    page = _lock_page(page_id)
    actor = _lock_actor(user_id)
    if not page.permissions_for_user(actor).can_publish():
        raise Denied("No publish permission for this page.")
    revision = _require_latest(page, revision_id)
    state = _state_for(page)
    if actor.pk in conflicted_users(page, revision.pk, state.requested_by_id):
        raise Denied("You wrote, own or submitted this content. Another reviewer must approve it.")
    task_state = state.current_task_state
    token = _intent.set((page.pk, revision.pk, actor.pk))
    try:
        task_state.task.specific.on_action(task_state, actor, "approve")
    finally:
        _intent.reset(token)
    page.refresh_from_db()
    if not page.live or page.live_revision_id != revision.pk:
        raise Denied("Approval did not publish the reviewed revision.")
    provenance = RevisionAuthor.objects.get(page_id=page.pk, revision_id=revision.pk)
    Approval.objects.create(page_id=page.pk, revision_id=revision.pk,
                            reviewer_id=actor.pk, provenance_id=provenance.pk)
    AuditEvent.objects.create(action="approve", actor_id=actor.pk,
                              page_id=page.pk, revision_id=revision.pk)


def finish_approved(state, user=None):
    """Fails closed for Wagtail's own approve paths."""
    intent = _intent.get()
    if intent is None or user is None or intent[0] != int(state.object_id) or intent[2] != user.pk:
        raise Denied("Workflow approval is only accepted from the review screen.")
    page = Page.objects.get(pk=intent[0]).specific
    _publish(page, page.revisions.get(pk=intent[1]), user)


@transaction.atomic
def reject(page_id, user_id, comment):
    page = _lock_page(page_id)
    actor = _lock_actor(user_id)
    if not page.permissions_for_user(actor).can_publish():
        raise Denied("No review permission for this page.")
    comment = _require_reason(comment)
    task_state = _state_for(page).current_task_state
    task_state.task.specific.on_action(task_state, actor, "reject", comment=comment)
    AuditEvent.objects.create(action="reject", actor_id=actor.pk, page_id=page.pk, reason=comment)


@transaction.atomic
def withdraw(page_id, user_id, reason):
    page = _lock_page(page_id)
    actor = _lock_actor(user_id)
    reason = _require_reason(reason)
    if not page.permissions_for_user(actor).can_publish():
        raise Denied("No permission to withdraw this page.")
    if not page.live or page.depth < 3:
        raise Denied("Only a published article can be withdrawn.")
    revision_id = page.live_revision_id
    with ticket(f"withdraw:{page.pk}"):
        page.unpublish(user=actor)
    AuditEvent.objects.create(action="withdraw", actor_id=actor.pk, page_id=page.pk,
                              revision_id=revision_id, reason=reason)


@transaction.atomic
def break_glass_publish(page_id, revision_id, user_id, reason):
    """Superuser only. Does not count as an approval, so authors stay conflicted."""
    page = _lock_page(page_id)
    actor = _lock_actor(user_id)
    if not actor.is_superuser:
        raise Denied("Break-glass is restricted to superusers.")
    reason = _require_reason(reason)
    revision = _require_latest(page, revision_id)
    state = (WorkflowState.objects.for_instance(page)
             .filter(status=WorkflowState.STATUS_IN_PROGRESS).first())
    if state:
        state.cancel(user=actor)
    _publish(page, revision, actor)
    AuditEvent.objects.create(action="break_glass_publish", actor_id=actor.pk,
                              page_id=page.pk, revision_id=revision.pk, reason=reason)


@transaction.atomic
def break_glass_delete_draft(page_id, user_id, reason):
    """Superuser only, and only for a leaf page that was never published."""
    page = _lock_page(page_id)
    actor = _lock_actor(user_id)
    if not actor.is_superuser:
        raise Denied("Break-glass is restricted to superusers.")
    reason = _require_reason(reason)
    if page.live or page.first_published_at or page.numchild:
        raise Denied("Only a never-published page without children can be deleted.")
    pk = page.pk
    with ticket(f"delete_draft:{pk}"):
        page.delete(user=actor)
    AuditEvent.objects.create(action="break_glass_delete_draft", actor_id=actor.pk,
                              page_id=pk, reason=reason)
