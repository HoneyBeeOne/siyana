import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class RepairTask(models.Model):
    class TaskType(models.TextChoices):
        REPAIR = "repair", "Repair"
        REPLACEMENT = "replacement", "Replacement"
        SOFTWARE_SERVICE = "software_service", "Software service"
        OTHER = "other", "Other service"

    class Status(models.TextChoices):
        IDENTIFIED = "identified", "Identified"
        AWAITING_QUOTATION = "awaiting_quotation", "Awaiting quotation"
        AWAITING_CUSTOMER_DECISION = "awaiting_customer_decision", "Awaiting customer decision"
        READY_TO_START = "ready_to_start", "Ready to start"
        AWAITING_PARTS = "awaiting_parts", "Awaiting parts"
        IN_PROGRESS = "in_progress", "In progress"
        AWAITING_QUALITY_CONTROL = "awaiting_quality_control", "Awaiting quality control"
        QUALITY_CONTROL_FAILED = "quality_control_failed", "Quality control failed"
        READY_FOR_HANDOVER = "ready_for_handover", "Ready for handover"
        COMPLETED = "completed", "Completed"
        ON_HOLD = "on_hold", "On hold"
        UNABLE_TO_PROCEED = "unable_to_proceed", "Unable to proceed"
        CANCELLED = "cancelled", "Cancelled"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    repair_order = models.ForeignKey(
        "repairs.RepairOrder", on_delete=models.PROTECT, related_name="tasks"
    )
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="repair_tasks"
    )
    branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="repair_tasks"
    )
    originating_activity = models.ForeignKey(
        "repairs.InspectionActivity",
        on_delete=models.PROTECT,
        related_name="proposed_tasks",
        null=True,
        blank=True,
    )
    findings = models.ManyToManyField(
        "repairs.DiagnosticFinding", blank=True, related_name="repair_tasks"
    )
    task_type = models.CharField(max_length=24, choices=TaskType.choices)
    title = models.CharField(max_length=180)
    description = models.TextField()
    status = models.CharField(
        max_length=32, choices=Status.choices, default=Status.IDENTIFIED, editable=False
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_repair_tasks"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [
            models.Index(fields=["organization", "branch", "created_at"], name="task_org_branch_date_idx"),
            models.Index(fields=["repair_order", "status"], name="task_order_status_idx"),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.repair_order_id and self.organization_id:
            if self.repair_order.organization_id != self.organization_id:
                errors["repair_order"] = "The task and repair order must belong to the same organization."
        if self.repair_order_id and self.branch_id:
            if self.repair_order.operational_branch_id != self.branch_id:
                errors["branch"] = "The task branch must match the repair order's operational branch."
        if self.organization_id and self.branch_id:
            if self.branch.organization_id != self.organization_id:
                errors["branch"] = "The branch must belong to the task's organization."
        if self.originating_activity_id and self.repair_order_id:
            if (
                self.originating_activity.repair_order_id != self.repair_order_id
                or self.originating_activity.organization_id != self.organization_id
                or self.originating_activity.branch_id != self.branch_id
            ):
                errors["originating_activity"] = "The originating activity must belong to this repair order and branch."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Repair tasks cannot be deleted. Use a recorded lifecycle outcome.")
