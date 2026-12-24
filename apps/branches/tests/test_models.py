from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.branches.models import Branch, OrganizationMembershipBranch
from apps.organizations.models import Organization, OrganizationMembership

User = get_user_model()


class BranchModelTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="Organization One")

    def test_branch_creation(self):
        branch = Branch.objects.create(
            organization=self.organization,
            name="Maadi Branch",
            code="maadi",
            address="Maadi, Cairo",
        )

        self.assertEqual(branch.organization, self.organization)
        self.assertTrue(branch.is_active)

    def test_branch_code_is_unique_within_organization(self):
        Branch.objects.create(
            organization=self.organization,
            name="First Branch",
            code="main",
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Branch.objects.create(
                    organization=self.organization,
                    name="Second Branch",
                    code="main",
                )

    def test_same_branch_code_is_allowed_in_different_organizations(self):
        other_organization = Organization.objects.create(name="Organization Two")

        first_branch = Branch.objects.create(
            organization=self.organization,
            name="Main Branch",
            code="main",
        )
        second_branch = Branch.objects.create(
            organization=other_organization,
            name="Main Branch",
            code="main",
        )

        self.assertNotEqual(first_branch.pk, second_branch.pk)


class OrganizationMembershipBranchModelTests(TestCase):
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
        self.branch = Branch.objects.create(
            organization=self.organization,
            name="Maadi Branch",
            code="maadi",
        )

    def test_membership_can_be_assigned_to_multiple_branches(self):
        second_branch = Branch.objects.create(
            organization=self.organization,
            name="Nasr City Branch",
            code="nasr-city",
        )

        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.branch,
        )
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=second_branch,
        )

        self.assertEqual(self.membership.branch_assignments.count(), 2)

    def test_duplicate_membership_branch_assignment_is_rejected(self):
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.branch,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                OrganizationMembershipBranch.objects.create(
                    membership=self.membership,
                    branch=self.branch,
                )

    def test_membership_cannot_be_assigned_to_foreign_organization_branch(self):
        foreign_branch = Branch.objects.create(
            organization=self.other_organization,
            name="Foreign Branch",
            code="foreign",
        )
        assignment = OrganizationMembershipBranch(
            membership=self.membership,
            branch=foreign_branch,
        )

        with self.assertRaises(ValidationError):
            assignment.full_clean()

    def test_branch_access_scope_can_be_organization_wide(self):
        self.membership.branch_access_scope = (
            OrganizationMembership.BranchAccessScope.ORGANIZATION_WIDE
        )
        self.membership.save(update_fields=["branch_access_scope"])

        self.membership.refresh_from_db()

        self.assertEqual(
            self.membership.branch_access_scope,
            OrganizationMembership.BranchAccessScope.ORGANIZATION_WIDE,
        )
