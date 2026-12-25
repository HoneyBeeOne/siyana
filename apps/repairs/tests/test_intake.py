from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.branches.models import Branch, OrganizationMembershipBranch
from apps.branches.services.context import resolve_branch_context
from apps.customers.models import Customer
from apps.devices.models import Device
from apps.organizations.models import (
    Organization,
    OrganizationMembership,
    OrganizationMembershipRole,
    OrganizationPermission,
    OrganizationRole,
    OrganizationRolePermission,
)
from apps.organizations.services.context import resolve_organization_context
from apps.repairs.models import RepairOrder
from apps.repairs.services import create_repair_order_intake

User = get_user_model()


class RepairOrderIntakeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="intake-user", password="test-password")
        self.organization = Organization.objects.create(
            name="Organization One", slug="organization-one"
        )
        self.other_organization = Organization.objects.create(
            name="Organization Two", slug="organization-two"
        )
        self.membership = OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
            status=OrganizationMembership.Status.ACTIVE,
        )
        self.branch = Branch.objects.create(
            organization=self.organization, name="Maadi", code="maadi"
        )
        OrganizationMembershipBranch.objects.create(membership=self.membership, branch=self.branch)
        permission = OrganizationPermission.objects.create(
            code="repairs.intake.create", name="Create repair order intake"
        )
        role = OrganizationRole.objects.create(
            organization=self.organization, name="Intake Agent", code="intake-agent"
        )
        OrganizationRolePermission.objects.create(role=role, permission=permission)
        OrganizationMembershipRole.objects.create(membership=self.membership, role=role)
        self.organization_context = resolve_organization_context(
            user=self.user, organization_id=self.organization.pk
        )
        self.branch_context = resolve_branch_context(
            organization_context=self.organization_context, branch_id=self.branch.pk
        )

    def create_intake(self, **overrides):
        values = {
            "branch_context": self.branch_context,
            "customer_name": "Customer One",
            "customer_phone_number": "+201000000001",
            "manufacturer": "Apple",
            "device_model": "iPhone 15",
            "imei": "123456789012345",
            "customer_reported_issue": "Screen is damaged",
        }
        values.update(overrides)
        return create_repair_order_intake(**values)

    def test_creates_customer_device_order_and_audit_event(self):
        received_at = timezone.now()
        order = self.create_intake(received_at=received_at, correlation_id="intake-request-1")
        self.assertEqual(Customer.objects.count(), 1)
        self.assertEqual(Device.objects.count(), 1)
        self.assertEqual(RepairOrder.objects.count(), 1)
        self.assertEqual(order.customer.display_name, "Customer One")
        self.assertEqual(order.device.model_name, "iPhone 15")
        self.assertEqual(order.registration_branch, self.branch)
        self.assertEqual(order.operational_branch, self.branch)
        self.assertEqual(order.received_at, received_at)

        event = AuditEvent.objects.get(entity_type="repair_order", entity_id=str(order.pk))
        self.assertEqual(event.action, "repair_order.intake_created")
        self.assertEqual(event.actor, self.user)
        self.assertEqual(event.organization, self.organization)
        self.assertEqual(event.branch, self.branch)
        self.assertEqual(event.correlation_id, "intake-request-1")
        self.assertEqual(
            event.details,
            {
                "customer_id": order.customer_id,
                "device_id": order.device_id,
                "customer_created": True,
                "device_created": True,
                "registration_branch_id": self.branch.pk,
            },
        )
        self.assertNotIn("imei", event.details)

    def test_can_use_existing_customer_and_device(self):
        customer = Customer.objects.create(
            organization=self.organization,
            display_name="Existing Customer",
            phone_number="+201000000002",
        )
        device = Device.objects.create(
            organization=self.organization,
            customer=customer,
            manufacturer="Samsung",
            model_name="Galaxy S24",
        )
        order = self.create_intake(
            customer_id=customer.pk,
            customer_name=None,
            customer_phone_number=customer.phone_number,
            device_id=device.pk,
            manufacturer="",
            device_model=None,
            imei="",
        )
        self.assertEqual(order.customer, customer)
        self.assertEqual(order.device, device)
        self.assertEqual(Customer.objects.count(), 1)
        self.assertEqual(Device.objects.count(), 1)
        event = AuditEvent.objects.get(entity_id=str(order.pk))
        self.assertFalse(event.details["customer_created"])
        self.assertFalse(event.details["device_created"])

    def test_can_create_new_device_for_existing_customer(self):
        customer = Customer.objects.create(
            organization=self.organization,
            display_name="Existing Customer",
            phone_number="+201000000002",
        )
        order = self.create_intake(
            customer_id=customer.pk,
            customer_name=None,
            customer_phone_number=customer.phone_number,
        )
        self.assertEqual(order.customer, customer)
        self.assertEqual(order.device.customer, customer)
        self.assertEqual(Customer.objects.count(), 1)
        self.assertEqual(Device.objects.count(), 1)

    def test_requires_intake_permission(self):
        self.membership.role_assignments.all().delete()
        with self.assertRaises(PermissionDenied):
            self.create_intake()
        self.assertEqual(Customer.objects.count(), 0)
        self.assertEqual(Device.objects.count(), 0)
        self.assertEqual(RepairOrder.objects.count(), 0)

    def test_requires_access_to_registration_branch(self):
        self.membership.branch_assignments.all().delete()
        with self.assertRaises(PermissionDenied):
            self.create_intake()
        self.assertEqual(Customer.objects.count(), 0)

    def test_rejects_customer_from_another_organization(self):
        foreign_customer = Customer.objects.create(
            organization=self.other_organization,
            display_name="Foreign Customer",
            phone_number="+201000000003",
        )
        with self.assertRaises(PermissionDenied):
            self.create_intake(
                customer_id=foreign_customer.pk,
                customer_name=None,
                customer_phone_number=None,
            )
        self.assertEqual(RepairOrder.objects.count(), 0)

    def test_rejects_device_from_another_organization(self):
        foreign_customer = Customer.objects.create(
            organization=self.other_organization,
            display_name="Foreign Customer",
            phone_number="+201000000003",
        )
        foreign_device = Device.objects.create(
            organization=self.other_organization,
            customer=foreign_customer,
            model_name="Foreign Phone",
        )
        local_customer = Customer.objects.create(
            organization=self.organization,
            display_name="Local Customer",
            phone_number="+201000000004",
        )
        with self.assertRaises(PermissionDenied):
            self.create_intake(
                customer_id=local_customer.pk,
                customer_name=None,
                customer_phone_number=local_customer.phone_number,
                device_id=foreign_device.pk,
                manufacturer="",
                device_model=None,
                imei="",
            )
        self.assertEqual(RepairOrder.objects.count(), 0)

    def test_rejects_device_registered_to_a_different_customer(self):
        customer = Customer.objects.create(
            organization=self.organization,
            display_name="Customer Two",
            phone_number="+201000000005",
        )
        other_customer = Customer.objects.create(
            organization=self.organization,
            display_name="Customer Three",
            phone_number="+201000000006",
        )
        device = Device.objects.create(
            organization=self.organization,
            customer=other_customer,
            model_name="Pixel 8",
        )
        with self.assertRaises(PermissionDenied):
            self.create_intake(
                customer_id=customer.pk,
                customer_name=None,
                customer_phone_number=customer.phone_number,
                device_id=device.pk,
                manufacturer="",
                device_model=None,
                imei="",
            )

    def test_rejects_existing_customer_when_mobile_number_does_not_match(self):
        customer = Customer.objects.create(
            organization=self.organization,
            display_name="Existing Customer",
            phone_number="+201000000011",
        )
        with self.assertRaises(ValidationError):
            self.create_intake(
                customer_id=customer.pk,
                customer_name=None,
                customer_phone_number="+201000000012",
            )
        self.assertEqual(RepairOrder.objects.count(), 0)

    def test_rejects_ambiguous_customer_input(self):
        with self.assertRaises(ValidationError):
            self.create_intake(customer_id=1)

    def test_rejects_ambiguous_device_input(self):
        with self.assertRaises(ValidationError):
            self.create_intake(device_id=1)

    def test_requires_customer_identity_for_new_customer(self):
        with self.assertRaises(ValidationError):
            self.create_intake(customer_name="", customer_phone_number="")

    def test_requires_device_model_for_new_device(self):
        with self.assertRaises(ValidationError):
            self.create_intake(device_model="")

    def test_requires_customer_reported_issue(self):
        with self.assertRaises(ValidationError):
            self.create_intake(customer_reported_issue="  ")

    def test_audit_failure_rolls_back_all_intake_records(self):
        with patch(
            "apps.repairs.services.intake.record_audit_event",
            side_effect=RuntimeError("Audit storage unavailable"),
        ):
            with self.assertRaises(RuntimeError):
                self.create_intake()
        self.assertEqual(Customer.objects.count(), 0)
        self.assertEqual(Device.objects.count(), 0)
        self.assertEqual(RepairOrder.objects.count(), 0)
        self.assertEqual(AuditEvent.objects.count(), 0)

    def test_inactive_membership_after_context_resolution_is_denied(self):
        self.membership.status = OrganizationMembership.Status.REVOKED
        self.membership.save(update_fields=["status"])
        with self.assertRaises(PermissionDenied):
            self.create_intake()
        self.assertEqual(Customer.objects.count(), 0)
