"""WAGTAIL_FINISH_WORKFLOW_ACTION. Wagtail imports it while its models load,
so this module must not import anything from Wagtail at module level."""


def finish_workflow(state, user=None):
    from .services import finish_approved
    finish_approved(state, user)
