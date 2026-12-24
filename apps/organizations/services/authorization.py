from django.core.exceptions import PermissionDenied

from apps.organizations.models import (
    OrganizationMembership,
    OrganizationMembershipRole,
)
from apps.organizations.services.context import OrganizationContext


def require_organization_permission(
    *,
    context: OrganizationContext,
    permission_code: str,
) -> None:
    """
    Require an active organization membership to hold a permission.

    The permission must come from an active role assigned to this
    membership, and that role must belong to the context's organization.
    """
    has_permission = OrganizationMembershipRole.objects.filter(
        membership__pk=context.membership.pk,
        membership__user=context.user,
        membership__organization=context.organization,
        membership__status=OrganizationMembership.Status.ACTIVE,
        membership__user__is_active=True,
        membership__organization__is_active=True,
        role__organization=context.organization,
        role__is_active=True,
        role__permission_assignments__permission__code=permission_code,
    ).exists()

    if not has_permission:
        raise PermissionDenied
