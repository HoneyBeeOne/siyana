from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.organizations.models import (
    Organization,
    OrganizationMembership,
    OrganizationMembershipRole,
    OrganizationPermission,
    OrganizationRole,
    OrganizationRolePermission,
)

User = get_user_model()


class OrganizationModelTests(TestCase):
    def test_organization_generates_slug_from_name(self):
        organization = Organization.objects.create(name="Cairo Repair Center")

        self.assertEqual(organization.slug, "cairo-repair-center")
        self.assertTrue(organization.is_active)

    def test_organization_slug_is_unique(self):
        Organization.objects.create(name="First", slug="repair-center")

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Organization.objects.create(name="Second", slug="repair-center")


class OrganizationMembershipModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="employee",
            password="test-password",
        )
        self.organization = Organization.objects.create(name="Organization One")

    def test_membership_defaults(self):
        membership = OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
        )

        self.assertEqual(membership.status, OrganizationMembership.Status.PENDING)
        self.assertEqual(
            membership.branch_access_scope,
            OrganizationMembership.BranchAccessScope.ASSIGNED_BRANCHES,
        )

    def test_user_can_belong_to_multiple_organizations(self):
        second_organization = Organization.objects.create(name="Organization Two")

        first_membership = OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
        )
        second_membership = OrganizationMembership.objects.create(
            user=self.user,
            organization=second_organization,
        )

        self.assertNotEqual(first_membership.pk, second_membership.pk)
        self.assertEqual(self.user.organization_memberships.count(), 2)

    def test_duplicate_user_organization_membership_is_rejected(self):
        OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                OrganizationMembership.objects.create(
                    user=self.user,
                    organization=self.organization,
                )


class OrganizationAuthorizationModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="employee",
            password="test-password",
        )
        self.organization = Organization.objects.create(name="Organization One")
        self.other_organization = Organization.objects.create(name="Organization Two")
        self.membership = OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
            status=OrganizationMembership.Status.ACTIVE,
        )
        self.role = OrganizationRole.objects.create(
            organization=self.organization,
            name="Technician",
            code="technician",
        )

    def test_role_code_is_unique_within_organization(self):
        OrganizationRole.objects.create(
            organization=self.other_organization,
            name="Technician",
            code="technician",
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                OrganizationRole.objects.create(
                    organization=self.organization,
                    name="Another Technician",
                    code="technician",
                )

    def test_membership_can_have_multiple_roles(self):
        second_role = OrganizationRole.objects.create(
            organization=self.organization,
            name="Inspector",
            code="inspector",
        )

        OrganizationMembershipRole.objects.create(
            membership=self.membership,
            role=self.role,
        )
        OrganizationMembershipRole.objects.create(
            membership=self.membership,
            role=second_role,
        )

        self.assertEqual(self.membership.role_assignments.count(), 2)

    def test_duplicate_membership_role_is_rejected(self):
        OrganizationMembershipRole.objects.create(
            membership=self.membership,
            role=self.role,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                OrganizationMembershipRole.objects.create(
                    membership=self.membership,
                    role=self.role,
                )

    def test_membership_cannot_receive_role_from_another_organization(self):
        foreign_role = OrganizationRole.objects.create(
            organization=self.other_organization,
            name="Manager",
            code="manager",
        )
        assignment = OrganizationMembershipRole(
            membership=self.membership,
            role=foreign_role,
        )

        with self.assertRaises(ValidationError):
            assignment.full_clean()

    def test_role_can_receive_platform_permissions(self):
        permission, _ = OrganizationPermission.objects.get_or_create(
            code="repairs.inspect",
            defaults={"name": "Inspect repairs"},
        )

        assignment = OrganizationRolePermission.objects.create(
            role=self.role,
            permission=permission,
        )

        self.assertEqual(assignment.role, self.role)
        self.assertEqual(assignment.permission, permission)
        self.assertTrue(self.role.permissions.filter(pk=permission.pk).exists())

    def test_duplicate_role_permission_is_rejected(self):
        permission, _ = OrganizationPermission.objects.get_or_create(
            code="repairs.inspect",
            defaults={"name": "Inspect repairs"},
        )
        OrganizationRolePermission.objects.create(
            role=self.role,
            permission=permission,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                OrganizationRolePermission.objects.create(
                    role=self.role,
                    permission=permission,
                )
