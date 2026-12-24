from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.branches.models import Branch
from apps.customers.models import Customer
from apps.devices.models import Device
from apps.organizations.models import Organization
from apps.repairs.models import RepairOrder


class RepairOrderModelTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(
            name="Organization One",
            slug="organization-one",
        )
        self.other_organization = Organization.objects.create(
            name="Organization Two",
            slug="organization-two",
        )
        self.customer = Customer.objects.create(
            organization=self.organization,
            display_name="Customer One",
            phone_number="+201000000001",
        )
        self.other_customer = Customer.objects.create(
            organization=self.organization,
            display_name="Customer Two",
            phone_number="+201000000002",
        )
        self.device = Device.objects.create(
            organization=self.organization,
            customer=self.customer,
            manufacturer="Apple",
            model_name="iPhone 15",
        )
        self.branch = Branch.objects.create(
            organization=self.organization,
            name="Maadi",
            code="maadi",
        )
        self.other_branch = Branch.objects.create(
            organization=self.other_organization,
            name="Nasr City",
            code="nasr-city",
        )

    def build_order(self, **overrides):
        values = {
            "organization": self.organization,
            "customer": self.customer,
            "device": self.device,
            "registration_branch": self.branch,
            "operational_branch": self.branch,
            "customer_reported_issue": "Screen is damaged",
            "received_at": timezone.now(),
        }
        values.update(overrides)
        return RepairOrder(**values)

    def test_repair_order_belongs_to_one_device_and_has_public_uuid(self):
        order = self.build_order()
        order.full_clean()
        order.save()

        self.assertEqual(order.device, self.device)
        self.assertIsNotNone(order.public_id)

    def test_registration_and_operational_branch_may_be_distinct_same_org_branches(self):
        second_branch = Branch.objects.create(
            organization=self.organization,
            name="Heliopolis",
            code="heliopolis",
        )
        order = self.build_order(operational_branch=second_branch)
        order.full_clean()

        self.assertEqual(order.registration_branch, self.branch)
        self.assertEqual(order.operational_branch, second_branch)

    def test_order_rejects_customer_from_another_organization(self):
        foreign_customer = Customer.objects.create(
            organization=self.other_organization,
            display_name="Foreign Customer",
            phone_number="+201000000003",
        )

        with self.assertRaises(ValidationError):
            self.build_order(customer=foreign_customer).full_clean()

    def test_order_rejects_device_from_another_organization(self):
        foreign_customer = Customer.objects.create(
            organization=self.other_organization,
            display_name="Foreign Customer",
            phone_number="+201000000004",
        )
        foreign_device = Device.objects.create(
            organization=self.other_organization,
            customer=foreign_customer,
            model_name="Foreign Phone",
        )

        with self.assertRaises(ValidationError):
            self.build_order(
                customer=foreign_customer,
                device=foreign_device,
            ).full_clean()

    def test_order_rejects_device_registered_to_another_customer(self):
        with self.assertRaises(ValidationError):
            self.build_order(customer=self.other_customer).full_clean()

    def test_order_rejects_foreign_registration_branch(self):
        with self.assertRaises(ValidationError):
            self.build_order(registration_branch=self.other_branch).full_clean()

    def test_order_rejects_foreign_operational_branch(self):
        with self.assertRaises(ValidationError):
            self.build_order(operational_branch=self.other_branch).full_clean()
