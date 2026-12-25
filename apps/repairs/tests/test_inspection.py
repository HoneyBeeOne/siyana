from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse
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
from apps.repairs.models import (
    DiagnosticFinding,
    DiagnosticTest,
    InspectionActivity,
    RepairOrder,
)
from apps.repairs.services import (
    add_diagnostic_finding,
    add_diagnostic_test,
    add_observation,
    create_inspection_activity,
    transition_inspection_activity,
)

User = get_user_model()


class InspectionWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="inspector", password="test-password")
        self.organization = Organization.objects.create(
            name="Inspection Org", slug="inspection-org"
        )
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
            organization=self.organization, name="Technician", code="technician"
        )
        self.permission, _ = OrganizationPermission.objects.get_or_create(
            code="repairs.diagnostics.manage", defaults={"name": "Manage diagnostics"}
        )
        self.inspect_permission, _ = OrganizationPermission.objects.get_or_create(
            code="repairs.inspect", defaults={"name": "Inspect repair orders"}
        )
        OrganizationRolePermission.objects.get_or_create(
            role=self.role, permission=self.inspect_permission
        )
        OrganizationMembershipRole.objects.get_or_create(membership=self.membership, role=self.role)
        self.customer = Customer.objects.create(
            organization=self.organization,
            display_name="Inspection Customer",
            phone_number="+201000000123",
        )
        self.device = Device.objects.create(
            organization=self.organization,
            customer=self.customer,
            manufacturer="Samsung",
            model_name="S24",
        )
        self.order = RepairOrder.objects.create(
            organization=self.organization,
            customer=self.customer,
            device=self.device,
            registration_branch=self.branch,
            operational_branch=self.branch,
            customer_reported_issue="Does not charge",
            received_at=timezone.now(),
        )
        self.organization_context = resolve_organization_context(
            user=self.user, organization_id=self.organization.pk
        )
        self.branch_context = resolve_branch_context(
            organization_context=self.organization_context, branch_id=self.branch.pk
        )

    def grant_diagnostics(self):
        OrganizationRolePermission.objects.get_or_create(role=self.role, permission=self.permission)
        OrganizationMembershipRole.objects.get_or_create(membership=self.membership, role=self.role)

    def create_activity(self, **overrides):
        data = {
            "activity_type": InspectionActivity.ActivityType.INITIAL_INSPECTION,
            "title": "Initial visual inspection",
            "scope": "Examine exterior condition and charging port.",
            "method": "Visual examination under bench lighting.",
            "notes": "Device not opened.",
        }
        data.update(overrides)
        return create_inspection_activity(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            repair_order=self.order,
            data=data,
        )

    def test_diagnostics_permission_is_not_automatically_granted(self):
        self.assertFalse(
            OrganizationRolePermission.objects.filter(
                role=self.role, permission=self.permission
            ).exists()
        )
        with self.assertRaises(PermissionDenied):
            self.create_activity()

    def test_activity_creation_records_actor_branch_and_audit_atomically(self):
        self.grant_diagnostics()
        activity = self.create_activity()
        self.assertEqual(activity.performed_by, self.user)
        self.assertEqual(activity.branch, self.branch)
        self.assertEqual(activity.status, InspectionActivity.Status.IN_PROGRESS)
        event = AuditEvent.objects.get(
            entity_type="inspection_activity", entity_id=str(activity.pk)
        )
        self.assertEqual(event.action, "inspection.activity_created")

    def test_cannot_create_activity_for_order_outside_current_branch(self):
        self.grant_diagnostics()
        other_order = RepairOrder.objects.create(
            organization=self.organization,
            customer=self.customer,
            device=self.device,
            registration_branch=self.other_branch,
            operational_branch=self.other_branch,
            customer_reported_issue="No power",
            received_at=timezone.now(),
        )
        with self.assertRaises(PermissionDenied):
            create_inspection_activity(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                repair_order=other_order,
                data={
                    "activity_type": InspectionActivity.ActivityType.DIAGNOSTIC,
                    "title": "Power investigation",
                    "scope": "Investigate power failure",
                },
            )

    def test_completed_activity_requires_completion_timestamp(self):
        activity = InspectionActivity(
            repair_order=self.order,
            organization=self.organization,
            branch=self.branch,
            activity_type=InspectionActivity.ActivityType.DIAGNOSTIC,
            title="Power test",
            scope="Investigate power",
            status=InspectionActivity.Status.COMPLETED,
            performed_by=self.user,
        )
        with self.assertRaises(ValidationError):
            activity.full_clean()

    def test_test_measurement_requires_value_and_unit_together(self):
        self.grant_diagnostics()
        activity = self.create_activity()
        with self.assertRaises(ValidationError):
            add_diagnostic_test(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                activity_id=activity.pk,
                data={
                    "name": "Voltage",
                    "method": "Measure at test point",
                    "expected_result": "5 V",
                    "actual_result": "4.8 V",
                    "outcome": DiagnosticTest.Outcome.PASS,
                    "measured_value": "4.8",
                    "unit": "",
                },
            )
        self.assertFalse(DiagnosticTest.objects.filter(activity=activity).exists())

    def test_observations_tests_and_findings_are_separate_and_audited(self):
        self.grant_diagnostics()
        activity = self.create_activity()
        observation = add_observation(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            activity_id=activity.pk,
            description="Visible corrosion around charging port.",
        )
        test = add_diagnostic_test(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            activity_id=activity.pk,
            data={
                "name": "Charging current",
                "method": "USB power meter",
                "expected_result": "Normal draw",
                "actual_result": "No current draw",
                "outcome": DiagnosticTest.Outcome.FAIL,
            },
        )
        finding = add_diagnostic_finding(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            activity_id=activity.pk,
            data={
                "description": "Charging port may be damaged.",
                "classification": DiagnosticFinding.Classification.SUSPECTED,
                "basis": "Corrosion and failed current test.",
            },
        )
        self.assertEqual(observation.recorded_by, self.user)
        self.assertEqual(test.recorded_by, self.user)
        self.assertEqual(finding.recorded_by, self.user)
        self.assertEqual(activity.observations.count(), 1)
        self.assertEqual(activity.tests.count(), 1)
        self.assertEqual(activity.findings.count(), 1)
        self.assertEqual(AuditEvent.objects.filter(entity_type="inspection_observation").count(), 1)
        self.assertEqual(AuditEvent.objects.filter(entity_type="diagnostic_test").count(), 1)
        self.assertEqual(AuditEvent.objects.filter(entity_type="diagnostic_finding").count(), 1)

    def test_new_finding_does_not_overwrite_previous_finding(self):
        self.grant_diagnostics()
        activity = self.create_activity()
        first = add_diagnostic_finding(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            activity_id=activity.pk,
            data={
                "description": "Possible battery issue",
                "classification": "suspected",
                "basis": "Short runtime",
            },
        )
        second = add_diagnostic_finding(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            activity_id=activity.pk,
            data={
                "description": "Battery fault confirmed",
                "classification": "confirmed",
                "basis": "Capacity test",
            },
        )
        self.assertEqual(activity.findings.count(), 2)
        self.assertEqual(DiagnosticFinding.objects.get(pk=first.pk).classification, "suspected")
        self.assertEqual(second.classification, "confirmed")

    def test_complete_activity_sets_timestamp_and_prevents_new_records(self):
        self.grant_diagnostics()
        activity = self.create_activity()
        completed = transition_inspection_activity(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            activity_id=activity.pk,
            status=InspectionActivity.Status.COMPLETED,
        )
        self.assertIsNotNone(completed.completed_at)
        with self.assertRaises(ValidationError):
            add_observation(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                activity_id=activity.pk,
                description="Late observation",
            )

    def test_detail_page_shows_activities_and_requires_diagnostics_permission_to_write(self):
        self.grant_diagnostics()
        activity = self.create_activity()
        self.client.force_login(self.user)
        url = reverse(
            "repairs:inspection_activity_detail",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
                "activity_id": activity.pk,
            },
        )
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Initial visual inspection")
        self.assertContains(response, "Record an observation")

    def test_observation_records_are_append_only(self):
        self.grant_diagnostics()
        activity = self.create_activity()
        observation = add_observation(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            activity_id=activity.pk,
            description="Cracked rear glass.",
        )
        observation.description = "Changed after the fact."
        with self.assertRaises(ValidationError):
            observation.save()
        with self.assertRaises(ValidationError):
            observation.delete()

    def test_detail_page_can_record_observation_and_redirect(self):
        self.grant_diagnostics()
        activity = self.create_activity()
        self.client.force_login(self.user)
        url = reverse(
            "repairs:inspection_activity_detail",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
                "activity_id": activity.pk,
            },
        )
        response = self.client.post(
            url,
            {
                "record_type": "observation",
                "description": "Charging port has visible corrosion.",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(activity.observations.count(), 1)
        self.assertEqual(
            activity.observations.first().description, "Charging port has visible corrosion."
        )

    def test_order_detail_lists_recorded_inspection_activity(self):
        self.grant_diagnostics()
        activity = self.create_activity()
        self.client.force_login(self.user)
        url = reverse(
            "repairs:order_detail",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
            },
        )
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Inspection &amp; diagnostics")
        self.assertContains(response, activity.title)

    def test_create_activity_form_post_creates_activity(self):
        self.grant_diagnostics()
        self.client.force_login(self.user)
        url = reverse(
            "repairs:inspection_activity_create",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
            },
        )
        response = self.client.post(
            url,
            {
                "activity_type": InspectionActivity.ActivityType.DIAGNOSTIC,
                "title": "Charging investigation",
                "scope": "Investigate the reported charging issue.",
                "method": "USB power meter and visual inspection.",
                "notes": "No disassembly performed.",
            },
        )
        activity = InspectionActivity.objects.get(repair_order=self.order)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(activity.performed_by, self.user)
        self.assertEqual(activity.status, InspectionActivity.Status.IN_PROGRESS)

    def test_activity_detail_is_not_accessible_from_another_branch(self):
        self.grant_diagnostics()
        activity = self.create_activity()
        self.client.force_login(self.user)
        url = reverse(
            "repairs:inspection_activity_detail",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.other_branch.pk,
                "public_id": self.order.public_id,
                "activity_id": activity.pk,
            },
        )
        self.assertEqual(self.client.get(url).status_code, 403)
