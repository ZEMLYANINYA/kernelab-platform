from functools import wraps

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.http import HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST
from wagtail.models import Page, WorkflowState

from . import services


def forbidden_as_403(view):
    """Wagtail turns PermissionDenied into a redirect. A refusal must stay a 403."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        try:
            return view(request, *args, **kwargs)
        except PermissionDenied as exc:
            return HttpResponseForbidden(str(exc) or "Forbidden.", content_type="text/plain")
    return wrapper


def _reviewable(user, page_id):
    page = get_object_or_404(Page, pk=page_id).specific
    if not page.permissions_for_user(user).can_publish():
        raise PermissionDenied
    return page


def review_list(request):
    pages = []
    for state in WorkflowState.objects.filter(status=WorkflowState.STATUS_IN_PROGRESS):
        page = Page.objects.filter(pk=state.object_id).first()
        if page and page.permissions_for_user(request.user).can_publish():
            pages.append(page)
    return render(request, "publication/review_list.html", {"pages": pages})


@require_http_methods(["GET", "POST"])
@forbidden_as_403
def review(request, page_id):
    page = _reviewable(request.user, page_id)
    error = None
    if request.method == "POST":
        data = request.POST
        action = data.get("action")
        try:
            if action == "approve":
                services.approve(page.pk, data.get("revision_id"), request.user.pk)
            elif action == "reject":
                services.reject(page.pk, request.user.pk, data.get("reason"))
            elif action == "break_glass":
                services.break_glass_publish(
                    page.pk, data.get("revision_id"), request.user.pk, data.get("reason"))
            else:
                return HttpResponseBadRequest("Unknown action.")
        except services.Denied as exc:
            error = str(exc)
        except DatabaseError:
            error = "Operation refused by the database guard."
        else:
            messages.success(request, "Done.")
            return redirect("kl_review_list")
        page = _reviewable(request.user, page_id)
    # Show exactly the revision whose id the form will send back.
    revision = page.get_latest_revision()
    draft = revision.as_object() if revision else page
    return render(request, "publication/review.html",
                  {"page": page, "draft": draft, "revision": revision, "error": error},
                  status=403 if error else 200)


@require_POST
@forbidden_as_403
def withdraw(request, page_id):
    page = _reviewable(request.user, page_id)
    services.withdraw(page.pk, request.user.pk, request.POST.get("reason"))
    messages.success(request, "Withdrawn.")
    return redirect("kl_review_list")


@require_POST
@forbidden_as_403
def delete_draft(request, page_id):
    services.break_glass_delete_draft(page_id, request.user.pk, request.POST.get("reason"))
    messages.success(request, "Draft deleted.")
    return redirect("kl_review_list")
