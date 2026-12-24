from dataclasses import dataclass

from django.core.exceptions import PermissionDenied

from apps.organizations.models import Organization, OrganizationMembership


@dataclass(frozen=True)
class OrganizationContext:
    user: object
    organization: Organization
    membership: OrganizationMembership


def resolve_organization_context(
    *,
    user,
    organization_id,
) -> OrganizationContext:
    """
    Resolve an active user's membership in an active organization.

    The organization ID identifies the requested context; it does not
    establish authorization. An active organization membership is required.
    """
    if not getattr(user, "is_authenticated", False):
        raise PermissionDenied

    if not getattr(user, "is_active", False):
        raise PermissionDenied

    membership = (
        OrganizationMembership.objects.select_related(
            "user",
            "organization",
        )
        .filter(
            user=user,
            organization_id=organization_id,
            status=OrganizationMembership.Status.ACTIVE,
            organization__is_active=True,
        )
        .first()
    )

    if membership is None:
        raise PermissionDenied

    return OrganizationContext(
        user=user,
        organization=membership.organization,
        membership=membership,
    )
