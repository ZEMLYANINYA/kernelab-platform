"""Audit account, role and permission changes (superuser-only management)."""
from contextvars import ContextVar

from django.contrib.auth.models import Group
from django.db.models.signals import m2m_changed, post_delete, post_save
from wagtail.models import GroupPagePermission

from accounts.models import User

from .models import AuditEvent

actor_id = ContextVar("kernelab_actor_id", default=None)
CHANGES = {"post_add": "add", "post_remove": "remove", "post_clear": "clear"}


def record(action, detail):
    AuditEvent.objects.create(action=action, actor_id=actor_id.get(), reason=detail)


def user_saved(sender, instance, created, update_fields=None, raw=False, **kwargs):
    if raw or (update_fields and set(update_fields) == {"last_login"}):
        return
    # Ids and flags only: audit rows cannot be erased, so no personal data.
    record("user_create" if created else "user_update",
           f"user={instance.pk} active={instance.is_active} superuser={instance.is_superuser}")


def user_deleted(sender, instance, **kwargs):
    record("user_delete", f"user={instance.pk}")


def membership_changed(sender, instance, action, model, pk_set, reverse, **kwargs):
    if action in CHANGES:
        record("role_change", f"{sender._meta.db_table} {CHANGES[action]} "
               f"{instance._meta.model_name}={instance.pk} ids={sorted(pk_set or [])}")


def permission_saved(sender, instance, raw=False, **kwargs):
    if not raw:
        record("page_permission_save", f"group={instance.group_id} page={instance.page_id} "
               f"permission={instance.permission_id}")


def permission_deleted(sender, instance, **kwargs):
    record("page_permission_delete", f"group={instance.group_id} page={instance.page_id} "
           f"permission={instance.permission_id}")


def connect():
    post_save.connect(user_saved, sender=User)
    post_delete.connect(user_deleted, sender=User)
    for through in (User.groups.through, User.user_permissions.through, Group.permissions.through):
        m2m_changed.connect(membership_changed, sender=through)
    post_save.connect(permission_saved, sender=GroupPagePermission)
    post_delete.connect(permission_deleted, sender=GroupPagePermission)
