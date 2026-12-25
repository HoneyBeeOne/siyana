from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.audit.services import record_audit_event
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
from apps.repairs.models import InspectionActivity, RepairOrder

User = get_user_model()


class RepairOrderPageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="order-viewer", password="test-password")
        self.organization = Organization.objects.create(name="Orders Org", slug="orders-org")
        self.membership = OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
            status=OrganizationMembership.Status.ACTIVE,
        )
        self.branch = Branch.objects.create(
            organization=self.organization, name="Maadi", code="maadi"
        )
        self.other_branch = Branch.objects.create(
            organization=self.organization, name="Nasr City", code="nasr-city"
        )
        OrganizationMembershipBranch.objects.create(membership=self.membership, branch=self.branch)
        self.role = OrganizationRole.objects.create(
            organization=self.organization, name="Repair Viewer", code="repair-viewer"
        )
        self.grant("repairs.inspect")
        self.customer = Customer.objects.create(
            organization=self.organization,
            display_name="A Customer",
            phone_number="+201000000111",
        )
        self.device = Device.objects.create(
            organization=self.organization,
            customer=self.customer,
            manufacturer="Apple",
            model_name="iPhone 15",
            imei="123456789012345",
        )
        self.order = self.make_order()
        self.list_url = reverse("repairs:order_list", kwargs=self.kwargs())
        self.detail_url = reverse(
            "repairs:order_detail",
            kwargs={**self.kwargs(), "public_id": self.order.public_id},
        )

    def kwargs(self):
        return {"organization_id": self.organization.pk, "branch_id": self.branch.pk}

    def grant(self, code):
        permission, _ = OrganizationPermission.objects.get_or_create(
            code=code, defaults={"name": code}
        )
        OrganizationRolePermission.objects.get_or_create(role=self.role, permission=permission)
        OrganizationMembershipRole.objects.get_or_create(membership=self.membership, role=self.role)

    def make_order(self, **overrides):
        values = {
            "organization": self.organization,
            "customer": self.customer,
            "device": self.device,
            "registration_branch": self.branch,
            "operational_branch": self.branch,
            "customer_reported_issue": "Screen is cracked.",
            "received_at": timezone.now(),
        }
        values.update(overrides)
        return RepairOrder.objects.create(**values)

    def test_list_shows_only_orders_for_selected_operational_branch(self):
        other_order = self.make_order(operational_branch=self.other_branch)
        self.client.force_login(self.user)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, str(self.order.public_id))
        self.assertNotContains(response, str(other_order.public_id))

    def test_search_matches_customer_and_device(self):
        self.client.force_login(self.user)
        response = self.client.get(self.list_url, {"q": "iPhone 15"})
        self.assertContains(response, str(self.order.public_id))
        response = self.client.get(self.list_url, {"q": "A Customer"})
        self.assertContains(response, str(self.order.public_id))
        response = self.client.get(self.list_url, {"q": str(self.order.public_id)[:8]})
        self.assertContains(response, str(self.order.public_id))

    def test_list_requires_repairs_inspect_permission(self):
        self.role.permissions.clear()
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.list_url).status_code, 403)

    def test_detail_shows_order_and_masks_sensitive_device_identifiers(self):
        self.client.force_login(self.user)
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Screen is cracked.")
        self.assertContains(response, "•••• 2345")
        self.assertNotContains(response, "123456789012345")

    def test_detail_does_not_expose_order_from_another_operational_branch(self):
        other_order = self.make_order(operational_branch=self.other_branch)
        self.client.force_login(self.user)
        url = reverse(
            "repairs:order_detail",
            kwargs={
                **self.kwargs(),
                "public_id": other_order.public_id,
            },
        )
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_audit_history_requires_separate_permission(self):
        record_audit_event(
            organization=self.organization,
            branch=self.branch,
            actor=self.user,
            action="repair_order.intake_created",
            entity_type="repair_order",
            entity_id=self.order.pk,
        )
        self.client.force_login(self.user)
        response = self.client.get(self.detail_url)
        self.assertContains(response, "does not include audit-history access")
        self.assertNotContains(response, "intake_created")

    def test_audit_history_is_shown_with_audit_view_permission(self):
        self.grant("audit.view")
        record_audit_event(
            organization=self.organization,
            branch=self.branch,
            actor=self.user,
            action="repair_order.intake_created",
            entity_type="repair_order",
            entity_id=self.order.pk,
        )
        self.client.force_login(self.user)
        response = self.client.get(self.detail_url)
        self.assertContains(response, "Repair Order Intake Created")

    def test_audit_history_includes_related_inspection_events(self):
        self.grant("audit.view")
        activity = InspectionActivity.objects.create(
            repair_order=self.order,
            organization=self.organization,
            branch=self.branch,
            performed_by=self.user,
            activity_type=InspectionActivity.ActivityType.INITIAL_INSPECTION,
            title="Charging investigation",
            scope="Inspect charging port.",
            method="Known-good charger test.",
            status=InspectionActivity.Status.COMPLETED,
            completed_at=timezone.now(),
        )
        events = [
            ("inspection.activity_created", "inspection_activity", activity.pk, {"repair_order_id": self.order.pk}),
            ("inspection.observation_recorded", "inspection_observation", 101, {"activity_id": activity.pk}),
            ("inspection.test_recorded", "diagnostic_test", 102, {"activity_id": activity.pk}),
            ("inspection.finding_recorded", "diagnostic_finding", 103, {"activity_id": activity.pk}),
            ("inspection.activity_status_changed", "inspection_activity", activity.pk, {"repair_order_id": self.order.pk}),
        ]
        for action, entity_type, entity_id, details in events:
            record_audit_event(
                organization=self.organization,
                branch=self.branch,
                actor=self.user,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                details=details,
            )

        self.client.force_login(self.user)
        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)
        for expected in (
            "Inspection Activity Created",
            "Inspection Observation Recorded",
            "Inspection Test Recorded",
            "Inspection Finding Recorded",
            "Inspection Activity Status Changed",
        ):
            self.assertContains(response, expected)

    def test_audit_history_does_not_include_inspection_events_from_another_order(self):
        self.grant("audit.view")
        other_order = self.make_order()
        activity = InspectionActivity.objects.create(
            repair_order=other_order,
            organization=self.organization,
            branch=self.branch,
            performed_by=self.user,
            activity_type=InspectionActivity.ActivityType.INITIAL_INSPECTION,
            title="Other order inspection",
            scope="Inspect device.",
            method="Visual inspection.",
        )
        record_audit_event(
            organization=self.organization,
            branch=self.branch,
            actor=self.user,
            action="inspection.activity_created",
            entity_type="inspection_activity",
            entity_id=activity.pk,
            details={"repair_order_id": other_order.pk},
        )
        self.client.force_login(self.user)
        response = self.client.get(self.detail_url)
        self.assertNotContains(response, "Inspection Activity Created")

    def test_audit_history_hides_events_from_inaccessible_branches(self):
        self.grant("audit.view")
        record_audit_event(
            organization=self.organization,
            branch=self.other_branch,
            actor=self.user,
            action="repair_order.transferred",
            entity_type="repair_order",
            entity_id=self.order.pk,
        )
        self.client.force_login(self.user)
        response = self.client.get(self.detail_url)
        self.assertNotContains(response, "transferred")

    def test_pagination_limits_page_size(self):
        for _ in range(21):
            self.make_order()
        self.client.force_login(self.user)
        response = self.client.get(self.list_url)
        self.assertEqual(response.context["page_obj"].paginator.per_page, 20)
        self.assertEqual(response.context["page_obj"].paginator.count, 22)
