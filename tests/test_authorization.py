"""Who may review, and what each role may reach."""
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse
from wagtail.documents.models import Document
from wagtail.images.models import Image
from wagtail.models import Page

from accounts.models import User
from publication import services
from publication.bootstrap import grant
from publication.models import Approval, RevisionAuthor

from .base import PASSWORD, World


class ConflictedReviewer(World, TestCase):
    def setUp(self):
        self.setup_world()

    def assert_cannot_approve(self, page, reviewer):
        before = self.public_state(page)
        approvals = Approval.objects.count()
        with self.assertRaises(services.Denied):
            services.approve(page.pk, self.fresh(page).latest_revision_id, reviewer.pk)
        response = self.client_for(reviewer).post(
            reverse("kl_review", args=[page.pk]),
            {"action": "approve", "revision_id": self.fresh(page).latest_revision_id})
        self.assertEqual(response.status_code, 403)
        self.assert_unchanged(page, before)
        self.assertEqual(Approval.objects.count(), approvals)

    def test_owner(self):
        page = self.draft(owner=self.editor)
        self.edit(page, self.author, body="<p>other</p>")
        self.submit(page)
        self.assert_cannot_approve(page, self.editor)

    def test_target_revision_author(self):
        page = self.draft()
        self.edit(page, self.editor, body="<p>mine</p>")
        self.submit(page)
        self.assert_cannot_approve(page, self.editor)

    def test_workflow_initiator(self):
        page = self.draft()
        self.submit(page, self.editor)
        self.assert_cannot_approve(page, self.editor)

    def test_intermediate_revision_author(self):
        page = self.draft()
        self.edit(page, self.editor, body="<p>editor text</p>")
        self.edit(page, self.author, body="<p>editor text plus</p>")
        self.submit(page)
        self.assert_cannot_approve(page, self.editor)
        services.approve(page.pk, self.fresh(page).latest_revision_id, self.editor2.pk)

    def test_intermediate_author_still_conflicted_after_break_glass_and_revision_purge(self):
        page = self.draft(owner=self.author)
        first = self.edit(page, self.editor, body="<p>editor text</p>")
        self.edit(page, self.author, body="<p>v3</p>")
        services.break_glass_publish(
            page.pk, self.fresh(page).latest_revision_id, self.admin.pk, "urgent")
        first.delete()
        self.edit(page, self.author, body="<p>v4</p>")
        self.submit(page)
        self.assert_cannot_approve(page, self.editor)

    def test_unknown_author_fails_closed(self):
        page = self.draft()
        self.fresh(page).save_revision()  # programmatic revision without a user
        self.edit(page, self.author, body="<p>v3</p>")
        self.submit(page)
        self.assert_cannot_approve(page, self.editor)

    def test_deleted_owner_fails_closed_and_content_is_preserved(self):
        page = self.published()
        self.edit(page, self.editor2, body="<p>update</p>")
        self.submit(page, self.editor2)
        self.author.delete()
        self.assertIsNone(self.fresh(page).owner_id)
        self.assertContains(Client().get("/en/post/"), "first")
        self.assertTrue(RevisionAuthor.objects.filter(page_id=page.pk).exists())
        self.assert_cannot_approve(page, self.editor)

    def test_stale_revision_is_refused(self):
        page = self.draft()
        self.submit(page)
        seen = self.fresh(page).latest_revision_id
        self.edit(page, self.author, body="<p>sneaky</p>")
        with self.assertRaises(services.Denied):
            services.approve(page.pk, seen, self.editor.pk)
        self.assertFalse(self.fresh(page).live)

    def test_revoked_role_and_inactive_reviewer(self):
        page = self.draft()
        self.submit(page)
        revision = self.fresh(page).latest_revision_id
        self.editor.groups.clear()
        User.objects.filter(pk=self.editor2.pk).update(is_active=False)
        for reviewer in (self.editor, self.editor2):
            with self.assertRaises(services.Denied):
                services.approve(page.pk, revision, reviewer.pk)


