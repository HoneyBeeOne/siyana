from datetime import timedelta
from decimal import Decimal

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
    AuthorizationWithdrawal,
    CustomerDecision,
    QuotationRevision,
    RepairOrder,
    RepairTask,
)
from apps.repairs.services import (
    create_quotation_draft,
    create_quotation_revision,
    get_task_authorization,
    issue_quotation_revision,
    record_customer_decision,
    withdraw_customer_authorization,
)

User = get_user_model()


class CustomerAuthorizationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="authorization-recorder", password="test-password"
        )
        self.organization = Organization.objects.create(
            name="Authorization Org", slug="authorization-org"
        )
        self.membership = OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
            status=OrganizationMembership.Status.ACTIVE,
        )
        self.branch = Branch.objects.create(
            organization=self.organization, name="Maadi", code="authorization-maadi"
        )
        OrganizationMembershipBranch.objects.create(membership=self.membership, branch=self.branch)
        self.role = OrganizationRole.objects.create(
            organization=self.organization, name="Authorization Staff", code="authorization-staff"
        )
        self.grant("repairs.authorizations.record_decision")
        self.grant("repairs.inspect")
        self.grant("repairs.quotations.manage")
        self.grant("repairs.quotations.issue")
        self.customer = Customer.objects.create(
            organization=self.organization,
            display_name="Customer One",
            phone_number="+201000000333",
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

    def grant(self, code):
        permission, _ = OrganizationPermission.objects.get_or_create(
            code=code, defaults={"name": code}
        )
        OrganizationRolePermission.objects.get_or_create(role=self.role, permission=permission)
        OrganizationMembershipRole.objects.get_or_create(membership=self.membership, role=self.role)

    def make_issued_revision(self, *, valid_until=None, task=None):
        revision = create_quotation_draft(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            repair_order=self.order,
            items=[
                {
                    "task": task or self.task,
                    "description": "Replace screen assembly",
                    "quantity": Decimal("1.00"),
                    "unit_price": Decimal("4500.00"),
                    "discount_amount": Decimal("0.00"),
                    "tax_amount": Decimal("0.00"),
                }
            ],
            valid_until=valid_until,
        )
        return issue_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=revision.pk,
        )

    def decide(self, outcome=CustomerDecision.Outcome.APPROVED, **overrides):
        values = {
            "organization_context": self.organization_context,
            "branch_context": self.branch_context,
            "task_id": self.task.pk,
            "quotation_revision_id": self.revision.pk,
            "outcome": outcome,
            "decision_maker_name": "Customer One",
            "decision_maker_relationship": "",
            "notes": "",
        }
        values.update(overrides)
        return record_customer_decision(**values)

    def test_approval_records_customer_and_employee_separately_and_is_audited(self):
        decision = self.decide()
        self.assertEqual(decision.outcome, CustomerDecision.Outcome.APPROVED)
        self.assertEqual(decision.decision_maker_name, "Customer One")
        self.assertEqual(decision.recorded_by, self.user)
        self.assertEqual(decision.method, CustomerDecision.Method.IN_PERSON)
        self.assertEqual(
            get_task_authorization(task=self.task, quotation_revision=self.revision), decision
        )
        event = AuditEvent.objects.get(
            entity_type="repair_task",
            entity_id=str(self.task.pk),
            action="customer_decision.approved",
        )
        self.assertEqual(event.actor, self.user)
        self.assertEqual(event.details["decision_id"], decision.pk)
        self.assertEqual(event.details["quotation_revision_id"], self.revision.pk)

    def test_rejection_is_recorded_but_does_not_authorize(self):
        decision = self.decide(CustomerDecision.Outcome.REJECTED)
        self.assertEqual(decision.outcome, CustomerDecision.Outcome.REJECTED)
        self.assertIsNone(get_task_authorization(task=self.task, quotation_revision=self.revision))

    def test_later_decision_supersedes_effective_outcome_without_mutating_history(self):
        rejected = self.decide(CustomerDecision.Outcome.REJECTED)
        approved = self.decide(CustomerDecision.Outcome.APPROVED)
        self.assertEqual(self.task.customer_decisions.count(), 2)
        self.assertEqual(rejected.outcome, CustomerDecision.Outcome.REJECTED)
        self.assertEqual(approved.outcome, CustomerDecision.Outcome.APPROVED)
        self.assertEqual(
            get_task_authorization(task=self.task, quotation_revision=self.revision), approved
        )

    def test_duplicate_approval_for_same_revision_is_rejected(self):
        first_approval = self.decide(CustomerDecision.Outcome.APPROVED)
        with self.assertRaisesMessage(ValidationError, "already has an effective approval"):
            self.decide(CustomerDecision.Outcome.APPROVED)
        self.assertEqual(
            self.task.customer_decisions.filter(quotation_revision=self.revision).count(), 1
        )
        self.assertEqual(
            get_task_authorization(task=self.task, quotation_revision=self.revision),
            first_approval,
        )

    def test_duplicate_rejection_for_same_revision_is_rejected(self):
        self.decide(CustomerDecision.Outcome.REJECTED)
        with self.assertRaisesMessage(ValidationError, "already has an effective rejection"):
            self.decide(CustomerDecision.Outcome.REJECTED)
        self.assertEqual(
            self.task.customer_decisions.filter(quotation_revision=self.revision).count(), 1
        )

    def test_decision_must_be_for_issued_revision(self):
        draft = create_quotation_draft(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            repair_order=self.order,
            items=[
                {
                    "task": self.task,
                    "description": "Screen",
                    "quantity": Decimal("1.00"),
                    "unit_price": Decimal("4500.00"),
                    "discount_amount": Decimal("0.00"),
                    "tax_amount": Decimal("0.00"),
                }
            ],
        )
        with self.assertRaises(ValidationError):
            self.decide(quotation_revision_id=draft.pk)
        self.assertFalse(CustomerDecision.objects.exists())

    def test_expired_deadline_rejects_decision_and_authorization(self):
        QuotationRevision.objects.filter(pk=self.revision.pk).update(
            valid_until=timezone.now() - timedelta(minutes=1)
        )
        self.revision.refresh_from_db()
        with self.assertRaises(ValidationError):
            self.decide()
        self.assertIsNone(get_task_authorization(task=self.task, quotation_revision=self.revision))

    def test_superseded_revision_preserves_history_but_not_effective_authorization(self):
        decision = self.decide()
        successor = create_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            source_revision_id=self.revision.pk,
            reason="Updated proposal",
        )
        issue_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=successor.pk,
        )
        self.assertEqual(decision.outcome, CustomerDecision.Outcome.APPROVED)
        self.assertIsNone(get_task_authorization(task=self.task, quotation_revision=self.revision))
        self.assertIsNone(get_task_authorization(task=self.task, quotation_revision=successor))

    def test_task_without_quotation_item_cannot_receive_decision(self):
        other_task = RepairTask.objects.create(
            repair_order=self.order,
            organization=self.organization,
            branch=self.branch,
            task_type=RepairTask.TaskType.REPAIR,
            title="Other task",
            description="Separate task.",
            created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            self.decide(task_id=other_task.pk)
        self.assertFalse(CustomerDecision.objects.exists())

    def test_cancelled_task_cannot_receive_decision(self):
        RepairTask.objects.filter(pk=self.task.pk).update(status=RepairTask.Status.CANCELLED)
        with self.assertRaises(ValidationError):
            self.decide()
        self.assertFalse(CustomerDecision.objects.exists())

    def test_decision_requires_recording_permission(self):
        permission = OrganizationPermission.objects.get(
            code="repairs.authorizations.record_decision"
        )
        OrganizationRolePermission.objects.filter(role=self.role, permission=permission).delete()
        with self.assertRaises(PermissionDenied):
            self.decide()
        self.assertFalse(CustomerDecision.objects.exists())

    def test_missing_decision_is_not_authorization(self):
        self.assertIsNone(get_task_authorization(task=self.task, quotation_revision=self.revision))

    def test_decision_records_are_append_only(self):
        decision = self.decide()
        decision.notes = "Changed after the fact."
        with self.assertRaises(ValidationError):
            decision.save()
        with self.assertRaises(ValidationError):
            decision.delete()

    def test_representative_details_are_preserved(self):
        decision = self.decide(
            decision_maker_name="Authorized representative",
            decision_maker_relationship="Brother of the customer",
            notes="Customer asked representative to communicate the decision.",
        )
        self.assertEqual(decision.decision_maker_relationship, "Brother of the customer")
        self.assertIn("representative", decision.notes)

    def withdraw(self, decision, **overrides):
        values = {
            "organization_context": self.organization_context,
            "branch_context": self.branch_context,
            "decision_id": decision.pk,
            "decision_maker_name": "Customer One",
            "decision_maker_relationship": "",
            "reason": "Customer changed their mind before work began.",
        }
        values.update(overrides)
        return withdraw_customer_authorization(**values)

    def test_approval_can_be_withdrawn_before_execution_and_is_audited(self):
        self.grant("repairs.authorizations.withdraw")
        decision = self.decide()
        withdrawal = self.withdraw(decision)
        self.assertEqual(withdrawal.decision, decision)
        self.assertEqual(withdrawal.recorded_by, self.user)
        self.assertFalse(
            CustomerDecision.objects.filter(pk=decision.pk).exclude(outcome="approved").exists()
        )
        self.assertIsNone(get_task_authorization(task=self.task, quotation_revision=self.revision))
        event = AuditEvent.objects.get(
            entity_type="repair_task",
            entity_id=str(self.task.pk),
            action="customer_authorization.withdrawn",
        )
        self.assertEqual(event.details["withdrawal_id"], withdrawal.pk)

    def test_withdrawal_requires_its_separate_permission(self):
        decision = self.decide()
        with self.assertRaises(PermissionDenied):
            self.withdraw(decision)
        self.assertFalse(AuthorizationWithdrawal.objects.exists())

    def test_rejected_decision_cannot_be_withdrawn(self):
        self.grant("repairs.authorizations.withdraw")
        decision = self.decide(CustomerDecision.Outcome.REJECTED)
        with self.assertRaises(ValidationError):
            self.withdraw(decision)
        self.assertFalse(AuthorizationWithdrawal.objects.exists())

    def test_withdrawal_is_rejected_after_execution_may_have_started(self):
        self.grant("repairs.authorizations.withdraw")
        decision = self.decide()
        RepairTask.objects.filter(pk=self.task.pk).update(status=RepairTask.Status.IN_PROGRESS)
        with self.assertRaises(ValidationError):
            self.withdraw(decision)
        self.assertFalse(AuthorizationWithdrawal.objects.exists())

    def test_approval_cannot_be_withdrawn_twice(self):
        self.grant("repairs.authorizations.withdraw")
        decision = self.decide()
        self.withdraw(decision)
        with self.assertRaises(ValidationError):
            self.withdraw(decision)
        self.assertEqual(AuthorizationWithdrawal.objects.count(), 1)

    def task_detail_url(self):
        return reverse(
            "repairs:task_detail",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
                "task_public_id": self.task.public_id,
            },
        )

    def test_task_page_shows_record_form_but_history_requires_view_permission(self):
        self.client.force_login(self.user)
        response = self.client.get(self.task_detail_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Record a customer decision")
        self.assertNotContains(response, "Decision history")
        self.grant("repairs.authorizations.view")
        self.decide()
        response = self.client.get(self.task_detail_url())
        self.assertContains(response, "Decision history")
        self.assertContains(response, "Customer One")
        self.assertContains(response, "Effective approval")
        self.assertContains(response, "Customer authorized")
        self.assertContains(response, "quotation revision 1")
        self.assertNotContains(response, "This task has not been quoted or authorized.")

    def test_task_page_shows_quotation_waiting_for_customer_decision(self):
        self.grant("repairs.authorizations.view")
        self.client.force_login(self.user)
        response = self.client.get(self.task_detail_url())
        self.assertContains(response, "Quotation issued — awaiting customer decision")
        self.assertContains(response, "no effective customer approval")

    def test_task_page_shows_customer_rejection(self):
        self.grant("repairs.authorizations.view")
        self.decide(CustomerDecision.Outcome.REJECTED)
        self.client.force_login(self.user)
        response = self.client.get(self.task_detail_url())
        self.assertContains(response, "Customer decision: declined")
        self.assertNotContains(response, "Customer authorized")

    def test_task_page_records_customer_decision(self):
        self.client.force_login(self.user)
        url = reverse(
            "repairs:customer_decision_create",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
                "task_public_id": self.task.public_id,
            },
        )
        response = self.client.post(
            url,
            {
                "quotation_revision": self.revision.pk,
                "outcome": "approved",
                "decision_maker_name": "Customer One",
                "decision_maker_relationship": "",
                "notes": "Approved in person.",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            CustomerDecision.objects.filter(task=self.task, outcome="approved").exists()
        )

    def test_duplicate_decision_submission_displays_error_feedback(self):
        self.decide(CustomerDecision.Outcome.APPROVED)
        self.client.force_login(self.user)
        url = reverse(
            "repairs:customer_decision_create",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
                "task_public_id": self.task.public_id,
            },
        )
        response = self.client.post(
            url,
            {
                "quotation_revision": self.revision.pk,
                "outcome": "approved",
                "decision_maker_name": "Customer One",
                "decision_maker_relationship": "",
                "notes": "Duplicate submission.",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already has an effective approval")
        self.assertContains(response, 'role="alert"')
        self.assertNotContains(response, "Customer decision recorded: approved.")
        self.assertEqual(self.task.customer_decisions.count(), 1)

    def test_task_page_withdraws_approval_with_separate_permission(self):
        self.grant("repairs.authorizations.withdraw")
        decision = self.decide()
        self.client.force_login(self.user)
        url = reverse(
            "repairs:customer_authorization_withdraw",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
                "task_public_id": self.task.public_id,
                "decision_id": decision.pk,
            },
        )
        response = self.client.post(
            url,
            {
                "decision_maker_name": "Customer One",
                "decision_maker_relationship": "",
                "reason": "Customer called before work began.",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(AuthorizationWithdrawal.objects.filter(decision=decision).exists())

    def test_customer_decision_cannot_be_recorded_after_execution_starts(self):
        RepairTask.objects.filter(pk=self.task.pk).update(status=RepairTask.Status.IN_PROGRESS)
        with self.assertRaises(ValidationError):
            self.decide()
        self.assertFalse(CustomerDecision.objects.exists())

    def test_effective_authorization_is_not_actionable_after_terminal_task_state(self):
        decision = self.decide()
        RepairTask.objects.filter(pk=self.task.pk).update(status=RepairTask.Status.COMPLETED)
        self.assertIsNone(get_task_authorization(task=self.task, quotation_revision=self.revision))
        self.assertEqual(decision.outcome, CustomerDecision.Outcome.APPROVED)

    def test_decision_cannot_cross_branch_boundary(self):
        other_branch = Branch.objects.create(
            organization=self.organization, name="Nasr City", code="authorization-nasr-city"
        )
        other_order = RepairOrder.objects.create(
            organization=self.organization,
            customer=self.customer,
            device=self.device,
            registration_branch=other_branch,
            operational_branch=other_branch,
            customer_reported_issue="Another issue.",
            received_at=timezone.now(),
        )
        other_task = RepairTask.objects.create(
            repair_order=other_order,
            organization=self.organization,
            branch=other_branch,
            task_type=RepairTask.TaskType.REPAIR,
            title="Other branch task",
            description="Separate branch repair.",
            created_by=self.user,
        )
        with self.assertRaises(PermissionDenied):
            self.decide(task_id=other_task.pk)
        self.assertFalse(CustomerDecision.objects.exists())
