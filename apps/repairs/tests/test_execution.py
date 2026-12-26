from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.audit.selectors.events import get_repair_order_audit_events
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
    CustomerDecision,
    RepairExecutionActivity,
    RepairOrder,
    RepairTask,
)
from apps.repairs.services import (
    add_execution_participant,
    create_execution_activity,
    create_quotation_draft,
    finish_execution_activity,
    issue_quotation_revision,
    record_customer_decision,
    start_execution_activity,
    withdraw_customer_authorization,
)

User = get_user_model()


class RepairExecutionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="execution-manager", password="test-password"
        )
        self.employee = User.objects.create_user(
            username="execution-technician", password="test-password"
        )
        self.organization = Organization.objects.create(
            name="Execution Org", slug="execution-org"
        )
        self.branch = Branch.objects.create(
            organization=self.organization, name="Maadi", code="execution-maadi"
        )
        self.membership = self.add_member(self.user)
        self.employee_membership = self.add_member(self.employee)
        self.role = OrganizationRole.objects.create(
            organization=self.organization, name="Execution Staff", code="execution-staff"
        )
        for code in (
            "repairs.execution.view",
            "repairs.execution.activities.manage",
            "repairs.execution.start",
            "repairs.execution.record_result",
            "repairs.authorizations.record_decision",
            "repairs.authorizations.view",
            "repairs.authorizations.withdraw",
            "repairs.quotations.manage",
            "repairs.quotations.issue",
            "repairs.inspect",
        ):
            self.grant(code)
        self.customer = Customer.objects.create(
            organization=self.organization,
            display_name="Customer One",
            phone_number="+201000000444",
        )
        self.device = Device.objects.create(
            organization=self.organization,
            customer=self.customer,
            manufacturer="Apple",
            model_name="iPhone 15",
        )
        self.order = RepairOrder.objects.create(
            organization=self.organization,
            customer=self.customer,
            device=self.device,
            registration_branch=self.branch,
            operational_branch=self.branch,
            customer_reported_issue="Screen is damaged.",
            received_at=timezone.now(),
        )
        self.task = RepairTask.objects.create(
            repair_order=self.order,
            organization=self.organization,
            branch=self.branch,
            task_type=RepairTask.TaskType.REPLACEMENT,
            title="Screen replacement",
            description="Replace the damaged screen assembly.",
            created_by=self.user,
        )
        self.organization_context = resolve_organization_context(
            user=self.user, organization_id=self.organization.pk
        )
        self.branch_context = resolve_branch_context(
            organization_context=self.organization_context, branch_id=self.branch.pk
        )
        self.revision = self.make_issued_revision()

    def add_member(self, user):
        membership = OrganizationMembership.objects.create(
            user=user,
            organization=self.organization,
            status=OrganizationMembership.Status.ACTIVE,
        )
        OrganizationMembershipBranch.objects.create(
            membership=membership, branch=self.branch
        )
        return membership

    def grant(self, code):
        permission, _ = OrganizationPermission.objects.get_or_create(
            code=code, defaults={"name": code}
        )
        OrganizationRolePermission.objects.get_or_create(
            role=self.role, permission=permission
        )
        OrganizationMembershipRole.objects.get_or_create(
            membership=self.membership, role=self.role
        )

    def make_issued_revision(self):
        draft = create_quotation_draft(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            repair_order=self.order,
            items=[
                {
                    "task": self.task,
                    "description": "Replace screen assembly",
                    "quantity": Decimal("1.00"),
                    "unit_price": Decimal("4500.00"),
                    "discount_amount": Decimal("0.00"),
                    "tax_amount": Decimal("0.00"),
                }
            ],
        )
        return issue_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=draft.pk,
        )

    def approve_task(self):
        return record_customer_decision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            task_id=self.task.pk,
            quotation_revision_id=self.revision.pk,
            outcome=CustomerDecision.Outcome.APPROVED,
            decision_maker_name="Customer One",
        )

    def plan_activity(self, **overrides):
        values = {
            "organization_context": self.organization_context,
            "branch_context": self.branch_context,
            "task_id": self.task.pk,
            "activity_type": RepairExecutionActivity.ActivityType.COMPONENT_REPLACEMENT,
            "title": "Replace screen assembly",
            "description": "Remove the damaged screen and install the approved replacement.",
            "responsible_employee": self.employee,
        }
        values.update(overrides)
        return create_execution_activity(**values)

    def start_activity(self, activity):
        return start_execution_activity(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            activity_id=activity.pk,
            quotation_revision_id=self.revision.pk,
            quotation_item_ids=[self.revision.items.first().pk],
        )

    def finish_activity(
        self, activity, status=RepairExecutionActivity.Status.COMPLETED
    ):
        return finish_execution_activity(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            activity_id=activity.pk,
            status=status,
            work_performed="Removed the damaged screen and fitted the replacement.",
            outcome="The replacement is installed; the task still requires quality control.",
        )

    def test_activity_can_be_planned_before_customer_authorization(self):
        activity = self.plan_activity()
        self.assertEqual(activity.status, RepairExecutionActivity.Status.PLANNED)
        self.assertIsNone(activity.authorization_decision)
        self.assertIsNone(activity.started_at)
        self.assertEqual(activity.responsible_employee, self.employee)
        self.assertTrue(
            AuditEvent.objects.filter(
                action="repair_execution.activity_planned",
                entity_id=str(activity.pk),
            ).exists()
        )

    def test_activity_cannot_start_without_effective_customer_authorization(self):
        activity = self.plan_activity()
        with self.assertRaisesMessage(ValidationError, "no current customer approval"):
            self.start_activity(activity)
        activity.refresh_from_db()
        self.task.refresh_from_db()
        self.assertEqual(activity.status, RepairExecutionActivity.Status.PLANNED)
        self.assertEqual(self.task.status, RepairTask.Status.IDENTIFIED)
        self.assertIsNone(activity.authorization_decision)

    def test_start_binds_exact_approval_and_moves_task_to_in_progress(self):
        decision = self.approve_task()
        activity = self.plan_activity()
        activity = self.start_activity(activity)
        self.task.refresh_from_db()
        self.assertEqual(activity.status, RepairExecutionActivity.Status.IN_PROGRESS)
        self.assertEqual(activity.authorization_decision, decision)
        self.assertEqual(
            activity.scope_items.first().quotation_item,
            self.revision.items.first(),
        )
        self.assertIsNotNone(activity.started_at)
        self.assertEqual(self.task.status, RepairTask.Status.IN_PROGRESS)
        self.assertTrue(
            AuditEvent.objects.filter(
                action="repair_execution.activity_started",
                entity_id=str(activity.pk),
                details__authorization_decision_id=decision.pk,
            ).exists()
        )

    def test_activity_completion_does_not_complete_task_or_pass_quality_control(self):
        self.approve_task()
        activity = self.start_activity(self.plan_activity())
        activity = self.finish_activity(activity)
        self.task.refresh_from_db()
        self.assertEqual(activity.status, RepairExecutionActivity.Status.COMPLETED)
        self.assertIsNotNone(activity.finished_at)
        self.assertEqual(self.task.status, RepairTask.Status.IN_PROGRESS)
        self.assertNotEqual(self.task.status, RepairTask.Status.COMPLETED)

    def test_interrupted_and_unable_to_complete_outcomes_are_preserved(self):
        self.approve_task()
        interrupted = self.start_activity(self.plan_activity(title="Initial attempt"))
        interrupted = self.finish_activity(
            interrupted, RepairExecutionActivity.Status.INTERRUPTED
        )
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, RepairTask.Status.ON_HOLD)
        unable = self.start_activity(self.plan_activity(title="Follow-up attempt"))
        unable = self.finish_activity(
            unable, RepairExecutionActivity.Status.UNABLE_TO_COMPLETE
        )
        self.assertEqual(interrupted.status, RepairExecutionActivity.Status.INTERRUPTED)
        self.assertEqual(unable.status, RepairExecutionActivity.Status.UNABLE_TO_COMPLETE)
        self.assertEqual(self.task.execution_activities.count(), 2)

    def test_participant_is_recorded_separately_from_responsible_employee(self):
        activity = self.plan_activity()
        participant = add_execution_participant(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            activity_id=activity.pk,
            employee=self.user,
        )
        self.assertEqual(participant.employee, self.user)
        self.assertEqual(activity.participant_records.count(), 1)
        with self.assertRaises(ValidationError):
            add_execution_participant(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                activity_id=activity.pk,
                employee=self.employee,
            )

    def test_participant_must_be_active_member_with_branch_access(self):
        outsider = User.objects.create_user(
            username="execution-outsider", password="test-password"
        )
        activity = self.plan_activity()
        with self.assertRaisesMessage(ValidationError, "active member with access"):
            add_execution_participant(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                activity_id=activity.pk,
                employee=outsider,
            )

    def test_responsible_employee_must_have_branch_access(self):
        outsider = User.objects.create_user(
            username="unassigned-technician", password="test-password"
        )
        with self.assertRaisesMessage(ValidationError, "responsible employee"):
            self.plan_activity(responsible_employee=outsider)

    def test_activity_cannot_be_updated_or_deleted_directly(self):
        activity = self.plan_activity()
        activity.title = "Silently changed"
        with self.assertRaisesMessage(ValidationError, "cannot be silently changed"):
            activity.save()
        with self.assertRaises(ValidationError):
            activity.delete()

    def test_execution_participant_is_append_only(self):
        activity = self.plan_activity()
        participant = add_execution_participant(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            activity_id=activity.pk,
            employee=self.user,
        )
        participant.employee = self.employee
        with self.assertRaises(ValidationError):
            participant.save()
        with self.assertRaises(ValidationError):
            participant.delete()

    def test_planned_activity_does_not_prevent_authorization_withdrawal(self):
        decision = self.approve_task()
        self.plan_activity()
        withdrawal = withdraw_customer_authorization(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            decision_id=decision.pk,
            decision_maker_name="Customer One",
            reason="Customer changed their mind before work started.",
        )
        self.assertEqual(withdrawal.decision, decision)

    def test_started_activity_prevents_authorization_withdrawal(self):
        decision = self.approve_task()
        activity = self.start_activity(self.plan_activity())
        with self.assertRaises(ValidationError):
            withdraw_customer_authorization(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                decision_id=decision.pk,
                decision_maker_name="Customer One",
                reason="Attempted withdrawal after work started.",
            )
        activity.refresh_from_db()
        self.assertEqual(activity.status, RepairExecutionActivity.Status.IN_PROGRESS)

    def test_missing_start_permission_prevents_execution_start(self):
        permission = OrganizationPermission.objects.get(code="repairs.execution.start")
        OrganizationRolePermission.objects.filter(
            role=self.role, permission=permission
        ).delete()
        self.approve_task()
        activity = self.plan_activity()
        with self.assertRaises(PermissionDenied):
            self.start_activity(activity)

    def test_terminal_transition_requires_work_and_outcome(self):
        self.approve_task()
        activity = self.start_activity(self.plan_activity())
        with self.assertRaises(ValidationError):
            finish_execution_activity(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                activity_id=activity.pk,
                status=RepairExecutionActivity.Status.COMPLETED,
                work_performed="",
                outcome="",
            )
        activity.refresh_from_db()
        self.assertEqual(activity.status, RepairExecutionActivity.Status.IN_PROGRESS)

    def test_only_in_progress_activity_can_be_finished(self):
        activity = self.plan_activity()
        with self.assertRaises(ValidationError):
            self.finish_activity(activity)
        activity.refresh_from_db()
        self.assertEqual(activity.status, RepairExecutionActivity.Status.PLANNED)


    def test_start_rejects_items_outside_the_selected_approved_revision(self):
        self.approve_task()
        activity = self.plan_activity()
        other_revision = self.make_issued_revision()
        with self.assertRaisesMessage(ValidationError, "Every selected execution item"):
            start_execution_activity(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                activity_id=activity.pk,
                quotation_revision_id=self.revision.pk,
                quotation_item_ids=[other_revision.items.first().pk],
            )
        activity.refresh_from_db()
        self.assertEqual(activity.status, RepairExecutionActivity.Status.PLANNED)
        self.assertFalse(activity.scope_items.exists())

    def test_start_requires_at_least_one_authorized_quotation_item(self):
        self.approve_task()
        activity = self.plan_activity()
        with self.assertRaisesMessage(ValidationError, "Select at least one quoted item"):
            start_execution_activity(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                activity_id=activity.pk,
                quotation_revision_id=self.revision.pk,
                quotation_item_ids=[],
            )
        activity.refresh_from_db()
        self.assertEqual(activity.status, RepairExecutionActivity.Status.PLANNED)

    def test_start_rejects_withdrawn_customer_approval(self):
        decision = self.approve_task()
        activity = self.plan_activity()
        withdraw_customer_authorization(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            decision_id=decision.pk,
            decision_maker_name="Customer One",
            reason="Customer withdrew before execution.",
        )
        with self.assertRaisesMessage(ValidationError, "no current customer approval"):
            self.start_activity(activity)
        activity.refresh_from_db()
        self.assertEqual(activity.status, RepairExecutionActivity.Status.PLANNED)

    def test_start_rejects_expired_customer_approval(self):
        self.approve_task()
        activity = self.plan_activity()
        from datetime import timedelta

        from django.utils import timezone

        type(self.revision).objects.filter(pk=self.revision.pk).update(
            valid_until=timezone.now() - timedelta(minutes=1)
        )
        with self.assertRaisesMessage(ValidationError, "no current customer approval"):
            self.start_activity(activity)
        activity.refresh_from_db()
        self.assertEqual(activity.status, RepairExecutionActivity.Status.PLANNED)

    def test_execution_activity_task_detail_and_actions_work_through_views(self):
        self.client.force_login(self.user)
        decision = self.approve_task()
        activity = self.plan_activity()
        detail_url = reverse(
            "repairs:task_detail",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
                "task_public_id": self.task.public_id,
            },
        )
        execution_url = detail_url + "?tab=execution"
        response = self.client.get(execution_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Repair execution")
        self.assertContains(response, activity.title)
        self.assertContains(response, 'class="execution-entry"')
        self.assertContains(response, 'class="execution-entry-summary"')
        self.assertContains(response, 'data-open-execution-dialog="execution-activity-dialog-')
        self.assertContains(response, 'class="execution-start-dialog execution-activity-dialog"')
        self.assertNotContains(response, '<details class="execution-entry"', html=False)
        self.assertContains(response, "Quotation items this activity will cover")

        partial_response = self.client.get(
            detail_url + "?tab=planning",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(partial_response.status_code, 200)
        self.assertContains(partial_response, "Activity planning")
        self.assertNotContains(partial_response, "<html", html=False)

        partial_response = self.client.get(
            execution_url,
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(partial_response.status_code, 200)
        self.assertContains(partial_response, "Repair execution")
        self.assertNotContains(partial_response, "<html", html=False)

        action_url = reverse(
            "repairs:execution_activity_action",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
                "task_public_id": self.task.public_id,
                "activity_public_id": activity.public_id,
            },
        )
        item = self.revision.items.first()
        response = self.client.post(
            action_url,
            {
                "action": "start",
                "quotation_revision": self.revision.pk,
                "quotation_items": [item.pk],
            },
        )
        self.assertEqual(
            response["Location"],
            detail_url + "?tab=execution#repair-execution-section",
        )
        activity.refresh_from_db()
        self.assertEqual(activity.status, RepairExecutionActivity.Status.IN_PROGRESS)
        self.assertEqual(activity.authorization_decision, decision)
        response = self.client.get(detail_url + "?tab=execution")
        self.assertContains(response, "Repair execution in progress")
        self.assertContains(response, "execution-activity-dialog-status")
        self.assertContains(response, "execution-status-indicator")
        self.assertNotContains(response, "Record a customer decision")
        self.assertContains(response, "Save execution")
        self.assertContains(response, 'id="execution-result-dialog-')
        self.assertContains(response, "data-open-execution-dialog")

        invalid_response = self.client.post(
            action_url,
            {
                "action": "finish",
                "status": RepairExecutionActivity.Status.COMPLETED,
                "work_performed": "",
                "outcome": "",
            },
        )
        self.assertEqual(
            invalid_response["Location"],
            detail_url + "?tab=execution#repair-execution-section",
        )
        response = self.client.get(detail_url + "?tab=execution")
        self.assertContains(response, "data-reopen-result-dialog")
        self.assertContains(response, "execution-result-dialog")
        self.assertContains(response, "Work performed")
        self.assertContains(response, "This field is required.")

        response = self.client.post(
            action_url,
            {
                "action": "finish",
                "status": RepairExecutionActivity.Status.COMPLETED,
                "work_performed": "Replaced the screen assembly.",
                "outcome": "The activity is complete; quality control remains pending.",
            },
        )
        self.assertEqual(
            response["Location"],
            detail_url + "?tab=execution#repair-execution-section",
        )
        activity.refresh_from_db()
        self.task.refresh_from_db()
        self.assertEqual(activity.status, RepairExecutionActivity.Status.COMPLETED)
        self.assertEqual(self.task.status, RepairTask.Status.IN_PROGRESS)
        response = self.client.get(detail_url + "?tab=execution")
        self.assertContains(response, "Execution outcome recorded.")
        self.assertContains(response, "data-task-status-notifications")
        self.assertContains(response, "data-status-toast")
        self.assertContains(response, "data-dismiss-status-toast")


    def test_execution_events_are_included_in_repair_order_traceability(self):
        self.approve_task()
        activity = self.plan_activity()
        add_execution_participant(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            activity_id=activity.pk,
            employee=self.user,
        )
        activity = self.start_activity(activity)
        self.finish_activity(activity)
        events = get_repair_order_audit_events(
            organization=self.organization,
            order=self.order,
            accessible_branches=[self.branch],
        )
        actions = set(events.values_list("action", flat=True))
        self.assertIn("repair_execution.activity_planned", actions)
        self.assertIn("repair_execution.participant_added", actions)
        self.assertIn("repair_execution.activity_started", actions)
        self.assertIn("repair_execution.activity_finished", actions)
