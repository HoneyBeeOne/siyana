import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class RepairExecutionActivity(models.Model):
    class ActivityType(models.TextChoices):
        DISASSEMBLY = "disassembly", "Disassembly"
        COMPONENT_REPAIR = "component_repair", "Component repair"
        COMPONENT_REPLACEMENT = "component_replacement", "Component replacement"
        REASSEMBLY = "reassembly", "Reassembly"
        SOFTWARE_SERVICE = "software_service", "Software service"
        FUNCTIONAL_CHECK = "functional_check", "Functional check"
        OTHER = "other", "Other repair activity"

    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"
        INTERRUPTED = "interrupted", "Interrupted"
        UNABLE_TO_COMPLETE = "unable_to_complete", "Unable to complete"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    repair_order = models.ForeignKey(
        "repairs.RepairOrder", on_delete=models.PROTECT, related_name="execution_activities"
    )
    task = models.ForeignKey(
        "repairs.RepairTask", on_delete=models.PROTECT, related_name="execution_activities"
    )
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="repair_execution_activities"
    )
    branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="repair_execution_activities"
    )
    activity_type = models.CharField(max_length=32, choices=ActivityType.choices)
    title = models.CharField(max_length=180)
    description = models.TextField()
    responsible_employee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="responsible_repair_execution_activities",
    )
    authorization_decision = models.ForeignKey(
        "repairs.CustomerDecision", null=True, blank=True, on_delete=models.PROTECT,
        related_name="execution_activities",
    )
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.PLANNED, editable=False
    )
    work_performed = models.TextField(blank=True)
    outcome = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="created_repair_execution_activities",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at", "pk"]
        indexes = [
            models.Index(fields=["organization", "branch", "created_at"], name="exec_org_branch_date_idx"),
            models.Index(fields=["task", "status"], name="exec_task_status_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(status="planned", started_at__isnull=True, finished_at__isnull=True)
                    | Q(status="in_progress", started_at__isnull=False, finished_at__isnull=True)
                    | Q(
                        status__in=["completed", "interrupted", "unable_to_complete"],
                        started_at__isnull=False,
                        finished_at__isnull=False,
                    )
                ),
                name="exec_activity_timestamps_consistent",
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.task_id and self.repair_order_id:
            if self.task.repair_order_id != self.repair_order_id:
                errors["task"] = "The execution activity and task must belong to the same repair order."
        if self.repair_order_id and self.organization_id:
            if self.repair_order.organization_id != self.organization_id:
                errors["repair_order"] = "The repair order must belong to the activity's organization."
        if self.repair_order_id and self.branch_id:
            if self.repair_order.operational_branch_id != self.branch_id:
                errors["branch"] = "The activity branch must match the repair order's operational branch."
        if self.task_id and self.organization_id and self.task.organization_id != self.organization_id:
            errors["task"] = "The task must belong to the activity's organization."
        if self.task_id and self.branch_id and self.task.branch_id != self.branch_id:
            errors["task"] = "The task must belong to the activity's branch."
        if self.organization_id and self.branch_id and self.branch.organization_id != self.organization_id:
            errors["branch"] = "The branch must belong to the activity's organization."
        if self.authorization_decision_id and self.task_id:
            if (
                self.authorization_decision.task_id != self.task_id
                or self.authorization_decision.outcome != "approved"
            ):
                errors["authorization_decision"] = "The authorization must be an approval for this repair task."
        if self.status == self.Status.PLANNED and self.authorization_decision_id:
            errors["authorization_decision"] = (
                "Customer authorization is bound when execution starts, not when an activity is planned."
            )
        if self.status != self.Status.PLANNED and not self.authorization_decision_id:
            errors["authorization_decision"] = (
                "Started execution activities must reference the approval that authorized them."
            )
        if self.status in {
            self.Status.COMPLETED, self.Status.INTERRUPTED, self.Status.UNABLE_TO_COMPLETE
        }:
            if not self.work_performed.strip():
                errors["work_performed"] = "Record the work performed before closing this activity."
            if not self.outcome.strip():
                errors["outcome"] = "Record the activity outcome before closing this activity."
        if self.started_at and self.finished_at and self.finished_at < self.started_at:
            errors["finished_at"] = "An activity cannot finish before it starts."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        allow_transition = getattr(self, "_allow_execution_transition", False)
        try:
            if self.pk is None and self.status != self.Status.PLANNED:
                raise ValidationError("New execution activities must begin in the planned state.")
            if self.pk:
                previous = type(self).objects.get(pk=self.pk)
                protected_fields = (
                    "public_id", "repair_order_id", "task_id", "organization_id", "branch_id",
                    "activity_type", "title", "description", "responsible_employee_id",
                    "created_by_id", "created_at",
                )
                if any(
                    getattr(previous, field) != getattr(self, field)
                    for field in protected_fields
                ):
                    raise ValidationError(
                        "Planned execution details and responsibility cannot be silently changed."
                    )
                mutable_fields = (
                    "status", "authorization_decision_id", "work_performed", "outcome",
                    "started_at", "finished_at",
                )
                if any(
                    getattr(previous, field) != getattr(self, field)
                    for field in mutable_fields
                ) and not allow_transition:
                    raise ValidationError(
                        "Execution lifecycle and results must be changed through authorized services."
                    )
            self.full_clean()
            return super().save(*args, **kwargs)
        finally:
            if hasattr(self, "_allow_execution_transition"):
                delattr(self, "_allow_execution_transition")

    def delete(self, *args, **kwargs):
        raise ValidationError("Repair execution activities are historical records and cannot be deleted.")

    def __str__(self):
        return self.title


class RepairExecutionParticipant(models.Model):
    activity = models.ForeignKey(
        RepairExecutionActivity, on_delete=models.PROTECT, related_name="participant_records"
    )
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="repair_execution_participations",
    )
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="added_repair_execution_participants",
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["added_at", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["activity", "employee"], name="exec_activity_employee_uniq")
        ]

    def clean(self):
        super().clean()
        if self.activity_id and self.employee_id == self.activity.responsible_employee_id:
            raise ValidationError({"employee": "The responsible employee is already recorded separately."})

    def save(self, *args, **kwargs):
        if self.pk is not None and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Execution participation records cannot be changed.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Execution participation records cannot be deleted.")


class RepairExecutionScopeItem(models.Model):
    activity = models.ForeignKey(
        RepairExecutionActivity,
        on_delete=models.PROTECT,
        related_name="scope_items",
    )
    quotation_item = models.ForeignKey(
        "repairs.QuotationItem",
        on_delete=models.PROTECT,
        related_name="execution_scope_records",
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_repair_execution_scope_items",
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["activity", "quotation_item"],
                name="exec_activity_quote_item_uniq",
            ),
        ]

    def clean(self):
        super().clean()
        if self.activity_id and self.quotation_item_id:
            decision = self.activity.authorization_decision
            if decision is None:
                raise ValidationError(
                    {"activity": "Execution scope requires a bound customer authorization."}
                )
            if (
                self.quotation_item.task_id != self.activity.task_id
                or self.quotation_item.revision_id != decision.quotation_revision_id
            ):
                raise ValidationError(
                    {"quotation_item": "The selected item is outside this activity's authorized task scope."}
                )

    def save(self, *args, **kwargs):
        if self.pk is not None and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Execution scope records cannot be changed.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Execution scope records cannot be deleted.")
