from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class AppendOnlyAuthorizationRecord(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.pk is not None and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError(
                "Customer authorization records are append-only and cannot be updated."
            )
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            "Customer authorization records are append-only and cannot be deleted."
        )


class CustomerDecision(AppendOnlyAuthorizationRecord):
    class Outcome(models.TextChoices):
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    class Method(models.TextChoices):
        IN_PERSON = "in_person", "In person"

    repair_order = models.ForeignKey(
        "repairs.RepairOrder", on_delete=models.PROTECT, related_name="customer_decisions"
    )
    task = models.ForeignKey(
        "repairs.RepairTask", on_delete=models.PROTECT, related_name="customer_decisions"
    )
    quotation = models.ForeignKey(
        "repairs.Quotation", on_delete=models.PROTECT, related_name="customer_decisions"
    )
    quotation_revision = models.ForeignKey(
        "repairs.QuotationRevision", on_delete=models.PROTECT, related_name="customer_decisions"
    )
    outcome = models.CharField(max_length=12, choices=Outcome.choices)
    decision_maker_name = models.CharField(max_length=180)
    decision_maker_relationship = models.CharField(max_length=120, blank=True)
    method = models.CharField(max_length=20, choices=Method.choices, default=Method.IN_PERSON)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_customer_decisions",
    )
    recorded_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["recorded_at", "pk"]
        indexes = [
            models.Index(
                fields=["task", "quotation_revision", "recorded_at"],
                name="cust_decision_task_rev_idx",
            ),
            models.Index(
                fields=["repair_order", "recorded_at"], name="cust_decision_order_date_idx"
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.quotation_revision_id and self.quotation_id:
            if self.quotation_revision.quotation_id != self.quotation_id:
                errors["quotation_revision"] = "The revision must belong to the selected quotation."
        if self.quotation_id and self.repair_order_id and self.task_id:
            if (
                self.quotation.repair_order_id != self.repair_order_id
                or self.quotation.organization_id != self.task.organization_id
                or self.quotation.branch_id != self.task.branch_id
            ):
                errors["quotation"] = (
                    "The quotation must belong to the task's repair order and branch."
                )
        if self.task_id and self.repair_order_id:
            if self.task.repair_order_id != self.repair_order_id:
                errors["task"] = "The task must belong to the selected repair order."
        if self.quotation_revision_id and self.task_id:
            if not self.quotation_revision.items.filter(task_id=self.task_id).exists():
                errors["task"] = "The selected quotation revision does not include this task."
            if self.quotation_revision.status != "issued":
                errors["quotation_revision"] = (
                    "A customer decision requires an issued quotation revision."
                )
            if (
                self.quotation_revision.valid_until
                and self.quotation_revision.valid_until <= timezone.now()
            ):
                errors["quotation_revision"] = (
                    "An expired quotation revision cannot receive a customer decision."
                )
        if self.task_id and self.task.status not in {
            "identified",
            "awaiting_quotation",
            "awaiting_customer_decision",
            "ready_to_start",
            "awaiting_parts",
        }:
            errors["task"] = (
                "A customer decision can only be recorded before repair execution starts."
            )
        if not self.decision_maker_name.strip():
            errors["decision_maker_name"] = "Enter the name of the customer or representative."
        if errors:
            raise ValidationError(errors)


class AuthorizationWithdrawal(AppendOnlyAuthorizationRecord):
    decision = models.OneToOneField(
        CustomerDecision, on_delete=models.PROTECT, related_name="withdrawal"
    )
    decision_maker_name = models.CharField(max_length=180)
    decision_maker_relationship = models.CharField(max_length=120, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_authorization_withdrawals",
    )
    withdrawn_at = models.DateTimeField(auto_now_add=True)
    reason = models.TextField()

    class Meta:
        ordering = ["withdrawn_at", "pk"]

    def clean(self):
        super().clean()
        errors = {}
        if self.decision_id and self.decision.outcome != CustomerDecision.Outcome.APPROVED:
            errors["decision"] = "Only an approved customer decision can be withdrawn."
        if not self.decision_maker_name.strip():
            errors["decision_maker_name"] = "Enter the name of the customer or representative."
        if not self.reason.strip():
            errors["reason"] = "A withdrawal reason is required."
        if errors:
            raise ValidationError(errors)
