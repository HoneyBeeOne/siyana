from django.core.exceptions import PermissionDenied

from apps.branches.models import Branch
from apps.branches.services.access import get_accessible_branches_queryset
from apps.organizations.services.context import OrganizationContext


def get_accessible_branches(*, context: OrganizationContext) -> list[Branch]:
    """
    Return the branches visible in the current organization context.

    Evaluate the queryset here so authorization is checked as part of the
    retrieval operation rather than deferred to a later queryset evaluation.
    """
    return list(get_accessible_branches_queryset(context=context))


def get_accessible_branch(
    *,
    context: OrganizationContext,
    branch_id,
) -> Branch:
    """
    Retrieve one accessible branch or raise PermissionDenied.

    Inaccessible, inactive, nonexistent, and foreign-organization branches
    deliberately produce the same result.
    """
    try:
        return get_accessible_branches_queryset(context=context).get(pk=branch_id)
    except Branch.DoesNotExist as error:
        raise PermissionDenied from error
