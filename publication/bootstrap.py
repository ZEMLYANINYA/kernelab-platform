"""Trusted maintenance code: used by the management command and tests only.
It must never be reachable from a request."""
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from wagtail.models import (
    GroupApprovalTask, GroupPagePermission, Locale, Page, Site, Workflow,
    WorkflowPage, WorkflowTask,
)

from cms.models import HomePage

from .services import ticket


def grant(group, page, *codenames):
    content_type = ContentType.objects.get_for_model(Page)
    for codename in codenames:
        GroupPagePermission.objects.get_or_create(
            group=group, page=page,
            permission=Permission.objects.get(content_type=content_type, codename=codename))


@transaction.atomic
def bootstrap():
    access = Permission.objects.get(codename="access_admin")
    groups = {}
    for name in ("Contributors", "Editors"):
        groups[name], _ = Group.objects.get_or_create(name=name)
        groups[name].permissions.add(access)

    Locale.objects.get_or_create(language_code="en")
    home = HomePage.objects.first()
    with ticket("maintenance"):
        if home is None:
            root = Page.objects.get(depth=1)
            home = root.add_child(instance=HomePage(
                title="Kernelab", slug="home", intro="Synthetic local spike."))
            home.save_revision().publish()
            home.refresh_from_db()
        Site.objects.get_or_create(
            is_default_site=True,
            defaults={"hostname": "127.0.0.1", "port": 8000, "root_page": home})

    grant(groups["Contributors"], home, "add_page")
    grant(groups["Editors"], home, "add_page", "change_page", "publish_page")

    task = GroupApprovalTask.objects.filter(name="Independent review").first()
    if task is None:
        task = GroupApprovalTask.objects.create(name="Independent review")
    task.groups.set([groups["Editors"]])
    workflow, _ = Workflow.objects.get_or_create(name="Editorial review")
    WorkflowTask.objects.get_or_create(workflow=workflow, task=task, defaults={"sort_order": 0})
    WorkflowPage.objects.update_or_create(page=home, defaults={"workflow": workflow})
    return groups
