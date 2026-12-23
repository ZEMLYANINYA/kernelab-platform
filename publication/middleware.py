"""Deny-by-default for the Wagtail admin.

This is the user-facing layer. The database triggers are the layer that still
holds if a route is missed here.
"""
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.http import HttpResponse
from wagtail.models import Page

from . import audit

SAFE = {"GET", "HEAD", "OPTIONS"}

# Routes that anyone signed in may read. Superusers may read every admin route.
READ = {
    "wagtailadmin_home", "wagtailadmin_login", "wagtailadmin_logout",
    "wagtailadmin_explore_root", "wagtailadmin_explore",
    "wagtailadmin_javascript_catalog", "wagtailadmin_sprite",
    "wagtailadmin_pages:add_subpage", "wagtailadmin_pages:add",
    "wagtailadmin_pages:choose_parent", "wagtailadmin_pages:edit",
    "wagtailadmin_pages:preview_on_add", "wagtailadmin_pages:preview_on_edit",
    "wagtailadmin_pages:view_draft", "wagtailadmin_pages:history",
    "kl_review_list", "kl_review",
}

# Every state-changing route that exists for staff. Anything else is refused.
WRITE = {
    "wagtailadmin_login", "wagtailadmin_logout",
    "wagtailadmin_pages:add", "wagtailadmin_pages:edit",
    "wagtailadmin_pages:preview_on_add", "wagtailadmin_pages:preview_on_edit",
    "wagtailadmin_editing_sessions:ping", "wagtailadmin_editing_sessions:release",
    "kl_review", "kl_withdraw", "kl_delete_draft",
}
SUPERUSER_WRITE = {
    "wagtailusers_users:add", "wagtailusers_users:edit", "wagtailusers_users:delete",
}
EDITOR_ACTIONS = {"action-submit", "action-restart-workflow", "action-cancel-workflow"}


class AdminAllowlistMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        token = audit.actor_id.set(request.user.pk)
        try:
            return self.get_response(request)
        finally:
            audit.actor_id.reset(token)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if not request.path_info.startswith("/admin/"):
            return None
        name = request.resolver_match.view_name
        user = request.user
        if request.method in SAFE:
            if user.is_authenticated and not user.is_superuser:
                if name not in READ:
                    raise PermissionDenied
                self._check_page_access(user, view_kwargs)
            return None
        allowed = WRITE | (SUPERUSER_WRITE if user.is_superuser else set())
        if name not in allowed:
            raise PermissionDenied
        if name != "wagtailadmin_login" and not user.is_authenticated:
            raise PermissionDenied
        if name.startswith("wagtailadmin_pages:"):
            if not user.is_superuser:
                self._check_page_access(user, view_kwargs)
            if name in {"wagtailadmin_pages:add", "wagtailadmin_pages:edit"}:
                self._check_editor_post(request)
        return None

    @staticmethod
    def _check_page_access(user, kwargs):
        """A page-scoped route needs edit rights on that exact page."""
        page_id = kwargs.get("page_id")
        if page_id is None:
            return
        page = Page.objects.filter(pk=page_id).first()
        if page is None or not page.permissions_for_user(user).can_edit():
            raise PermissionDenied

    @staticmethod
    def _check_editor_post(request):
        for key in request.POST:
            if key.startswith("action-") and key not in EDITOR_ACTIONS:
                raise PermissionDenied
        for key in ("overwrite_revision_id", "go_live_at", "expire_at"):
            if request.POST.get(key):
                raise PermissionDenied

    def process_exception(self, request, exception):
        """A trigger refusal becomes a 403 and leaks no SQL detail."""
        if isinstance(exception, DatabaseError) and "kernelab_guard" in str(exception):
            return HttpResponse("Operation refused by the publication guard.", status=403)
        return None


class CSPReportOnlyMiddleware:
    """Evaluation only: nothing is enforced and no report endpoint is configured."""
    POLICY = "default-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'self'"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response["Content-Security-Policy-Report-Only"] = self.POLICY
        return response
