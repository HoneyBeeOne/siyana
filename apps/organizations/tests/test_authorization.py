from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import TestCase

from apps.organizations.models import (
    Organization,
    OrganizationMembership,
    OrganizationMembershipRole,
    OrganizationPermission,
    OrganizationRole,
    OrganizationRolePermission,
)
from apps.organizations.services.authorization import require_organization_permission
from apps.organizations.services.context import resolve_organization_context

User = get_user_model()


class RequireOrganizationPermissionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="authorization-user",
            password="test-password",
        )

        self.organization = Organization.objects.create(
            name="Organization One",
            slug="organization-one",
        )

        self.membership = OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
            status=OrganizationMembership.Status.ACTIVE,
        )

        self.permission, _ = OrganizationPermission.objects.get_or_create(
            code="repairs.inspect",
            defaults={"name": "Inspect repairs"},
        )

        self.role = OrganizationRole.objects.create(
            organization=self.organization,
            name="Inspector",
            code="inspector",
        )

        OrganizationRolePermission.objects.create(
            role=self.role,
            permission=self.permission,
        )

        OrganizationMembershipRole.objects.create(
            membership=self.membership,
            role=self.role,
        )

        self.context = resolve_organization_context(
            user=self.user,
            organization_id=self.organization.pk,
        )

    def test_assigned_permission_is_granted(self):
        require_organization_permission(
            context=self.context,
            permission_code="repairs.inspect",
        )

    def test_missing_permission_is_denied(self):
        with self.assertRaises(PermissionDenied):
            require_organization_permission(
                context=self.context,
                permission_code="repairs.execute",
            )

    def test_permission_from_unassigned_role_is_denied(self):
        another_permission = OrganizationPermission.objects.create(
            code="repairs.execute",
            name="Execute repairs",
        )

        another_role = OrganizationRole.objects.create(
            organization=self.organization,
            name="Technician",
            code="technician",
        )

        OrganizationRolePermission.objects.create(
            role=another_role,
            permission=another_permission,
        )

        with self.assertRaises(PermissionDenied):
            require_organization_permission(
                context=self.context,
                permission_code="repairs.execute",
            )

    def test_permission_from_inactive_role_is_denied(self):
        self.role.is_active = False
        self.role.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            require_organization_permission(
                context=self.context,
                permission_code="repairs.inspect",
            )

    def test_permission_from_another_organization_is_denied(self):
        another_organization = Organization.objects.create(
            name="Organization Two",
            slug="organization-two",
        )

        foreign_permission = OrganizationPermission.objects.create(
            code="repairs.foreign_inspect",
            name="Foreign organization inspection",
        )

        foreign_role = OrganizationRole.objects.create(
            organization=another_organization,
            name="Foreign Inspector",
            code="foreign-inspector",
        )

        OrganizationRolePermission.objects.create(
            role=foreign_role,
            permission=foreign_permission,
        )

        # Deliberately bypass model validation to test the authorization
        # boundary against inconsistent database records.
        OrganizationMembershipRole.objects.create(
            membership=self.membership,
            role=foreign_role,
        )

        with self.assertRaises(PermissionDenied):
            require_organization_permission(
                context=self.context,
                permission_code="repairs.foreign_inspect",
            )

    def test_permissions_from_multiple_assigned_roles_are_combined(self):
        execution_permission = OrganizationPermission.objects.create(
            code="repairs.execute",
            name="Execute repairs",
        )

        technician_role = OrganizationRole.objects.create(
            organization=self.organization,
            name="Technician",
            code="technician",
        )

        OrganizationRolePermission.objects.create(
            role=technician_role,
            permission=execution_permission,
        )

        OrganizationMembershipRole.objects.create(
            membership=self.membership,
            role=technician_role,
        )

        require_organization_permission(
            context=self.context,
            permission_code="repairs.execute",
        )

    def test_revoked_membership_after_context_resolution_is_denied(self):
        self.membership.status = OrganizationMembership.Status.REVOKED
        self.membership.save(update_fields=["status"])

        with self.assertRaises(PermissionDenied):
            require_organization_permission(
                context=self.context,
                permission_code="repairs.inspect",
            )

    def test_inactive_membership_after_context_resolution_is_denied(self):
        self.membership.status = OrganizationMembership.Status.INACTIVE
        self.membership.save(update_fields=["status"])

        with self.assertRaises(PermissionDenied):
            require_organization_permission(
                context=self.context,
                permission_code="repairs.inspect",
            )

    def test_inactive_user_after_context_resolution_is_denied(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            require_organization_permission(
                context=self.context,
                permission_code="repairs.inspect",
            )

    def test_inactive_organization_after_context_resolution_is_denied(self):
        self.organization.is_active = False
        self.organization.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            require_organization_permission(
                context=self.context,
                permission_code="repairs.inspect",
            )

    def test_superuser_without_assigned_permission_is_denied(self):
        superuser = User.objects.create_superuser(
            username="authorization-superuser",
            password="test-password",
        )

        superuser_membership = OrganizationMembership.objects.create(
            user=superuser,
            organization=self.organization,
            status=OrganizationMembership.Status.ACTIVE,
        )

        superuser_context = resolve_organization_context(
            user=superuser,
            organization_id=self.organization.pk,
        )

        self.assertEqual(superuser_context.membership, superuser_membership)

        with self.assertRaises(PermissionDenied):
            require_organization_permission(
                context=superuser_context,
                permission_code="repairs.inspect",
            )
