from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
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
        self.assertContains(response, "registered devices")
        self.assertContains(response, "Mobile number")
        self.assertContains(response, "Add a new customer")
        self.assertContains(response, "data-customer-lookup")
        self.assertContains(response, "Add a new device")
        self.assertContains(response, "How this works")
        self.assertContains(response, "data-guided-tour")
        self.assertContains(response, "Step 1 of 4")
        self.assertContains(response, 'data-step="1"')
        self.assertContains(response, 'data-step="4"')
        self.assertContains(response, "Review the repair intake")
        self.assertContains(response, "repair-intake-wizard.js")

    def test_intake_diagnostics_are_disabled_by_default(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-diagnostics-enabled="false"')
        self.assertNotContains(response, "Development diagnostics enabled")

    @override_settings(SIYANA_INTAKE_DIAGNOSTICS=True)
    def test_intake_diagnostics_can_be_enabled_by_environment_setting(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-diagnostics-enabled="true"')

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
                "customer_phone_number": customer.phone_number,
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
                "customer_phone_number": customer.phone_number,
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
                "customer_phone_number": customer.phone_number,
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

    def customer_lookup_url(self):
        return reverse(
            "repairs:customer_lookup",
            kwargs={"organization_id": self.organization.pk, "branch_id": self.branch.pk},
        )

    def customer_devices_url(self):
        return reverse(
            "repairs:customer_devices",
            kwargs={"organization_id": self.organization.pk, "branch_id": self.branch.pk},
        )

    def test_customer_devices_returns_only_the_selected_customers_devices(self):
        customer = Customer.objects.create(
            organization=self.organization,
            display_name="Device Owner",
            phone_number="+201000000020",
        )
        other_customer = Customer.objects.create(
            organization=self.organization,
            display_name="Another Owner",
            phone_number="+201000000021",
        )
        device = Device.objects.create(
            organization=self.organization,
            customer=customer,
            manufacturer="Samsung",
            model_name="Galaxy S24",
            color="Black",
            storage_capacity="256 GB",
            imei="123456789012345",
        )
        Device.objects.create(
            organization=self.organization,
            customer=other_customer,
            model_name="Pixel 9",
        )
        self.client.force_login(self.user)
        response = self.client.get(self.customer_devices_url(), {"customer_id": customer.pk})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["devices"],
            [
                {
                    "id": device.pk,
                    "manufacturer": "Samsung",
                    "model_name": "Galaxy S24",
                    "label": "Samsung Galaxy S24",
                    "color": "Black",
                    "storage_capacity": "256 GB",
                    "imei_suffix": "2345",
                }
            ],
        )
        self.assertNotIn("123456789012345", response.content.decode())

    def test_customer_devices_does_not_disclose_foreign_organization(self):
        foreign_org = Organization.objects.create(name="Foreign Devices", slug="foreign-devices")
        foreign_customer = Customer.objects.create(
            organization=foreign_org,
            display_name="Foreign Owner",
            phone_number="+201000000022",
        )
        Device.objects.create(
            organization=foreign_org, customer=foreign_customer, model_name="Private Phone"
        )
        self.client.force_login(self.user)
        response = self.client.get(
            self.customer_devices_url(), {"customer_id": foreign_customer.pk}
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["devices"], [])

    def test_customer_devices_requires_intake_permission(self):
        self.membership.role_assignments.all().delete()
        self.client.force_login(self.user)
        response = self.client.get(self.customer_devices_url(), {"customer_id": 1})
        self.assertEqual(response.status_code, 403)

    def test_customer_lookup_returns_matching_customer(self):
        customer = Customer.objects.create(
            organization=self.organization,
            display_name="Lookup Customer",
            phone_number="+20 100-000-0007",
            email="lookup@example.com",
        )
        self.client.force_login(self.user)
        response = self.client.get(self.customer_lookup_url(), {"phone": "+201000000007"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["matches"],
            [
                {
                    "id": customer.pk,
                    "name": "Lookup Customer",
                    "phone_number": "+20 100-000-0007",
                    "email": "lookup@example.com",
                }
            ],
        )

    def test_customer_lookup_returns_all_duplicate_matches(self):
        for name in ("First Shared Customer", "Second Shared Customer"):
            Customer.objects.create(
                organization=self.organization, display_name=name, phone_number="01000000008"
            )
        self.client.force_login(self.user)
        response = self.client.get(self.customer_lookup_url(), {"phone": "+201000000008"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["matches"]), 2)

    def test_customer_lookup_does_not_disclose_other_organizations(self):
        other = Organization.objects.create(name="Private Org", slug="private-org")
        Customer.objects.create(
            organization=other, display_name="Private Customer", phone_number="01000000009"
        )
        self.client.force_login(self.user)
        response = self.client.get(self.customer_lookup_url(), {"phone": "+201000000009"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["matches"], [])

    def test_customer_lookup_requires_intake_permission(self):
        self.membership.role_assignments.all().delete()
        self.client.force_login(self.user)
        response = self.client.get(self.customer_lookup_url(), {"phone": "+201000000010"})
        self.assertEqual(response.status_code, 403)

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
