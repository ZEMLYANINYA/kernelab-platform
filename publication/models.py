"""Append-only records. User and page ids are plain integers on purpose:
deleting an account or a draft must not rewrite provenance or audit history."""
from django.db import models


class RevisionAuthor(models.Model):
    """One row per page revision, written by a database trigger."""
    page_id = models.BigIntegerField(db_index=True)
    revision_id = models.BigIntegerField(unique=True)
    user_id = models.BigIntegerField(null=True)


class Approval(models.Model):
    page_id = models.BigIntegerField(db_index=True)
    revision_id = models.BigIntegerField()
    reviewer_id = models.BigIntegerField()
    provenance_id = models.BigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)


class AuditEvent(models.Model):
    action = models.CharField(max_length=40)
    actor_id = models.BigIntegerField(null=True)
    page_id = models.BigIntegerField(null=True)
    revision_id = models.BigIntegerField(null=True)
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
