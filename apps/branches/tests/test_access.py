from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import TestCase

from apps.branches.models import Branch, OrganizationMembershipBranch
from apps.branches.services.access import require_branch_access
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


class RequireBranchAccessTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="branch-access-user",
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
        self.context = resolve_organization_context(
            user=self.user,
            organization_id=self.organization.pk,
        )

    def grant_permission(self, permission_code):
        permission = OrganizationPermission.objects.create(
            code=permission_code,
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

    def test_assigned_branch_is_accessible(self):
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.branch,
        )

        require_branch_access(
            context=self.context,
            branch_id=self.branch.pk,
        )

    def test_unassigned_branch_is_denied(self):
        with self.assertRaises(PermissionDenied):
            require_branch_access(
                context=self.context,
                branch_id=self.branch.pk,
            )

    def test_assignment_to_another_branch_does_not_grant_access(self):
        another_branch = Branch.objects.create(
            organization=self.organization,
            name="Nasr City Branch",
            code="nasr-city",
        )
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=another_branch,
        )

        with self.assertRaises(PermissionDenied):
            require_branch_access(
                context=self.context,
                branch_id=self.branch.pk,
            )

    def test_branch_from_another_organization_is_denied(self):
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
            require_branch_access(
                context=self.context,
                branch_id=foreign_branch.pk,
            )

    def test_inactive_branch_is_denied(self):
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.branch,
        )
        self.branch.is_active = False
        self.branch.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            require_branch_access(
                context=self.context,
                branch_id=self.branch.pk,
            )

    def test_nonexistent_branch_is_denied(self):
        with self.assertRaises(PermissionDenied):
            require_branch_access(
                context=self.context,
                branch_id=999999,
            )

    def test_inactive_organization_is_denied(self):
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.branch,
        )
        self.organization.is_active = False
        self.organization.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            require_branch_access(
                context=self.context,
                branch_id=self.branch.pk,
            )

    def test_revoked_membership_after_context_resolution_is_denied(self):
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.branch,
        )
        self.membership.status = OrganizationMembership.Status.REVOKED
        self.membership.save(update_fields=["status"])

        with self.assertRaises(PermissionDenied):
            require_branch_access(
                context=self.context,
                branch_id=self.branch.pk,
            )

    def test_inactive_user_after_context_resolution_is_denied(self):
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.branch,
        )
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            require_branch_access(
                context=self.context,
                branch_id=self.branch.pk,
            )

    def test_removed_assignment_after_context_resolution_is_denied(self):
        assignment = OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.branch,
        )
        assignment.delete()

        with self.assertRaises(PermissionDenied):
            require_branch_access(
                context=self.context,
                branch_id=self.branch.pk,
            )

    def test_organization_wide_scope_without_permission_is_denied(self):
        self.membership.branch_access_scope = (
            OrganizationMembership.BranchAccessScope.ORGANIZATION_WIDE
        )
        self.membership.save(update_fields=["branch_access_scope"])

        with self.assertRaises(PermissionDenied):
            require_branch_access(
                context=self.context,
                branch_id=self.branch.pk,
            )

    def test_organization_wide_scope_with_permission_is_granted(self):
        self.membership.branch_access_scope = (
            OrganizationMembership.BranchAccessScope.ORGANIZATION_WIDE
        )
        self.membership.save(update_fields=["branch_access_scope"])
        self.grant_permission("branches.access_all")

        require_branch_access(
            context=self.context,
            branch_id=self.branch.pk,
        )

    def test_organization_wide_permission_without_scope_is_denied(self):
        self.grant_permission("branches.access_all")

        with self.assertRaises(PermissionDenied):
            require_branch_access(
                context=self.context,
                branch_id=self.branch.pk,
            )

    def test_organization_wide_permission_does_not_grant_access_to_foreign_branch(
        self,
    ):
        self.membership.branch_access_scope = (
            OrganizationMembership.BranchAccessScope.ORGANIZATION_WIDE
        )
        self.membership.save(update_fields=["branch_access_scope"])
        self.grant_permission("branches.access_all")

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
            require_branch_access(
                context=self.context,
                branch_id=foreign_branch.pk,
            )

    def test_inactive_role_does_not_grant_organization_wide_access(self):
        self.membership.branch_access_scope = (
            OrganizationMembership.BranchAccessScope.ORGANIZATION_WIDE
        )
        self.membership.save(update_fields=["branch_access_scope"])
        self.grant_permission("branches.access_all")
        role = OrganizationRole.objects.get(
            organization=self.organization,
            code="branch-administrator",
        )
        role.is_active = False
        role.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            require_branch_access(
                context=self.context,
                branch_id=self.branch.pk,
            )
