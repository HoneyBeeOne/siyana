from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.branches.models import Branch, OrganizationMembershipBranch
from apps.branches.services.context import resolve_branch_context
from apps.customers.models import Customer
from apps.devices.models import Device
from apps.organizations.models import (
    Organization, OrganizationMembership, OrganizationMembershipRole,
    OrganizationPermission, OrganizationRole, OrganizationRolePermission,
)
from apps.organizations.services.context import resolve_organization_context
from apps.repairs.models import (
    QualityControlAssessment, QualityControlCheck, RepairExecutionActivity,
    RepairOrder, RepairTask,
)
from apps.repairs.services import (
    complete_quality_control_assessment, create_execution_activity,
    create_quality_control_assessment, create_quotation_draft,
    finish_execution_activity, issue_quotation_revision,
    record_customer_decision, record_quality_control_check_result,
    start_execution_activity,
)

User = get_user_model()


class QualityControlDomainTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="qc-manager", password="test-password")
        self.reviewer = User.objects.create_user(username="qc-reviewer", password="test-password")
        self.organization = Organization.objects.create(name="QC Org", slug="qc-org")
        self.branch = Branch.objects.create(organization=self.organization, name="Maadi", code="qc-maadi")
        self.membership = self.add_member(self.user)
        self.add_member(self.reviewer)
        self.role = OrganizationRole.objects.create(
            organization=self.organization, name="QC Staff", code="qc-staff"
        )
        for code in (
            "repairs.quality_control.view", "repairs.quality_control.manage",
            "repairs.quality_control.record_result", "repairs.quality_control.decide",
            "repairs.execution.activities.manage", "repairs.execution.start",
            "repairs.execution.record_result", "repairs.authorizations.record_decision",
            "repairs.quotations.manage", "repairs.quotations.issue", "repairs.inspect",
        ):
            self.grant(code)
        customer = Customer.objects.create(
            organization=self.organization, display_name="QC Customer", phone_number="+201000000555"
        )
        device = Device.objects.create(
            organization=self.organization, customer=customer, manufacturer="Apple", model_name="iPhone 15"
        )
        self.order = RepairOrder.objects.create(
            organization=self.organization, customer=customer, device=device,
            registration_branch=self.branch, operational_branch=self.branch,
            customer_reported_issue="Screen is damaged.", received_at=timezone.now(),
        )
        self.task = RepairTask.objects.create(
            repair_order=self.order, organization=self.organization, branch=self.branch,
            task_type=RepairTask.TaskType.REPLACEMENT, title="Screen replacement",
            description="Replace the damaged screen.", created_by=self.user,
        )
        self.organization_context = resolve_organization_context(
            user=self.user, organization_id=self.organization.pk
        )
        self.branch_context = resolve_branch_context(
            organization_context=self.organization_context, branch_id=self.branch.pk
        )
        draft = create_quotation_draft(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            repair_order=self.order,
            items=[{
                "task": self.task, "description": "Replace screen", "quantity": Decimal("1.00"),
                "unit_price": Decimal("1000.00"), "discount_amount": Decimal("0.00"),
                "tax_amount": Decimal("0.00"),
            }],
        )
        self.revision = issue_quotation_revision(
            organization_context=self.organization_context, branch_context=self.branch_context,
            revision_id=draft.pk,
        )

    def add_member(self, user):
        membership = OrganizationMembership.objects.create(
            user=user, organization=self.organization, status=OrganizationMembership.Status.ACTIVE
        )
        OrganizationMembershipBranch.objects.create(membership=membership, branch=self.branch)
        return membership

    def grant(self, code):
        permission, _ = OrganizationPermission.objects.get_or_create(code=code, defaults={"name": code})
        OrganizationRolePermission.objects.get_or_create(role=self.role, permission=permission)
        OrganizationMembershipRole.objects.get_or_create(membership=self.membership, role=self.role)

    def make_completed_execution(self):
        record_customer_decision(
            organization_context=self.organization_context, branch_context=self.branch_context,
            task_id=self.task.pk, quotation_revision_id=self.revision.pk,
            outcome="approved", decision_maker_name="QC Customer",
        )
        activity = create_execution_activity(
            organization_context=self.organization_context, branch_context=self.branch_context,
            task_id=self.task.pk, activity_type=RepairExecutionActivity.ActivityType.COMPONENT_REPLACEMENT,
            title="Replace screen", description="Install the approved replacement screen.",
            responsible_employee=self.reviewer,
        )
        activity = start_execution_activity(
            organization_context=self.organization_context, branch_context=self.branch_context,
            activity_id=activity.pk, quotation_revision_id=self.revision.pk,
            quotation_item_ids=[self.revision.items.first().pk],
        )
        return finish_execution_activity(
            organization_context=self.organization_context, branch_context=self.branch_context,
            activity_id=activity.pk, status=RepairExecutionActivity.Status.COMPLETED,
            work_performed="Installed replacement screen.", outcome="Screen installed successfully.",
        )

    def create_assessment(self, checks=None, reassessment_of_id=None):
        return create_quality_control_assessment(
            organization_context=self.organization_context, branch_context=self.branch_context,
            task_id=self.task.pk, reviewer=self.reviewer, title="Post-repair functional checks",
            checks=checks or [
                {"title": "Display image", "expected_result": "Image is clear and stable."},
                {"title": "Touch response", "expected_result": "Touch responds across the display."},
            ],
            reassessment_of_id=reassessment_of_id,
        )

    def record(self, check, result, actual="Observed expected behavior", notes=""):
        return record_quality_control_check_result(
            organization_context=self.organization_context, branch_context=self.branch_context,
            check_id=check.pk, result=result, actual_result=actual, notes=notes,
        )

    def test_assessment_requires_completed_execution(self):
        with self.assertRaisesMessage(ValidationError, "completed repair execution"):
            self.create_assessment()

    def test_assessment_is_blocked_while_any_execution_activity_is_planned(self):
        self.make_completed_execution()
        create_execution_activity(
            organization_context=self.organization_context, branch_context=self.branch_context,
            task_id=self.task.pk, activity_type=RepairExecutionActivity.ActivityType.COMPONENT_REPLACEMENT,
            title="Additional repair step", description="A remaining planned repair step.",
            responsible_employee=self.reviewer,
        )
        with self.assertRaisesMessage(ValidationError, "All planned and active repair execution activities"):
            self.create_assessment()

    def test_assessment_is_blocked_while_any_execution_activity_is_in_progress(self):
        self.make_completed_execution()
        pending = create_execution_activity(
            organization_context=self.organization_context, branch_context=self.branch_context,
            task_id=self.task.pk, activity_type=RepairExecutionActivity.ActivityType.COMPONENT_REPLACEMENT,
            title="Additional repair step", description="A remaining repair step.",
            responsible_employee=self.reviewer,
        )
        start_execution_activity(
            organization_context=self.organization_context, branch_context=self.branch_context,
            activity_id=pending.pk, quotation_revision_id=self.revision.pk,
            quotation_item_ids=[self.revision.items.first().pk],
        )
        with self.assertRaisesMessage(ValidationError, "All planned and active repair execution activities"):
            self.create_assessment()

    def test_assessment_and_check_criteria_are_snapshotted(self):
        self.make_completed_execution()
        assessment = self.create_assessment()
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, RepairTask.Status.AWAITING_QUALITY_CONTROL)
        check = assessment.checks.first()
        self.assertEqual(list(assessment.execution_activities.values_list("status", flat=True)), [RepairExecutionActivity.Status.COMPLETED])
        check.result = QualityControlCheck.Result.PASSED
        check.actual_result = "Looks good"
        check.recorded_by = self.user
        check.recorded_at = timezone.now()
        with self.assertRaisesMessage(ValidationError, "authorized service"):
            check.save()
        check.refresh_from_db()
        check.title = "Silently changed criterion"
        with self.assertRaisesMessage(ValidationError, "snapshots"):
            check.save()
        self.assertEqual(assessment.checks.count(), 2)
        self.assertTrue(AuditEvent.objects.filter(action="quality_control.assessment_created").exists())

    def test_required_checks_must_pass_before_assessment_is_accepted(self):
        self.make_completed_execution()
        assessment = self.create_assessment()
        checks = list(assessment.checks.all())
        self.record(checks[0], QualityControlCheck.Result.PASSED)
        with self.assertRaisesMessage(ValidationError, "cannot be overwritten"):
            self.record(checks[0], QualityControlCheck.Result.FAILED)
        assessment = complete_quality_control_assessment(
            organization_context=self.organization_context, branch_context=self.branch_context,
            assessment_id=assessment.pk,
        )
        self.assertEqual(assessment.decision, QualityControlAssessment.Decision.BLOCKED)
        self.assertIsNotNone(assessment.completed_at)

    def test_failed_assessment_is_preserved_after_successful_reassessment(self):
        self.make_completed_execution()
        first = self.create_assessment()
        first_check = first.checks.first()
        self.record(first_check, QualityControlCheck.Result.FAILED, actual="Touch does not respond")
        self.record(first.checks.last(), QualityControlCheck.Result.PASSED)
        first = complete_quality_control_assessment(
            organization_context=self.organization_context, branch_context=self.branch_context,
            assessment_id=first.pk,
        )
        self.assertEqual(first.decision, QualityControlAssessment.Decision.REJECTED)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, RepairTask.Status.QUALITY_CONTROL_FAILED)
        second = self.create_assessment(reassessment_of_id=first.pk)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, RepairTask.Status.AWAITING_QUALITY_CONTROL)
        for check in second.checks.all():
            self.record(check, QualityControlCheck.Result.PASSED)
        second = complete_quality_control_assessment(
            organization_context=self.organization_context, branch_context=self.branch_context,
            assessment_id=second.pk,
        )
        first.refresh_from_db()
        self.assertEqual(second.decision, QualityControlAssessment.Decision.ACCEPTED)
        self.assertEqual(second.reassessment_of, first)
        self.assertEqual(first.decision, QualityControlAssessment.Decision.REJECTED)
        self.assertEqual(first.checks.first().result, QualityControlCheck.Result.FAILED)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, RepairTask.Status.READY_FOR_HANDOVER)
        self.assertEqual(AuditEvent.objects.filter(action="quality_control.assessment_completed").count(), 2)

    def task_detail_url(self):
        return reverse("repairs:task_detail", kwargs={
            "organization_id": self.organization.pk,
            "branch_id": self.branch.pk,
            "public_id": self.order.public_id,
            "task_public_id": self.task.public_id,
        })

    def test_quality_control_tab_is_rendered_for_authorized_user(self):
        self.make_completed_execution()
        self.client.force_login(self.user)
        response = self.client.get(self.task_detail_url(), {"tab": "quality-control"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Quality control")
        self.assertContains(response, "Start a quality-control assessment")
        self.assertContains(response, "Create assessment")

    def test_quality_control_tab_is_disabled_until_every_execution_activity_is_resolved(self):
        self.make_completed_execution()
        create_execution_activity(
            organization_context=self.organization_context, branch_context=self.branch_context,
            task_id=self.task.pk, activity_type=RepairExecutionActivity.ActivityType.COMPONENT_REPLACEMENT,
            title="Remaining repair step", description="This work is not complete yet.",
            responsible_employee=self.reviewer,
        )
        self.client.force_login(self.user)
        response = self.client.get(self.task_detail_url(), {"tab": "quality-control"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="task-workflow-tab-disabled"')
        self.assertContains(response, "Complete execution first")
        self.assertNotContains(response, 'href="?tab=quality-control"')
        self.assertContains(response, 'aria-current="page">Planning</a>')
        self.assertNotContains(response, "Start a quality-control assessment")

    def test_assessment_can_be_created_through_task_workflow(self):
        self.make_completed_execution()
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("repairs:quality_control_action", kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
                "task_public_id": self.task.public_id,
            }),
            {
                "action": "create_assessment",
                "title": "Customer-facing functional checks",
                "notes": "Verify the repaired device before handover.",
                "check_definitions": "Display | Clear image\nTouch | Full response",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(QualityControlAssessment.objects.filter(task=self.task).count(), 1)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, RepairTask.Status.AWAITING_QUALITY_CONTROL)
        self.assertEqual(QualityControlAssessment.objects.get(task=self.task).checks.count(), 2)

    def test_recording_check_result_returns_updated_partial_for_ajax(self):
        self.make_completed_execution()
        assessment = self.create_assessment()
        check = assessment.checks.first()
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("repairs:quality_control_action", kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
                "task_public_id": self.task.public_id,
            }),
            {
                "action": "record_check",
                "check_id": check.pk,
                "result": QualityControlCheck.Result.PASSED,
                "actual_result": "Display is clear and responsive.",
                "notes": "Verified manually.",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "<!doctype html>")
        self.assertContains(response, "Passed")
        self.assertContains(response, "Display is clear and responsive.")
        self.assertNotContains(response, f'name="check_id" value="{check.pk}"')
        check.refresh_from_db()
        self.assertEqual(check.result, QualityControlCheck.Result.PASSED)

    def test_not_applicable_requires_a_reason(self):
        self.make_completed_execution()
        assessment = self.create_assessment()
        with self.assertRaisesMessage(ValidationError, "Explain why this check was not applicable"):
            self.record(assessment.checks.first(), QualityControlCheck.Result.NOT_APPLICABLE, actual="", notes="")
