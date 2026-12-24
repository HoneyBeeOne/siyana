from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import TestCase

from apps.organizations.models import Organization, OrganizationMembership
from apps.organizations.services.context import resolve_organization_context

User = get_user_model()


class ResolveOrganizationContextTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="context-user",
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

    def test_active_member_can_resolve_organization_context(self):
        context = resolve_organization_context(
            user=self.user,
            organization_id=self.organization.pk,
        )

        self.assertEqual(context.user, self.user)
        self.assertEqual(context.organization, self.organization)
        self.assertEqual(context.membership, self.membership)

    def test_anonymous_user_is_denied(self):
        from django.contrib.auth.models import AnonymousUser

        with self.assertRaises(PermissionDenied):
            resolve_organization_context(
                user=AnonymousUser(),
                organization_id=self.organization.pk,
            )

    def test_inactive_user_is_denied(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            resolve_organization_context(
                user=self.user,
                organization_id=self.organization.pk,
            )

    def test_inactive_organization_is_denied(self):
        self.organization.is_active = False
        self.organization.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            resolve_organization_context(
                user=self.user,
                organization_id=self.organization.pk,
            )

    def test_pending_membership_is_denied(self):
        self.membership.status = OrganizationMembership.Status.PENDING
        self.membership.save(update_fields=["status"])

        with self.assertRaises(PermissionDenied):
            resolve_organization_context(
                user=self.user,
                organization_id=self.organization.pk,
            )

    def test_inactive_membership_is_denied(self):
        self.membership.status = OrganizationMembership.Status.INACTIVE
        self.membership.save(update_fields=["status"])

        with self.assertRaises(PermissionDenied):
            resolve_organization_context(
                user=self.user,
                organization_id=self.organization.pk,
            )

    def test_revoked_membership_is_denied(self):
        self.membership.status = OrganizationMembership.Status.REVOKED
        self.membership.save(update_fields=["status"])

        with self.assertRaises(PermissionDenied):
            resolve_organization_context(
                user=self.user,
                organization_id=self.organization.pk,
            )

    def test_user_cannot_resolve_another_organizations_context(self):
        another_organization = Organization.objects.create(
            name="Organization Two",
            slug="organization-two",
        )

        with self.assertRaises(PermissionDenied):
            resolve_organization_context(
                user=self.user,
                organization_id=another_organization.pk,
            )

    def test_user_can_resolve_each_of_multiple_organizations(self):
        another_organization = Organization.objects.create(
            name="Organization Two",
            slug="organization-two",
        )

        OrganizationMembership.objects.create(
            user=self.user,
            organization=another_organization,
            status=OrganizationMembership.Status.ACTIVE,
        )

        first_context = resolve_organization_context(
            user=self.user,
            organization_id=self.organization.pk,
        )
        second_context = resolve_organization_context(
            user=self.user,
            organization_id=another_organization.pk,
        )

        self.assertEqual(first_context.organization, self.organization)
        self.assertEqual(second_context.organization, another_organization)
        self.assertEqual(first_context.membership.user, second_context.membership.user)
        self.assertNotEqual(first_context.membership, second_context.membership)

    def test_nonexistent_organization_is_denied(self):
        with self.assertRaises(PermissionDenied):
            resolve_organization_context(
                user=self.user,
                organization_id=999999,
            )

    def test_superuser_without_membership_is_denied(self):
        superuser = User.objects.create_superuser(
            username="platform-superuser",
            password="test-password",
        )

        with self.assertRaises(PermissionDenied):
            resolve_organization_context(
                user=superuser,
                organization_id=self.organization.pk,
            )
