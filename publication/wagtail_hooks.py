from django.db.models import Q
from django.urls import path, reverse
from wagtail import hooks
from wagtail.admin.menu import MenuItem

from . import views


@hooks.register("register_admin_urls")
def publication_urls():
    return [
        path("kl/review/", views.review_list, name="kl_review_list"),
        path("kl/review/<int:page_id>/", views.review, name="kl_review"),
        path("kl/withdraw/<int:page_id>/", views.withdraw, name="kl_withdraw"),
        path("kl/delete-draft/<int:page_id>/", views.delete_draft, name="kl_delete_draft"),
    ]


@hooks.register("register_admin_menu_item")
def review_menu_item():
    return MenuItem("Review and publish", reverse("kl_review_list"), icon_name="tasks", order=150)


@hooks.register("construct_explorer_page_queryset")
def hide_other_drafts(parent_page, pages, request):
    """Without publish rights a user sees own pages and already public ones."""
    user = request.user
    if parent_page.permissions_for_user(user).can_publish():
        return pages
    return pages.filter(Q(owner=user) | Q(live=True))
