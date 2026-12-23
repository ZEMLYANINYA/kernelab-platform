from django.test import TestCase
from django.urls import reverse
from wagtail.models import Page

from accounts.models import User
from publication.models import AuditEvent, RevisionAuthor

from .base import World


class UserManagement(World, TestCase):
    def setUp(self):
        self.setup_world()

    def test_role_change_is_audited_with_the_acting_superuser(self):
        client = self.client_for(self.admin)
        response = client.post(reverse("wagtailusers_users:edit", args=[self.other.pk]), {
            "email": self.other.email, "first_name": "Synthetic", "last_name": "User",
            "is_active": "on", "groups": [str(self.groups["Editors"].pk)],
        })
        self.assertEqual(response.status_code, 302, response.content.decode()[-3000:])
        events = AuditEvent.objects.filter(action="role_change", actor_id=self.admin.pk)
        self.assertTrue(events.filter(reason__contains=f"user={self.other.pk}").exists())
        self.assertFalse(AuditEvent.objects.filter(reason__contains="@").exists())

    def test_deleting_an_owner_through_the_ui_preserves_published_content(self):
        page = self.published()
        before = self.public_state(page)
        response = self.client_for(self.admin).post(
            reverse("wagtailusers_users:delete", args=[self.author.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(User.objects.filter(pk=self.author.pk).exists())
        self.assertIsNone(Page.objects.get(pk=page.pk).owner_id)
        self.assert_unchanged(page, before)
        self.assertTrue(RevisionAuthor.objects.filter(page_id=page.pk, user_id=self.author.pk).exists())
        self.assertTrue(AuditEvent.objects.filter(action="user_delete", actor_id=self.admin.pk).exists())
