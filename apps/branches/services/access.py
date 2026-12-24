from django.core.exceptions import PermissionDenied

from apps.branches.models import Branch
from apps.organizations.models import OrganizationMembership
from apps.organizations.services.authorization import require_organization_permission
from apps.organizations.services.context import OrganizationContext


def get_accessible_branches_queryset(
    *,
    context: OrganizationContext,
):
    """
    Return active branches accessible to the current organization membership.

    Assigned-branch memberships see only explicitly assigned branches.
    Organization-wide memberships additionally need branches.access_all.
    Current membership and organization state are checked from the database.
    """
    membership_scope = (
        OrganizationMembership.objects.filter(
            pk=context.membership.pk,
            user=context.user,
            organization=context.organization,
            status=OrganizationMembership.Status.ACTIVE,
            user__is_active=True,
            organization__is_active=True,
        )
        .values_list("branch_access_scope", flat=True)
        .first()
    )

    if membership_scope is None:
        raise PermissionDenied

    branches = Branch.objects.filter(
        organization_id=context.organization.pk,
        organization__is_active=True,
        is_active=True,
    )

    if membership_scope == OrganizationMembership.BranchAccessScope.ASSIGNED_BRANCHES:
        return branches.filter(
            membership_assignments__membership_id=context.membership.pk,
            membership_assignments__membership__status=OrganizationMembership.Status.ACTIVE,
            membership_assignments__membership__user__is_active=True,
        ).distinct()

    if membership_scope == OrganizationMembership.BranchAccessScope.ORGANIZATION_WIDE:
        require_organization_permission(
            context=context,
            permission_code="branches.access_all",
        )
        return branches

    raise PermissionDenied


def require_branch_access(
    *,
    context: OrganizationContext,
    branch_id,
) -> None:
    """
    Require the current membership to have access to an active branch.

    Branch access is limited to the context organization. Memberships with
    assigned-branch scope need an explicit assignment. Organization-wide
    scope additionally requires the branches.access_all permission.
    """
    if not get_accessible_branches_queryset(context=context).filter(pk=branch_id).exists():
        raise PermissionDenied
