"""Positive editorial scenarios and public pages."""
from django.test import Client, TestCase
from django.urls import reverse
from wagtail.models import Page, WorkflowState

from publication import services
from publication.models import Approval, AuditEvent

from .base import World


class PublicPages(World, TestCase):
    def setUp(self):
        self.setup_world()

    def test_root_redirect_health_and_server_rendered_article(self):
        anon = Client()
        response = anon.get("/")
        self.assertEqual((response.status_code, response["Location"]), (302, "/en/"))
        self.assertEqual(anon.get("/healthz/").json(), {"status": "ok"})
        self.published()
        self.assertContains(anon.get("/en/"), 'href="/en/post/"')
        response = anon.get("/en/post/")
        self.assertContains(response, "<p")
        self.assertContains(response, "first")
        self.assertContains(response, 'rel="canonical"')
        self.assertNotContains(response, "<script")
        self.assertIn("default-src 'self'", response["Content-Security-Policy-Report-Only"])
        self.assertEqual(response.cookies, {})


class EditorialFlow(World, TestCase):
    def setUp(self):
        self.setup_world()

    def test_contributor_submits_and_independent_editor_approves_over_http(self):
        author = self.client_for(self.author)
        response = author.post(
            reverse("wagtailadmin_pages:add", args=["cms", "articlepage", self.home.pk]),
            self.form("story", "<p>hello</p>", **{"action-submit": "1"}))
        self.assertEqual(response.status_code, 302)
        page = Page.objects.get(slug="story").specific
        self.assertFalse(page.live)
        self.assertEqual(Client().get("/en/story/").status_code, 404)

        editor = self.client_for(self.editor)
        url = reverse("kl_review", args=[page.pk])
        self.assertContains(editor.get(url), f'value="{page.latest_revision_id}"')
        response = editor.post(url, {"action": "approve", "revision_id": page.latest_revision_id})
        self.assertEqual(response.status_code, 302)
        self.assertContains(Client().get("/en/story/"), "hello")
        self.assertEqual(Approval.objects.get().reviewer_id, self.editor.pk)
        self.assertEqual(WorkflowState.objects.get().status, WorkflowState.STATUS_APPROVED)

    def test_editing_a_live_page_keeps_the_old_public_revision_until_approved(self):
        page = self.published()
        response = self.post_edit(self.author, page)
        self.assertEqual(response.status_code, 302)
        self.assertContains(Client().get("/en/post/"), "first")
        self.assertNotContains(Client().get("/en/post/"), "changed")
        self.submit(page)
        services.approve(page.pk, self.fresh(page).latest_revision_id, self.editor.pk)
        self.assertContains(Client().get("/en/post/"), "changed")

    def test_earlier_authors_are_released_after_an_approved_publication(self):
        page = self.draft()
        self.edit(page, self.editor, body="<p>editor touch</p>")
        self.submit(page)
        services.approve(page.pk, self.fresh(page).latest_revision_id, self.editor2.pk)
        self.edit(page, self.author, body="<p>round two</p>")
        self.submit(page)
        services.approve(page.pk, self.fresh(page).latest_revision_id, self.editor.pk)
        self.assertContains(Client().get("/en/post/"), "round two")

    def test_reject_needs_a_reason_and_leaves_page_unpublished(self):
        page = self.draft()
        self.submit(page)
        with self.assertRaises(services.Denied):
            services.reject(page.pk, self.editor.pk, "  ")
        services.reject(page.pk, self.editor.pk, "needs work")
        self.assertFalse(self.fresh(page).live)
        self.assertEqual(AuditEvent.objects.get(page_id__isnull=False).reason, "needs work")

    def test_withdraw_with_reason_gives_404_and_audit_event(self):
        page = self.published()
        client = self.client_for(self.editor)
        url = reverse("kl_withdraw", args=[page.pk])
        self.assertEqual(client.post(url, {"reason": "   "}).status_code, 403)
        self.assertEqual(Client().get("/en/post/").status_code, 200)
        self.assertEqual(client.post(url, {"reason": "outdated"}).status_code, 302)
        self.assertEqual(Client().get("/en/post/").status_code, 404)
        event = AuditEvent.objects.get(action="withdraw")
        self.assertEqual((event.actor_id, event.page_id, event.reason),
                         (self.editor.pk, page.pk, "outdated"))

    def test_withdrawn_page_can_be_reviewed_and_published_again(self):
        page = self.published()
        services.withdraw(page.pk, self.editor.pk, "fix")
        self.edit(page, self.author, body="<p>fixed</p>")
        self.submit(page)
        services.approve(page.pk, self.fresh(page).latest_revision_id, self.editor.pk)
        self.assertContains(Client().get("/en/post/"), "fixed")

    def test_break_glass_requires_superuser_and_reason(self):
        page = self.draft(owner=self.admin)
        revision = page.latest_revision_id
        with self.assertRaises(services.Denied):
            services.break_glass_publish(page.pk, revision, self.editor.pk, "urgent")
        with self.assertRaises(services.Denied):
            services.break_glass_publish(page.pk, revision, self.admin.pk, "")
        services.break_glass_publish(page.pk, revision, self.admin.pk, "urgent fix")
        self.assertTrue(self.fresh(page).live)
        event = AuditEvent.objects.get(action="break_glass_publish")
        self.assertEqual(event.reason, "urgent fix")
        self.assertFalse(Approval.objects.exists())

    def test_break_glass_delete_is_limited_to_never_published_drafts(self):
        draft = self.draft(slug="trash")
        for actor, reason in ((self.editor, "no"), (self.admin, "")):
            with self.assertRaises(services.Denied):
                services.break_glass_delete_draft(draft.pk, actor.pk, reason)
        services.break_glass_delete_draft(draft.pk, self.admin.pk, "spam")
        self.assertFalse(Page.objects.filter(pk=draft.pk).exists())
        self.assertEqual(AuditEvent.objects.get(page_id__isnull=False).reason, "spam")
        live = self.published()
        with self.assertRaises(services.Denied):
            services.break_glass_delete_draft(live.pk, self.admin.pk, "no")
