"""Every content lifecycle path that is not an approved publication or a withdraw."""
from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from wagtail.actions.create_alias import CreatePageAliasAction
from wagtail.models import Page, PageViewRestriction, Revision, Site, TaskState

from publication import services
from publication.models import Approval, AuditEvent

from .base import World


class Bypass(World, TestCase):
    def setUp(self):
        self.setup_world()
        self.page = self.published()
        self.edit(self.page, self.author, body="<p>unapproved</p>")
        self.page = self.fresh(self.page)
        self.before = self.public_state(self.page)
        self.assertEqual(self.before[1], 200)

    def tearDown(self):
        self.assert_unchanged(self.page, self.before)

    def assert_http_denied(self, url, data=None, users=None):
        for user in users or (self.author, self.editor, self.admin):
            response = self.client_for(user).post(url, data or {})
            self.assertEqual(response.status_code, 403, (user.email, url, data))

    # publication
    def test_edit_view_publish_button(self):
        for user in (self.editor, self.admin):
            self.assertEqual(self.post_edit(user, self.page, **{"action-publish": "1"}).status_code, 403)

    def test_add_view_publish_button(self):
        url = reverse("wagtailadmin_pages:add", args=["cms", "articlepage", self.home.pk])
        self.assert_http_denied(url, self.form("new", **{"action-publish": "1"}),
                                users=(self.editor, self.admin))
        self.assertFalse(Page.objects.filter(slug="new").exists())

    def test_direct_model_publish(self):
        revision = self.fresh(self.page).get_latest_revision()
        self.assert_refused_by_database(lambda: revision.publish())
        self.assert_refused_by_database(lambda: revision.publish(user=self.admin))

    def test_queryset_and_specific_table_updates(self):
        from cms.models import ArticlePage
        self.assert_refused_by_database(
            lambda: ArticlePage.objects.filter(pk=self.page.pk).update(body="<p>x</p>"))
        for change in ({"title": "x"}, {"live": False}, {"seo_title": "x"},
                       {"live_revision": None}, {"first_published_at": None}):
            self.assert_refused_by_database(
                lambda change=change: Page.objects.filter(pk=self.page.pk).update(**change))

    def test_workflow_approval_outside_review_screen(self):
        state = self.submit(self.page)
        task_state = state.current_task_state
        with self.assertRaises(services.Denied):
            task_state.task.specific.on_action(task_state, self.editor, "approve")
        url = reverse("wagtailadmin_pages:workflow_action", args=[self.page.pk, "approve", task_state.pk])
        self.assert_http_denied(url)
        for user in (self.editor, self.admin):
            self.assertEqual(self.post_edit(
                user, self.page, **{"action-workflow-action": "1", "workflow-action-name": "approve"}
            ).status_code, 403)
        self.assertEqual(TaskState.objects.get(pk=task_state.pk).status, TaskState.STATUS_IN_PROGRESS)

    def test_bulk_actions(self):
        for action in ("publish", "unpublish", "delete", "move"):
            url = f"/admin/bulk/wagtailcore/page/{action}/?id={self.page.pk}&next=/admin/"
            self.assert_http_denied(url, {"include_descendants": "on", "chooser": self.home.pk})

    def test_old_revision(self):
        revisions = list(self.page.revisions.order_by("id"))
        old = revisions[0]
        self.assert_refused_by_database(lambda: old.publish(user=self.editor))
        url = reverse("wagtailadmin_pages:revisions_revert", args=[self.page.pk, old.pk])
        self.assert_http_denied(url, users=(self.author, self.editor))
        self.submit(self.page)
        with self.assertRaises(services.Denied):
            services.approve(self.page.pk, old.pk, self.editor.pk)
        with self.assertRaises(services.Denied):
            services.break_glass_publish(self.page.pk, old.pk, self.admin.pk, "x")

    def test_scheduled_publishing_and_expiry(self):
        later = (timezone.now() + timedelta(days=1)).strftime("%Y-%m-%d %H:%M")
        for field in ("go_live_at", "expire_at"):
            for user in (self.editor, self.admin):
                self.assertEqual(self.post_edit(user, self.page, **{field: later}).status_code, 403)
            self.assert_refused_by_database(
                lambda field=field: Page.objects.filter(pk=self.page.pk).update(
                    **{field: timezone.now() - timedelta(days=1)}))
        self.assert_refused_by_database(
            lambda: Revision.objects.filter(pk=self.page.latest_revision_id).update(
                approved_go_live_at=timezone.now() - timedelta(days=1)))
        call_command("publish_scheduled", verbosity=0)

    def test_scheduled_revision_cannot_be_published_and_expiry_job_is_inert(self):
        latest = self.fresh(self.page).get_latest_revision_as_object()
        latest.expire_at = timezone.now() + timedelta(days=1)
        revision = latest.save_revision(user=self.author)
        self.submit(self.page)
        self.assert_refused_by_database(
            lambda: services.approve(self.page.pk, revision.pk, self.editor.pk))
        call_command("publish_scheduled", verbosity=0)

    # removal
    def test_delete_published_previously_published_bulk_and_ancestor(self):
        self.assert_http_denied(reverse("wagtailadmin_pages:delete", args=[self.page.pk]))
        self.assert_http_denied(reverse("wagtailadmin_pages:delete", args=[self.home.pk]))
        self.assert_refused_by_database(lambda: self.fresh(self.page).delete())
        self.assert_refused_by_database(lambda: Page.objects.filter(pk=self.page.pk).delete())
        self.assert_refused_by_database(lambda: self.fresh(self.home).delete())
        with self.assertRaises(services.Denied):
            services.break_glass_delete_draft(self.page.pk, self.admin.pk, "x")

    def test_delete_withdrawn_page_and_draft_ancestor_of_published_page(self):
        section = self.draft(slug="section")
        child = self.published(slug="child", parent=section)
        services.withdraw(child.pk, self.editor.pk, "old")
        self.assert_refused_by_database(lambda: self.fresh(child).delete())
        self.assert_refused_by_database(lambda: self.fresh(section).delete())
        with self.assertRaises(services.Denied):
            services.break_glass_delete_draft(child.pk, self.admin.pk, "x")
        with self.assertRaises(services.Denied):
            services.break_glass_delete_draft(section.pk, self.admin.pk, "x")

    def test_direct_unpublish(self):
        self.assert_http_denied(reverse("wagtailadmin_pages:unpublish", args=[self.page.pk]))
        self.assert_refused_by_database(lambda: self.fresh(self.page).unpublish(user=self.admin))
        self.assert_refused_by_database(lambda: self.fresh(self.home).unpublish())

    # duplication
    def test_alias_and_copy(self):
        count = Page.objects.count()
        url = reverse("wagtailadmin_pages:copy", args=[self.page.pk])
        self.assert_http_denied(url, {"new_title": "c", "new_slug": "c",
                                      "new_parent_page": self.home.pk, "publish_copies": "on"})
        self.assert_http_denied(url, {"new_title": "a", "new_slug": "a", "alias": "on",
                                      "new_parent_page": self.home.pk})
        self.assert_refused_by_database(
            lambda: CreatePageAliasAction(self.fresh(self.page), update_slug="al").execute(
                skip_permission_checks=True))
        self.assert_refused_by_database(
            lambda: self.fresh(self.page).copy(update_attrs={"slug": "cp", "title": "cp"}))
        self.assertEqual(Page.objects.count(), count)

    # routes
    def test_move_page_and_ancestor(self):
        section = self.draft(slug="section")
        child = self.published(slug="child", parent=section)
        target = self.draft(slug="target")
        for victim in (self.page, section, self.home):
            self.assert_http_denied(
                reverse("wagtailadmin_pages:move_confirm", args=[victim.pk, target.pk]))
        self.assert_refused_by_database(
            lambda: self.fresh(self.page).move(self.fresh(target), pos="last-child"))
        self.assert_refused_by_database(
            lambda: self.fresh(section).move(self.fresh(target), pos="last-child"))
        self.assertEqual(self.client.get("/en/section/child/").status_code, 200)
        self.assertEqual(self.fresh(child).url_path, "/home/section/child/")

    def test_slug_and_route_changes(self):
        latest = self.fresh(self.page).get_latest_revision_as_object()
        latest.slug = "renamed"
        revision = latest.save_revision(user=self.author)
        self.submit(self.page)
        self.assert_refused_by_database(
            lambda: services.approve(self.page.pk, revision.pk, self.editor.pk))
        response = self.client_for(self.editor).post(
            reverse("kl_review", args=[self.page.pk]), {"action": "approve", "revision_id": revision.pk})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Approval.objects.filter(revision_id=revision.pk).count(), 0)
        for page, change in ((self.page, {"url_path": "/home/x/"}), (self.page, {"slug": "x"}),
                             (self.home, {"slug": "x"}), (self.home, {"url_path": "/x/"})):
            self.assert_refused_by_database(
                lambda page=page, change=change: Page.objects.filter(pk=page.pk).update(**change))
        self.assert_refused_by_database(lambda: Site.objects.update(hostname="evil.example"))
        self.assert_refused_by_database(lambda: Site.objects.all().delete())
        self.assert_refused_by_database(
            lambda: Site.objects.bulk_create(
                [Site(hostname="localhost", port=80, root_page=self.fresh(self.page))]))

    # privacy
    def test_direct_and_inherited_privacy_restrictions(self):
        root = Page.objects.get(depth=1)
        for victim in (self.page, self.home):
            self.assert_http_denied(reverse("wagtailadmin_pages:set_privacy", args=[victim.pk]),
                                    {"restriction_type": "login"})
        for victim in (self.page, self.home, root):
            self.assert_refused_by_database(
                lambda victim=victim: PageViewRestriction.objects.create(
                    page=victim, restriction_type="login"))
        self.assertFalse(PageViewRestriction.objects.exists())

    # integrity
    def test_revisions_cannot_be_rewritten(self):
        revision = self.fresh(self.page).get_latest_revision()
        content = dict(revision.content, body="swapped")
        self.assert_refused_by_database(
            lambda: Revision.objects.filter(pk=revision.pk).update(content=content))
        self.assert_refused_by_database(
            lambda: Revision.objects.filter(pk=revision.pk).update(user=self.editor))
        response = self.post_edit(self.author, self.page, overwrite_revision_id=str(revision.pk))
        self.assertEqual(response.status_code, 403)

    def test_audit_records_are_append_only(self):
        for model in (AuditEvent, Approval):
            self.assert_refused_by_database(lambda model=model: model.objects.update(page_id=0))
            self.assert_refused_by_database(lambda model=model: model.objects.all().delete())
