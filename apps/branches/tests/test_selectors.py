from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import TestCase

from apps.branches.models import Branch, OrganizationMembershipBranch
from apps.branches.selectors.branches import (
    get_accessible_branch,
    get_accessible_branches,
)
from apps.organizations.models import (
    Organization,
    OrganizationMembership,
    OrganizationMembershipRole,
    OrganizationPermission,
    OrganizationRole,
    OrganizationRolePermission,
)
from apps.organizations.services.context import resolve_organization_context

User = get_user_model()


class BranchSelectorTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="branch-selector-user",
            password="test-password",
        )
        self.organization = Organization.objects.create(
            name="Selector Organization",
            slug="selector-organization",
        )
        self.membership = OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
            status=OrganizationMembership.Status.ACTIVE,
        )
        self.first_branch = Branch.objects.create(
            organization=self.organization,
            name="Maadi Branch",
            code="maadi",
        )
        self.second_branch = Branch.objects.create(
            organization=self.organization,
            name="Nasr City Branch",
            code="nasr-city",
        )
        self.context = resolve_organization_context(
            user=self.user,
            organization_id=self.organization.pk,
        )

    def grant_access_all_permission(self):
        permission = OrganizationPermission.objects.create(
            code="branches.access_all",
            name="Access all branches",
        )
        role = OrganizationRole.objects.create(
            organization=self.organization,
            name="Branch Administrator",
            code="branch-administrator",
        )
        OrganizationRolePermission.objects.create(
            role=role,
            permission=permission,
        )
        OrganizationMembershipRole.objects.create(
            membership=self.membership,
            role=role,
        )

    def test_list_returns_only_explicitly_assigned_branches(self):
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.first_branch,
        )

        branches = get_accessible_branches(context=self.context)

        self.assertEqual(list(branches), [self.first_branch])

    def test_list_excludes_inactive_assigned_branches(self):
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.first_branch,
        )
        self.first_branch.is_active = False
        self.first_branch.save(update_fields=["is_active"])

        self.assertEqual(get_accessible_branches(context=self.context), [])

    def test_list_excludes_branches_from_other_organizations(self):
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.first_branch,
        )
        other_organization = Organization.objects.create(
            name="Other Organization",
            slug="other-organization",
        )
        Branch.objects.create(
            organization=other_organization,
            name="Foreign Branch",
            code="foreign",
        )

        branches = get_accessible_branches(context=self.context)

        self.assertEqual(list(branches), [self.first_branch])

    def test_list_returns_all_active_organization_branches_with_scope_and_permission(
        self,
    ):
        self.membership.branch_access_scope = (
            OrganizationMembership.BranchAccessScope.ORGANIZATION_WIDE
        )
        self.membership.save(update_fields=["branch_access_scope"])
        self.grant_access_all_permission()

        branches = get_accessible_branches(context=self.context)

        self.assertCountEqual(
            list(branches),
            [self.first_branch, self.second_branch],
        )

    def test_list_denies_organization_wide_scope_without_permission(self):
        self.membership.branch_access_scope = (
            OrganizationMembership.BranchAccessScope.ORGANIZATION_WIDE
        )
        self.membership.save(update_fields=["branch_access_scope"])

        with self.assertRaises(PermissionDenied):
            get_accessible_branches(context=self.context)

    def test_list_denies_revoked_membership_after_context_resolution(self):
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.first_branch,
        )
        self.membership.status = OrganizationMembership.Status.REVOKED
        self.membership.save(update_fields=["status"])

        with self.assertRaises(PermissionDenied):
            get_accessible_branches(context=self.context)

    def test_single_selector_returns_an_accessible_branch(self):
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.first_branch,
        )

        branch = get_accessible_branch(
            context=self.context,
            branch_id=self.first_branch.pk,
        )

        self.assertEqual(branch, self.first_branch)

    def test_single_selector_denies_an_unassigned_branch(self):
        with self.assertRaises(PermissionDenied):
            get_accessible_branch(
                context=self.context,
                branch_id=self.first_branch.pk,
            )

    def test_single_selector_denies_foreign_branch(self):
        other_organization = Organization.objects.create(
            name="Other Organization",
            slug="other-organization",
        )
        foreign_branch = Branch.objects.create(
            organization=other_organization,
            name="Foreign Branch",
            code="foreign",
        )

        with self.assertRaises(PermissionDenied):
            get_accessible_branch(
                context=self.context,
                branch_id=foreign_branch.pk,
            )

    def test_single_selector_denies_nonexistent_branch(self):
        with self.assertRaises(PermissionDenied):
            get_accessible_branch(
                context=self.context,
                branch_id=999999,
            )
