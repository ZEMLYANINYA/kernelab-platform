import os

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from wagtail.models import Page, Workflow

from cms.models import ArticlePage, HomePage
from publication import services
from publication.bootstrap import bootstrap

ACCOUNTS = {
    "admin@example.test": ("SYNTH_ADMIN_PASSWORD", None),
    "editor@example.test": ("SYNTH_EDITOR_PASSWORD", "Editors"),
    "contributor@example.test": ("SYNTH_CONTRIBUTOR_PASSWORD", "Contributors"),
}


class Command(BaseCommand):
    help = "Create the synthetic site, groups, workflow and users. Safe to run twice."

    @transaction.atomic
    def handle(self, *args, **options):
        from django.contrib.auth import get_user_model
        from django.contrib.auth.password_validation import validate_password

        groups = bootstrap()
        User = get_user_model()
        for email, (variable, group) in ACCOUNTS.items():
            password = os.environ.get(variable)
            if not password:
                raise CommandError(f"{variable} is not set. Generate .env first.")
            validate_password(password)
            if User.objects.filter(email=email).exists():
                continue
            if group is None:
                User.objects.create_superuser(email, password)
            else:
                User.objects.create_user(email, password).groups.add(groups[group])
        self._sample_article(User)
        self.stdout.write("Synthetic data is ready.")

    def _sample_article(self, User):
        """One public fixture, published through the normal independent approval."""
        home = HomePage.objects.get()
        if Page.objects.filter(slug="synthetic-article").exists():
            return
        author = User.objects.get(email="contributor@example.test")
        editor = User.objects.get(email="editor@example.test")
        page = home.add_child(instance=ArticlePage(
            title="Synthetic article", slug="synthetic-article",
            body="<p>Synthetic text for the local spike.</p>", owner=author, live=False))
        page.save_revision(user=author)
        page = Page.objects.get(pk=page.pk)
        Workflow.objects.get(name="Editorial review").start(page, author)
        page.refresh_from_db()
        services.approve(page.pk, page.latest_revision_id, editor.pk)
