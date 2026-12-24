from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.audit.models import AuditEvent
from apps.branches.models import Branch, OrganizationMembershipBranch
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
from apps.repairs.models import RepairOrder

User = get_user_model()


class RepairOrderIntakeViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="web-intake", password="test-password")
        self.organization = Organization.objects.create(
            name="Web Organization", slug="web-organization"
        )
        self.membership = OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
            status=OrganizationMembership.Status.ACTIVE,
        )
        self.branch = Branch.objects.create(
            organization=self.organization,
            name="Maadi",
            code="maadi",
        )
        OrganizationMembershipBranch.objects.create(
            membership=self.membership,
            branch=self.branch,
        )
        permission = OrganizationPermission.objects.create(
            code="repairs.intake.create",
            name="Create repair order intake",
        )
        role = OrganizationRole.objects.create(
            organization=self.organization,
            name="Intake Agent",
            code="intake-agent",
        )
        OrganizationRolePermission.objects.create(role=role, permission=permission)
        OrganizationMembershipRole.objects.create(membership=self.membership, role=role)
        self.url = reverse(
            "repairs:intake",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
            },
        )

    def valid_payload(self):
        return {
            "customer_name": "Test Customer",
            "customer_phone_number": "+201000000001",
            "customer_email": "customer@example.com",
            "manufacturer": "Apple",
            "device_model": "iPhone 15",
            "imei": "123456789012345",
            "serial_number": "SERIAL-1",
            "color": "Black",
            "storage_capacity": "256 GB",
            "customer_reported_issue": "The screen is damaged.",
        }

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)
        self.assertIn(self.url, response.url)

    def test_authorized_user_can_view_intake_form(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "repairs/intake.html")
        self.assertContains(response, "Receive a device")
        self.assertContains(response, "Customer")
        self.assertContains(response, "Existing device")

    def test_post_creates_order_and_shows_confirmation(self):
        self.client.force_login(self.user)
        response = self.client.post(self.url, self.valid_payload())
        self.assertEqual(response.status_code, 302)
        order = RepairOrder.objects.get()
        self.assertEqual(order.customer.display_name, "Test Customer")
        self.assertEqual(order.device.model_name, "iPhone 15")
        self.assertEqual(AuditEvent.objects.filter(entity_id=str(order.pk)).count(), 1)
        self.assertIn(str(order.public_id), response.url)

        confirmation = self.client.get(response.url)
        self.assertEqual(confirmation.status_code, 200)
        self.assertContains(confirmation, "Intake created")
        self.assertContains(confirmation, str(order.public_id))

    def test_existing_customer_and_device_can_be_selected(self):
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
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            {
                "customer_id": customer.pk,
                "device_id": device.pk,
                "customer_reported_issue": "Battery drains quickly.",
            },
        )
        self.assertEqual(response.status_code, 302)
        order = RepairOrder.objects.get()
        self.assertEqual(order.customer, customer)
        self.assertEqual(order.device, device)
        self.assertEqual(Customer.objects.count(), 1)
        self.assertEqual(Device.objects.count(), 1)
        event = AuditEvent.objects.get(entity_id=str(order.pk))
        self.assertFalse(event.details["customer_created"])
        self.assertFalse(event.details["device_created"])

    def test_existing_customer_can_register_an_additional_device(self):
        customer = Customer.objects.create(
            organization=self.organization,
            display_name="Returning Customer",
            phone_number="+201000000003",
        )
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            {
                "customer_id": customer.pk,
                "device_model": "Pixel 9",
                "manufacturer": "Google",
                "customer_reported_issue": "Charging port is loose.",
            },
        )
        self.assertEqual(response.status_code, 302)
        order = RepairOrder.objects.get()
        self.assertEqual(order.customer, customer)
        self.assertEqual(order.device.model_name, "Pixel 9")
        self.assertEqual(Customer.objects.count(), 1)
        self.assertEqual(Device.objects.count(), 1)

    def test_foreign_customer_cannot_be_selected(self):
        other_organization = Organization.objects.create(
            name="Foreign Organization",
            slug="foreign-organization",
        )
        foreign_customer = Customer.objects.create(
            organization=other_organization,
            display_name="Foreign Customer",
            phone_number="+201000000004",
        )
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            {
                "customer_id": foreign_customer.pk,
                "device_model": "iPhone 16",
                "customer_reported_issue": "No power.",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(RepairOrder.objects.count(), 0)
        self.assertEqual(Device.objects.count(), 0)

    def test_device_must_belong_to_selected_customer(self):
        customer = Customer.objects.create(
            organization=self.organization,
            display_name="Customer A",
            phone_number="+201000000005",
        )
        other_customer = Customer.objects.create(
            organization=self.organization,
            display_name="Customer B",
            phone_number="+201000000006",
        )
        device = Device.objects.create(
            organization=self.organization,
            customer=other_customer,
            model_name="Galaxy A55",
        )
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            {
                "customer_id": customer.pk,
                "device_id": device.pk,
                "customer_reported_issue": "Broken screen.",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "not registered to the selected customer")
        self.assertEqual(RepairOrder.objects.count(), 0)

    def test_invalid_form_does_not_create_records(self):
        self.client.force_login(self.user)
        payload = self.valid_payload()
        payload["device_model"] = ""
        response = self.client.post(self.url, payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter a device model or select an existing device.")
        self.assertEqual(Customer.objects.count(), 0)
        self.assertEqual(Device.objects.count(), 0)
        self.assertEqual(RepairOrder.objects.count(), 0)
        self.assertEqual(AuditEvent.objects.count(), 0)

    def test_empty_post_displays_required_field_errors(self):
        self.client.force_login(self.user)
        response = self.client.post(self.url, {})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required.")
        self.assertEqual(Customer.objects.count(), 0)
        self.assertEqual(RepairOrder.objects.count(), 0)

    def test_malformed_confirmation_reference_does_not_raise(self):
        self.client.force_login(self.user)
        response = self.client.get(f"{self.url}?created=not-a-uuid")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Intake created")

    def test_user_without_intake_permission_is_denied(self):
        self.membership.role_assignments.all().delete()
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_user_without_branch_assignment_is_denied(self):
        self.membership.branch_assignments.all().delete()
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_user_cannot_open_foreign_organization_intake(self):
        other_organization = Organization.objects.create(
            name="Other Organization",
            slug="other-organization",
        )
        other_branch = Branch.objects.create(
            organization=other_organization,
            name="Other Branch",
            code="other",
        )
        self.client.force_login(self.user)
        response = self.client.get(
            reverse(
                "repairs:intake",
                kwargs={
                    "organization_id": other_organization.pk,
                    "branch_id": other_branch.pk,
                },
            )
        )
        self.assertEqual(response.status_code, 403)
