"""Shared helpers. Passwords are random per run; nothing here is a real account."""
import secrets

from django.db import DatabaseError, transaction
from django.test import Client
from django.urls import reverse
from wagtail.models import Page, Workflow
from wagtail.test.utils.form_data import nested_form_data, rich_text

from accounts.models import User
from cms.models import ArticlePage, HomePage
from publication import services
from publication.bootstrap import bootstrap

PASSWORD = secrets.token_urlsafe(24)


class World:
    def setup_world(self):
        groups = bootstrap()
        self.groups = groups
        self.home = HomePage.objects.get()
        self.author = self.user("author@example.test", "Contributors")
        self.other = self.user("other@example.test", "Contributors")
        self.editor = self.user("editor@example.test", "Editors")
        self.editor2 = self.user("editor2@example.test", "Editors")
        self.admin = User.objects.create_superuser("admin@example.test", PASSWORD)

    def user(self, email, group=None):
        user = User.objects.create_user(email, PASSWORD)
        if group:
            user.groups.add(self.groups[group])
        return user

    def client_for(self, user, **kwargs):
        client = Client(**kwargs)
        client.force_login(user)
        return client

    def draft(self, owner=None, slug="post", body="<p>first</p>", parent=None):
        owner = owner or self.author
        parent = Page.objects.get(pk=(parent or self.home).pk)
        page = parent.add_child(instance=ArticlePage(
            title=slug, slug=slug, body=body, owner=owner, live=False))
        page.save_revision(user=owner)
        return self.fresh(page)

    def fresh(self, page):
        return Page.objects.get(pk=page.pk).specific

    def edit(self, page, user, **changes):
        latest = self.fresh(page).get_latest_revision_as_object()
        for key, value in changes.items():
            setattr(latest, key, value)
        return latest.save_revision(user=user)

    def submit(self, page, user=None):
        return Workflow.objects.get(name="Editorial review").start(self.fresh(page), user or self.author)

    def published(self, slug="post", **kwargs):
        page = self.draft(slug=slug, **kwargs)
        self.submit(page)
        services.approve(page.pk, self.fresh(page).latest_revision_id, self.editor.pk)
        return self.fresh(page)

    def form(self, slug="post", body="<p>changed</p>", **extra):
        data = nested_form_data({"title": slug, "slug": slug, "body": rich_text(body)})
        data.update({f"comments-{k}": v for k, v in
                     {"TOTAL_FORMS": "0", "INITIAL_FORMS": "0", "MIN_NUM_FORMS": "0",
                      "MAX_NUM_FORMS": ""}.items()})
        data.update(extra)
        return data

    def post_edit(self, user, page, **extra):
        return self.client_for(user).post(
            reverse("wagtailadmin_pages:edit", args=[page.pk]), self.form(page.slug, **extra))

    def public_state(self, page):
        row = Page.objects.filter(pk=page.pk).values(
            "live", "live_revision_id", "title", "slug", "url_path", "path").get()
        response = Client().get(f"/en/{page.slug}/")
        body = response.content.decode()
        article = body[body.find("<main>"):body.find("</main>")]
        return row, response.status_code, article

    def assert_refused_by_database(self, operation):
        with self.assertRaisesMessage(DatabaseError, "kernelab_guard"):
            with transaction.atomic():
                operation()

    def assert_unchanged(self, page, before):
        self.assertEqual(self.public_state(page), before)
