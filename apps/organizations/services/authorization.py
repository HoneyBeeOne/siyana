from django.core.exceptions import PermissionDenied

from apps.organizations.models import OrganizationMembership, OrganizationMembershipRole
from apps.organizations.services.context import OrganizationContext


def has_organization_permission(*, context: OrganizationContext, permission_code: str) -> bool:
    return OrganizationMembershipRole.objects.filter(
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


def require_organization_permission(*, context: OrganizationContext, permission_code: str) -> None:
    if not has_organization_permission(context=context, permission_code=permission_code):
        raise PermissionDenied
