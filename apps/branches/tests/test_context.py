from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import TestCase

from apps.branches.models import Branch, OrganizationMembershipBranch
from apps.branches.services.context import (
    BranchContext,
    resolve_branch_context,
)
from apps.organizations.models import Organization, OrganizationMembership
from apps.organizations.services.context import resolve_organization_context

User = get_user_model()


class ResolveBranchContextTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="branch-context-user",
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
        self.branch = Branch.objects.create(
            organization=self.organization,
            name="Maadi Branch",
            code="maadi",
        )
        self.assignment = OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.branch,
        )
        self.organization_context = resolve_organization_context(
            user=self.user,
            organization_id=self.organization.pk,
        )

    def test_assigned_active_branch_resolves_to_branch_context(self):
        context = resolve_branch_context(
            organization_context=self.organization_context,
            branch_id=self.branch.pk,
        )

        self.assertIsInstance(context, BranchContext)
        self.assertEqual(context.organization_context, self.organization_context)
        self.assertEqual(context.branch, self.branch)

    def test_unassigned_branch_is_denied(self):
        self.assignment.delete()

        with self.assertRaises(PermissionDenied):
            resolve_branch_context(
                organization_context=self.organization_context,
                branch_id=self.branch.pk,
            )

    def test_foreign_organization_branch_is_denied(self):
        other_organization = Organization.objects.create(
            name="Organization Two",
            slug="organization-two",
        )
        foreign_branch = Branch.objects.create(
            organization=other_organization,
            name="Foreign Branch",
            code="foreign",
        )

        with self.assertRaises(PermissionDenied):
            resolve_branch_context(
                organization_context=self.organization_context,
                branch_id=foreign_branch.pk,
            )

    def test_inactive_branch_is_denied(self):
        self.branch.is_active = False
        self.branch.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            resolve_branch_context(
                organization_context=self.organization_context,
                branch_id=self.branch.pk,
            )

    def test_nonexistent_branch_is_denied(self):
        with self.assertRaises(PermissionDenied):
            resolve_branch_context(
                organization_context=self.organization_context,
                branch_id=999999,
            )

    def test_revoked_membership_after_organization_context_resolution_is_denied(self):
        self.membership.status = OrganizationMembership.Status.REVOKED
        self.membership.save(update_fields=["status"])

        with self.assertRaises(PermissionDenied):
            resolve_branch_context(
                organization_context=self.organization_context,
                branch_id=self.branch.pk,
            )

    def test_inactive_user_after_organization_context_resolution_is_denied(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            resolve_branch_context(
                organization_context=self.organization_context,
                branch_id=self.branch.pk,
            )

    def test_inactive_organization_after_context_resolution_is_denied(self):
        self.organization.is_active = False
        self.organization.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            resolve_branch_context(
                organization_context=self.organization_context,
                branch_id=self.branch.pk,
            )

    def test_removed_assignment_after_context_resolution_is_denied(self):
        self.assignment.delete()

        with self.assertRaises(PermissionDenied):
            resolve_branch_context(
                organization_context=self.organization_context,
                branch_id=self.branch.pk,
            )