class AccessControl(World, TestCase):
    def setUp(self):
        self.setup_world()

    def admin_urls(self, page):
        return [reverse(f"wagtailadmin_pages:{name}", args=[page.pk])
                for name in ("edit", "view_draft", "preview_on_edit", "history")]

    def test_anonymous_cannot_read_draft_preview_or_admin(self):
        page = self.draft()
        anon = Client()
        self.assertEqual(anon.get("/en/post/").status_code, 404)
        for url in self.admin_urls(page) + ["/admin/", reverse("kl_review", args=[page.pk])]:
            response = anon.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn("/admin/login/", response["Location"])
        for url in (reverse("wagtailadmin_pages:edit", args=[page.pk]),
                    reverse("kl_withdraw", args=[page.pk])):
            self.assertEqual(anon.post(url, {}).status_code, 403)

    def test_cross_owner_access_is_denied(self):
        page = self.draft()
        client = self.client_for(self.other)
        for url in self.admin_urls(page):
            self.assertEqual(client.get(url).status_code, 403, url)
        self.assertEqual(self.post_edit(self.other, page).status_code, 403)
        self.assertNotContains(
            client.get(reverse("wagtailadmin_explore", args=[self.home.pk])), "post/edit")
        self.assertNotContains(
            client.get(reverse("wagtailadmin_explore", args=[self.home.pk])), f"/admin/pages/{page.pk}/")

    def test_cross_tree_access_is_denied(self):
        from publication.services import ticket
        root = Page.objects.get(depth=1)
        with ticket("maintenance"):
            other_tree = root.add_child(instance=Page(title="Elsewhere", slug="elsewhere", live=False))
        page = self.draft(owner=self.other, slug="far", parent=other_tree)
        for user in (self.editor, self.author):
            client = self.client_for(user)
            for url in self.admin_urls(page):
                self.assertEqual(client.get(url).status_code, 403, url)
            self.assertEqual(self.post_edit(user, page).status_code, 403)
        with self.assertRaises(services.Denied):
            services.approve(page.pk, page.latest_revision_id, self.editor.pk)

    def test_contributor_cannot_publish_withdraw_delete_or_review(self):
        page = self.published()
        before = self.public_state(page)
        client = self.client_for(self.author)
        self.assertEqual(client.get(reverse("kl_review", args=[page.pk])).status_code, 403)
        for url in (reverse("kl_review", args=[page.pk]), reverse("kl_withdraw", args=[page.pk]),
                    reverse("kl_delete_draft", args=[page.pk]),
                    reverse("wagtailadmin_pages:delete", args=[page.pk])):
            self.assertEqual(client.post(url, {"action": "approve", "reason": "x"}).status_code, 403, url)
        with self.assertRaises(services.Denied):
            services.withdraw(page.pk, self.author.pk, "x")
        self.assert_unchanged(page, before)

    def test_role_escalation_is_denied(self):
        data = {"email": "author@example.test", "first_name": "a", "last_name": "b",
                "is_superuser": "on", "is_active": "on",
                "groups": [str(self.groups["Editors"].pk)]}
        for actor in (self.author, self.editor):
            client = self.client_for(actor)
            url = reverse("wagtailusers_users:edit", args=[self.author.pk])
            self.assertEqual(client.post(url, data).status_code, 403)
            self.assertEqual(client.post(reverse("wagtailusers_users:add"), data).status_code, 403)
            self.assertEqual(client.post("/admin/groups/new/", {"name": "x"}).status_code, 403)
        self.author.refresh_from_db()
        self.assertFalse(self.author.is_superuser)
        self.assertEqual(list(self.author.groups.values_list("name", flat=True)), ["Contributors"])

    def test_csrf_is_enforced(self):
        page = self.draft()
        self.submit(page)
        client = self.client_for(self.editor, enforce_csrf_checks=True)
        response = client.post(reverse("kl_review", args=[page.pk]),
                               {"action": "approve", "revision_id": self.fresh(page).latest_revision_id})
        self.assertEqual(response.status_code, 403)
        self.assertIn(b"CSRF", response.content)
        self.assertFalse(self.fresh(page).live)
        self.assertEqual(client.post(reverse("kl_withdraw", args=[page.pk]), {"reason": "x"}).status_code, 403)

    def test_uploads_are_denied_for_every_role(self):
        urls = ["/admin/images/add/", "/admin/images/multiple/add/", "/admin/images/chooser/create/",
                "/admin/documents/add/", "/admin/documents/multiple/add/",
                "/admin/documents/chooser/create/"]
        for user in (None, self.author, self.editor, self.admin):
            client = self.client_for(user) if user else Client()
            for url in urls:
                upload = SimpleUploadedFile("a.txt", b"x")
                self.assertEqual(client.post(url, {"file": upload, "title": "a"}).status_code, 403,
                                 (user, url))
        for model in (Image, Document):
            self.assertEqual(model.objects.count(), 0)
        self.assert_refused_by_database(lambda: Document.objects.bulk_create([Document(title="a", file="a")]))
        self.assert_refused_by_database(
            lambda: Image.objects.bulk_create([Image(title="a", file="a", width=1, height=1)]))

    def test_no_direct_private_media_route(self):
        for url in ("/media/a.txt", "/documents/1/a.txt", "/en/documents/1/a.txt", "/images/x/1/fill-1x1/"):
            self.assertEqual(Client().get(url).status_code, 404, url)
