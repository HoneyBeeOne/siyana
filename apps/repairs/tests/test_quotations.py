from datetime import timedelta
from decimal import Decimal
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
from apps.repairs.models import QuotationRevision, RepairOrder, RepairTask
from apps.repairs.services import (
    cancel_quotation_revision,
    create_quotation_draft,
    create_quotation_revision,
    expire_quotation_revision,
    issue_quotation_revision,
    update_quotation_draft,
)

User = get_user_model()


class QuotationDraftWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="quote-manager", password="test-password")
        self.organization = Organization.objects.create(name="Quote Org", slug="quote-org")
        self.membership = OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
            status=OrganizationMembership.Status.ACTIVE,
        )
        self.branch = Branch.objects.create(
            organization=self.organization, name="Maadi", code="quote-maadi"
        )
        OrganizationMembershipBranch.objects.create(membership=self.membership, branch=self.branch)
        self.role = OrganizationRole.objects.create(
            organization=self.organization, name="Quote Manager", code="quote-manager"
        )
        self.inspect_permission = self.grant("repairs.inspect")
        self.quote_permission = self.grant("repairs.quotations.manage")
        self.issue_permission = self.grant("repairs.quotations.issue")
        self.lifecycle_permission = self.grant("repairs.quotations.lifecycle")
        self.customer = Customer.objects.create(
            organization=self.organization,
            display_name="Quotation Customer",
            phone_number="+201000000987",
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
            customer_reported_issue="Charging is intermittent.",
            received_at=timezone.now(),
        )
        self.task = self.make_task(self.order, "Charging port repair")
        self.organization_context = resolve_organization_context(
            user=self.user, organization_id=self.organization.pk
        )
        self.branch_context = resolve_branch_context(
            organization_context=self.organization_context, branch_id=self.branch.pk
        )

    def grant(self, code):
        permission, _ = OrganizationPermission.objects.get_or_create(
            code=code, defaults={"name": code}
        )
        OrganizationRolePermission.objects.get_or_create(role=self.role, permission=permission)
        OrganizationMembershipRole.objects.get_or_create(membership=self.membership, role=self.role)
        return permission

    def make_task(self, order, title):
        return RepairTask.objects.create(
            repair_order=order,
            organization=self.organization,
            branch=self.branch,
            task_type=RepairTask.TaskType.REPAIR,
            title=title,
            description=f"Proposed scope for {title}.",
            created_by=self.user,
        )

    def item_data(self, task=None, **overrides):
        values = {
            "task": task or self.task,
            "description": "Replace charging port assembly",
            "quantity": Decimal("2.00"),
            "unit_price": Decimal("2500.00"),
            "discount_amount": Decimal("100.00"),
            "tax_amount": Decimal("50.00"),
        }
        values.update(overrides)
        return values

    def create_draft(self, items=None):
        return create_quotation_draft(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            repair_order=self.order,
            items=[self.item_data()] if items is None else items,
            terms="Estimate valid subject to inspection.",
        )

    def test_quotation_permission_is_separate(self):
        OrganizationRolePermission.objects.filter(
            role=self.role, permission=self.quote_permission
        ).delete()
        with self.assertRaises(PermissionDenied):
            self.create_draft()
        self.assertFalse(QuotationRevision.objects.exists())

    def test_create_draft_calculates_egp_totals_server_side(self):
        revision = self.create_draft()
        item = revision.items.get()
        self.assertEqual(revision.currency, "EGP")
        self.assertEqual(item.line_total, Decimal("4950.00"))
        self.assertEqual(revision.subtotal, Decimal("5000.00"))
        self.assertEqual(revision.discount_total, Decimal("100.00"))
        self.assertEqual(revision.tax_total, Decimal("50.00"))
        self.assertEqual(revision.grand_total, Decimal("4950.00"))
        self.assertEqual(revision.status, QuotationRevision.Status.DRAFT)
        event = AuditEvent.objects.get(
            entity_type="quotation", entity_id=str(revision.quotation_id)
        )
        self.assertEqual(event.action, "quotation.draft_created")
        self.assertEqual(event.details["grand_total"], "4950.00")

    def test_task_from_another_order_is_rejected_atomically(self):
        other_order = RepairOrder.objects.create(
            organization=self.organization,
            customer=self.customer,
            device=self.device,
            registration_branch=self.branch,
            operational_branch=self.branch,
            customer_reported_issue="Other issue.",
            received_at=timezone.now(),
        )
        other_task = self.make_task(other_order, "Unrelated repair")
        with self.assertRaises(ValidationError):
            self.create_draft([self.item_data(task=other_task)])
        self.assertFalse(QuotationRevision.objects.exists())
        self.assertFalse(AuditEvent.objects.filter(entity_type="quotation").exists())

    def test_empty_quotation_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_draft([])
        self.assertFalse(QuotationRevision.objects.exists())

    def test_unsupported_currency_is_rejected(self):
        revision = self.create_draft()
        revision.currency = "USD"
        with self.assertRaises(ValidationError):
            revision.save()

    def test_draft_can_be_updated_and_totals_recalculated(self):
        revision = self.create_draft()
        original_item = revision.items.get()
        updated = self.item_data(
            description="Replace charging port flex",
            quantity=Decimal("1.00"),
            unit_price=Decimal("3000.00"),
            discount_amount=Decimal("0.00"),
            tax_amount=Decimal("0.00"),
        )
        updated["id"] = original_item.pk
        revision = update_quotation_draft(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=revision.pk,
            items=[updated],
            terms="Updated terms.",
        )
        original_item.refresh_from_db()
        self.assertEqual(revision.items.count(), 1)
        self.assertEqual(original_item.description, "Replace charging port flex")
        self.assertEqual(revision.grand_total, Decimal("3000.00"))
        self.assertEqual(revision.terms, "Updated terms.")
        self.assertTrue(
            AuditEvent.objects.filter(
                action="quotation.draft_updated", entity_id=str(revision.quotation_id)
            ).exists()
        )

    def test_non_draft_items_cannot_be_changed_or_deleted(self):
        revision = self.create_draft()
        revision = issue_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=revision.pk,
        )
        item = revision.items.get()
        item.description = "Changed after issue"
        with self.assertRaises(ValidationError):
            item.save()
        with self.assertRaises(ValidationError):
            item.delete()
        revision.terms = "Attempt to rewrite the issued proposal."
        with self.assertRaises(ValidationError):
            revision.save()
        revision.refresh_from_db()
        revision.status = QuotationRevision.Status.DRAFT
        with self.assertRaises(ValidationError):
            revision.save()

    def test_issue_records_actor_and_freezes_revision(self):
        revision = self.create_draft()
        issued = issue_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=revision.pk,
        )
        self.assertEqual(issued.status, QuotationRevision.Status.ISSUED)
        self.assertEqual(issued.issued_by, self.user)
        self.assertIsNotNone(issued.issued_at)
        self.assertTrue(AuditEvent.objects.filter(action="quotation.revision_issued").exists())
        with self.assertRaises(ValidationError):
            revision.status = QuotationRevision.Status.CANCELLED
            revision.save()

    def test_issue_permission_is_separate_from_draft_management(self):
        OrganizationRolePermission.objects.filter(role=self.role, permission=self.issue_permission).delete()
        revision = self.create_draft()
        with self.assertRaises(PermissionDenied):
            issue_quotation_revision(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                revision_id=revision.pk,
            )
        revision.refresh_from_db()
        self.assertEqual(revision.status, QuotationRevision.Status.DRAFT)

    def test_successor_revision_preserves_source_and_supersedes_on_issue(self):
        source = self.create_draft()
        source = issue_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=source.pk,
        )
        original_item = source.items.get()
        successor = create_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            source_revision_id=source.pk,
            reason="Customer requested a different repair option.",
        )
        self.assertEqual(successor.revision_number, 2)
        self.assertEqual(successor.items.get().description, original_item.description)
        successor_item = successor.items.get()
        successor_item.description = "Updated replacement option"
        successor_item.save()
        original_item.refresh_from_db()
        self.assertEqual(original_item.description, "Replace charging port assembly")
        successor = issue_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=successor.pk,
        )
        source.refresh_from_db()
        self.assertEqual(source.status, QuotationRevision.Status.SUPERSEDED)
        self.assertEqual(source.superseded_by_revision, successor)
        self.assertEqual(source.superseded_by, self.user)
        self.assertEqual(successor.status, QuotationRevision.Status.ISSUED)
        self.assertTrue(AuditEvent.objects.filter(action="quotation.revision_superseded").exists())

    def test_cancellation_requires_reason_and_preserves_actor(self):
        revision = self.create_draft()
        revision = issue_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=revision.pk,
        )
        with self.assertRaises(ValidationError):
            cancel_quotation_revision(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                revision_id=revision.pk,
                reason="  ",
            )
        cancelled = cancel_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=revision.pk,
            reason="Customer no longer wants this proposal.",
        )
        self.assertEqual(cancelled.status, QuotationRevision.Status.CANCELLED)
        self.assertEqual(cancelled.cancelled_by, self.user)
        self.assertEqual(cancelled.cancellation_reason, "Customer no longer wants this proposal.")

    def test_expiry_requires_passed_validity_deadline(self):
        revision = self.create_draft()
        revision.valid_until = timezone.now() + timedelta(days=1)
        revision.save(update_fields=["valid_until"])
        revision = issue_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=revision.pk,
        )
        with self.assertRaises(ValidationError):
            expire_quotation_revision(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                revision_id=revision.pk,
            )
        deadline = revision.valid_until
        with patch("django.utils.timezone.now", return_value=deadline + timedelta(seconds=1)):
            expired = expire_quotation_revision(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                revision_id=revision.pk,
            )
        self.assertEqual(expired.status, QuotationRevision.Status.EXPIRED)
        self.assertEqual(expired.expired_by, self.user)
        self.assertIsNotNone(expired.expired_at)

    def test_lifecycle_permissions_are_separate(self):
        OrganizationRolePermission.objects.filter(role=self.role, permission=self.lifecycle_permission).delete()
        revision = self.create_draft()
        revision = issue_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=revision.pk,
        )
        with self.assertRaises(PermissionDenied):
            cancel_quotation_revision(
                organization_context=self.organization_context,
                branch_context=self.branch_context,
                revision_id=revision.pk,
                reason="Withdrawn.",
            )

    def test_order_page_exposes_draft_creation_only_with_permission(self):
        self.client.force_login(self.user)
        from django.urls import reverse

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
        self.assertContains(response, "Create a draft quotation")
        OrganizationRolePermission.objects.filter(
            role=self.role, permission=self.quote_permission
        ).delete()
        response = self.client.get(url)
        self.assertNotContains(response, "Create a draft quotation")

    def test_draft_creation_page_saves_task_linked_egp_item(self):
        self.client.force_login(self.user)
        from django.urls import reverse

        url = reverse(
            "repairs:quotation_create",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
            },
        )
        response = self.client.post(
            url,
            {
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "50",
                "items-0-task": str(self.task.pk),
                "items-0-description": "Replace charging port assembly",
                "items-0-quantity": "1.00",
                "items-0-unit_price": "1250.00",
                "items-0-discount_amount": "0.00",
                "items-0-tax_amount": "0.00",
                "quotation-terms": "Draft terms.",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "repairs/quotation_saved.html")
        self.assertContains(response, "Draft quotation saved")
        self.assertContains(response, "http-equiv=\"refresh\"", html=False)
        revision = QuotationRevision.objects.get()
        self.assertEqual(revision.items.get().task, self.task)
        self.assertEqual(revision.grand_total, Decimal("1250.00"))

    def test_order_page_shows_issue_control_only_with_issue_permission(self):
        self.create_draft()
        self.client.force_login(self.user)
        from django.urls import reverse

        url = reverse("repairs:order_detail", kwargs={
            "organization_id": self.organization.pk, "branch_id": self.branch.pk,
            "public_id": self.order.public_id,
        })
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Issue quotation")
        self.assertContains(response, "View proposal details")
        OrganizationRolePermission.objects.filter(role=self.role, permission=self.issue_permission).delete()
        response = self.client.get(url)
        self.assertNotContains(response, "Issue quotation")

    def test_lifecycle_view_issues_draft_and_redirects_to_order(self):
        revision = self.create_draft()
        self.client.force_login(self.user)
        from django.urls import reverse

        url = reverse("repairs:quotation_lifecycle", kwargs={
            "organization_id": self.organization.pk, "branch_id": self.branch.pk,
            "public_id": self.order.public_id, "quotation_public_id": revision.quotation.public_id,
            "revision_number": revision.revision_number,
        })
        response = self.client.post(url, {"action": "issue"})
        self.assertEqual(response.status_code, 302)
        revision.refresh_from_db()
        self.assertEqual(revision.status, QuotationRevision.Status.ISSUED)
        self.assertEqual(response["Location"], reverse("repairs:order_detail", kwargs={
            "organization_id": self.organization.pk, "branch_id": self.branch.pk,
            "public_id": self.order.public_id,
        }))

    def test_lifecycle_view_cancels_issued_revision_with_reason(self):
        revision = self.create_draft()
        revision = issue_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=revision.pk,
        )
        self.client.force_login(self.user)
        from django.urls import reverse

        url = reverse("repairs:quotation_lifecycle", kwargs={
            "organization_id": self.organization.pk, "branch_id": self.branch.pk,
            "public_id": self.order.public_id, "quotation_public_id": revision.quotation.public_id,
            "revision_number": revision.revision_number,
        })
        response = self.client.post(url, {"action": "cancel", "reason": "Proposal withdrawn by the business."})
        self.assertEqual(response.status_code, 302)
        revision.refresh_from_db()
        self.assertEqual(revision.status, QuotationRevision.Status.CANCELLED)
        self.assertEqual(revision.cancellation_reason, "Proposal withdrawn by the business.")

    def test_lifecycle_view_prepares_successor_draft(self):
        revision = self.create_draft()
        revision = issue_quotation_revision(
            organization_context=self.organization_context,
            branch_context=self.branch_context,
            revision_id=revision.pk,
        )
        self.client.force_login(self.user)
        from django.urls import reverse

        url = reverse("repairs:quotation_lifecycle", kwargs={
            "organization_id": self.organization.pk, "branch_id": self.branch.pk,
            "public_id": self.order.public_id, "quotation_public_id": revision.quotation.public_id,
            "revision_number": revision.revision_number,
        })
        response = self.client.post(url, {"action": "revise", "reason": "Updated scope requested."})
        self.assertEqual(response.status_code, 302)
        successor = QuotationRevision.objects.get(quotation=revision.quotation, revision_number=2)
        self.assertEqual(successor.status, QuotationRevision.Status.DRAFT)
        self.assertEqual(successor.revision_reason, "Updated scope requested.")
        self.assertIn("/revisions/2/edit/", response["Location"])

    def test_quotation_events_appear_in_order_traceability(self):
        self.grant("audit.view")
        self.create_draft()
        self.client.force_login(self.user)
        from django.urls import reverse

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
        self.assertContains(response, "Quotation Draft Created")

    def test_draft_edit_page_updates_existing_item(self):
        revision = self.create_draft()
        item = revision.items.get()
        self.client.force_login(self.user)
        from django.urls import reverse

        url = reverse(
            "repairs:quotation_edit",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
                "quotation_public_id": revision.quotation.public_id,
                "revision_number": revision.revision_number,
            },
        )
        get_response = self.client.get(url)
        self.assertEqual(get_response.status_code, 200)
        self.assertEqual(len(get_response.context["formset"].forms), 1)
        self.assertContains(get_response, "Live quotation total")
        self.assertContains(get_response, "Valid until (optional)")
        self.assertContains(get_response, "quotation-editor.js")
        self.assertContains(get_response, "EGP <span data-grand-total>0.00</span>", html=True)
        response = self.client.post(
            url,
            {
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "1",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "50",
                "items-0-id": str(item.pk),
                "items-0-task": str(self.task.pk),
                "items-0-description": "Updated charging port work",
                "items-0-quantity": "1.00",
                "items-0-unit_price": "1800.00",
                "items-0-discount_amount": "0.00",
                "items-0-tax_amount": "0.00",
                "quotation-terms": "Revised draft terms.",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "repairs/quotation_saved.html")
        revision.refresh_from_db()
        item.refresh_from_db()
        self.assertEqual(item.description, "Updated charging port work")
        self.assertEqual(revision.grand_total, Decimal("1800.00"))
        self.assertEqual(revision.terms, "Revised draft terms.")

    def test_draft_creation_page_requires_quotation_permission(self):
        self.client.force_login(self.user)
        from django.urls import reverse

        url = reverse(
            "repairs:quotation_create",
            kwargs={
                "organization_id": self.organization.pk,
                "branch_id": self.branch.pk,
                "public_id": self.order.public_id,
            },
        )
        OrganizationRolePermission.objects.filter(
            role=self.role, permission=self.quote_permission
        ).delete()
        self.assertEqual(self.client.get(url).status_code, 403)
