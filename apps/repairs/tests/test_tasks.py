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
from apps.repairs.models import DiagnosticFinding, InspectionActivity, RepairOrder, RepairTask
from apps.repairs.services import cancel_repair_task, create_repair_task

User = get_user_model()


class RepairTaskWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="task-manager", password="test-password")
        self.organization = Organization.objects.create(name="Task Org", slug="task-org")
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
            organization=self.organization, name="Task Manager", code="task-manager"
        )
        self.task_permission, _ = OrganizationPermission.objects.get_or_create(
            code="repairs.tasks.manage", defaults={"name": "Manage repair tasks"}
        )
        self.inspect_permission, _ = OrganizationPermission.objects.get_or_create(
            code="repairs.inspect", defaults={"name": "Inspect repair orders"}
        )
        OrganizationRolePermission.objects.get_or_create(
            role=self.role, permission=self.inspect_permission
        )
        OrganizationMembershipRole.objects.get_or_create(
            membership=self.membership, role=self.role
        )
        self.customer = Customer.objects.create(
            organization=self.organization,
            display_name="Task Customer",
            phone_number="+201000000456",
        )
        self.device = Device.objects.create(
            organization=self.organization,
            customer=self.customer,
            manufacturer="Samsung",
            model_name="S24",
        )
        self.order = self.make_order()
        self.activity = InspectionActivity.objects.create(
            repair_order=self.order,
            organization=self.organization,
            branch=self.branch,
            activity_type=InspectionActivity.ActivityType.DIAGNOSTIC,
            title="Charging investigation",
            scope="Investigate charging connection.",
            performed_by=self.user,
        )
        self.finding = DiagnosticFinding.objects.create(
            activity=self.activity,
            description="Charging port connection may be intermittent.",
            classification=DiagnosticFinding.Classification.SUSPECTED,
            basis="Charging response changes when cable is moved.",
            recorded_by=self.user,
        )
        self.organization_context = resolve_organization_context(
            user=self.user, organization_id=self.organization.pk
        )
        self.branch_context = resolve_branch_context(
            organization_context=self.organization_context, branch_id=self.branch.pk
        )

    def make_order(self, **overrides):
        values = {
            "organization": self.organization,
            "customer": self.customer,
            "device": self.device,
            "registration_branch": self.branch,
            "operational_branch": self.branch,
            "customer_reported_issue": "Charging is intermittent.",
            "received_at": timezone.now(),
        }
        values.update(overrides)
        return RepairOrder.objects.create(**values)

    def grant_task_permission(self):
        OrganizationRolePermission.objects.get_or_create(
            role=self.role, permission=self.task_permission
        )

    def task_data(self, **overrides):
        values = {
            "task_type": RepairTask.TaskType.REPAIR,
            "title": "Inspect and repair charging port connection",
            "description": "Inspect the charging port assembly and repair the confirmed connection fault if appropriate.",
            "originating_activity": self.activity,
        }
        values.update(overrides)
        return values

    def create_task(self, **overrides):
        return create_repair_task(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            repair_order=self.order,
            data=self.task_data(**overrides),
            findings=[self.finding],
        )

    def test_task_permission_is_separate_and_not_automatically_granted(self):
        with self.assertRaises(PermissionDenied):
            self.create_task()
        self.assertFalse(
            OrganizationRolePermission.objects.filter(
                role=self.role, permission=self.task_permission
            ).exists()
        )

    def test_create_task_links_findings_and_records_audit(self):
        self.grant_task_permission()
        task = self.create_task()
        self.assertEqual(task.status, RepairTask.Status.IDENTIFIED)
        self.assertEqual(task.created_by, self.user)
        self.assertEqual(list(task.findings.all()), [self.finding])
        event = AuditEvent.objects.get(entity_type="repair_task", entity_id=str(task.pk))
        self.assertEqual(event.action, "repair_task.created")
        self.assertEqual(event.details["repair_order_id"], self.order.pk)

    def test_task_can_be_created_without_inspection_references(self):
        self.grant_task_permission()
        task = create_repair_task(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            repair_order=self.order,
            data=self.task_data(originating_activity=None),
        )
        self.assertFalse(task.findings.exists())
        self.assertIsNone(task.originating_activity)

    def test_finding_from_another_order_is_rejected_atomically(self):
        self.grant_task_permission()
        other_order = self.make_order()
        other_activity = InspectionActivity.objects.create(
            repair_order=other_order,
            organization=self.organization,
            branch=self.branch,
            activity_type=InspectionActivity.ActivityType.DIAGNOSTIC,
            title="Other order inspection",
            scope="Inspect device.",
            performed_by=self.user,
        )
        other_finding = DiagnosticFinding.objects.create(
            activity=other_activity,
            description="Unrelated finding.",
            classification=DiagnosticFinding.Classification.CONFIRMED,
            recorded_by=self.user,
        )
        with self.assertRaises(ValidationError):
            create_repair_task(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                repair_order=self.order,
                data=self.task_data(),
                findings=[other_finding],
            )
        self.assertFalse(RepairTask.objects.exists())
        self.assertFalse(AuditEvent.objects.filter(entity_type="repair_task").exists())

    def test_originating_activity_must_belong_to_the_same_order(self):
        self.grant_task_permission()
        other_order = self.make_order()
        other_activity = InspectionActivity.objects.create(
            repair_order=other_order,
            organization=self.organization,
            branch=self.branch,
            activity_type=InspectionActivity.ActivityType.DIAGNOSTIC,
            title="Other order inspection",
            scope="Inspect device.",
            performed_by=self.user,
        )
        with self.assertRaises(ValidationError):
            self.create_task(originating_activity=other_activity)
        self.assertFalse(RepairTask.objects.exists())

    def test_cannot_create_task_for_order_outside_current_branch(self):
        self.grant_task_permission()
        other_order = self.make_order(
            registration_branch=self.other_branch,
            operational_branch=self.other_branch,
        )
        with self.assertRaises(PermissionDenied):
            create_repair_task(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                repair_order=other_order,
                data=self.task_data(),
                findings=[],
            )

    def test_cancel_task_is_audited_and_task_is_retained(self):
        self.grant_task_permission()
        task = self.create_task()
        cancelled = cancel_repair_task(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            task_id=task.pk,
        )
        self.assertEqual(cancelled.status, RepairTask.Status.CANCELLED)
        self.assertTrue(RepairTask.objects.filter(pk=task.pk).exists())
        event = AuditEvent.objects.get(
            entity_type="repair_task", entity_id=str(task.pk), action="repair_task.cancelled"
        )
        self.assertEqual(event.details["from"], "identified")

    def test_cannot_cancel_task_after_it_leaves_identified_state(self):
        self.grant_task_permission()
        task = self.create_task()
        RepairTask.objects.filter(pk=task.pk).update(status=RepairTask.Status.IN_PROGRESS)
        with self.assertRaises(ValidationError):
            cancel_repair_task(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                task_id=task.pk,
            )

    def test_tasks_cannot_be_deleted(self):
        self.grant_task_permission()
        task = self.create_task()
        with self.assertRaises(ValidationError):
            task.delete()

    def test_task_creation_page_requires_task_permission(self):
        self.client.force_login(self.user)
        url = reverse(
            "repairs:task_create",
            kwargs={"organization_id": self.organization.pk, "branch_id": self.branch.pk, "public_id": self.order.public_id},
        )
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_task_creation_page_creates_and_redirects(self):
        self.grant_task_permission()
        self.client.force_login(self.user)
        url = reverse(
            "repairs:task_create",
            kwargs={"organization_id": self.organization.pk, "branch_id": self.branch.pk, "public_id": self.order.public_id},
        )
        response = self.client.post(
            url,
            {
                "task_type": "repair",
                "title": "Repair charging port",
                "description": "Repair the intermittent charging port connection.",
                "originating_activity": self.activity.pk,
                "findings": [self.finding.pk],
            },
        )
        task = RepairTask.objects.get()
        self.assertRedirects(
            response,
            reverse(
                "repairs:task_detail",
                kwargs={
                    "organization_id": self.organization.pk,
                    "branch_id": self.branch.pk,
                    "public_id": self.order.public_id,
                    "task_public_id": task.public_id,
                },
            ),
        )
        self.assertEqual(task.findings.count(), 1)

    def test_order_detail_lists_tasks_and_explains_proposed_work_boundary(self):
        self.grant_task_permission()
        task = self.create_task()
        self.client.force_login(self.user)
        url = reverse(
            "repairs:order_detail",
            kwargs={"organization_id": self.organization.pk, "branch_id": self.branch.pk, "public_id": self.order.public_id},
        )
        response = self.client.get(url)
        self.assertContains(response, task.title)
        self.assertContains(response, "does not quote, authorize, or start the work")

    def test_task_events_appear_in_parent_order_traceability(self):
        self.grant_task_permission()
        task = self.create_task()
        self.grant_task_permission()
        OrganizationRolePermission.objects.get_or_create(
            role=self.role,
            permission=OrganizationPermission.objects.get_or_create(
                code="audit.view", defaults={"name": "View audit history"}
            )[0],
        )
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
        self.assertContains(response, "Repair Task Created")
        self.assertContains(response, task.title)

    def test_task_events_from_another_order_are_not_in_traceability(self):
        self.grant_task_permission()
        other_order = self.make_order()
        task = create_repair_task(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            repair_order=other_order,
            data=self.task_data(originating_activity=None),
        )
        OrganizationRolePermission.objects.get_or_create(
            role=self.role,
            permission=OrganizationPermission.objects.get_or_create(
                code="audit.view", defaults={"name": "View audit history"}
            )[0],
        )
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
        self.assertNotContains(response, "Repair Task Created")
        self.assertNotContains(response, str(task.public_id))

    def test_task_detail_is_scoped_to_parent_order_and_branch(self):
        self.grant_task_permission()
        task = self.create_task()
        self.client.force_login(self.user)
        url = reverse(
            "repairs:task_detail",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
                "task_public_id": task.public_id,
            },
        )
        self.assertEqual(self.client.get(url).status_code, 200)
        other_order = self.make_order()
        other_url = reverse(
            "repairs:task_detail",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": other_order.public_id,
                "task_public_id": task.public_id,
            },
        )
        self.assertEqual(self.client.get(other_url).status_code, 404)
