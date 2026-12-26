import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class QualityControlAssessment(models.Model):
    class Decision(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"
        BLOCKED = "blocked", "Blocked"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    repair_order = models.ForeignKey(
        "repairs.RepairOrder", on_delete=models.PROTECT, related_name="quality_control_assessments"
    )
    task = models.ForeignKey(
        "repairs.RepairTask", on_delete=models.PROTECT, related_name="quality_control_assessments"
    )
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT,
        related_name="quality_control_assessments",
    )
    branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="quality_control_assessments"
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="reviewed_quality_control_assessments",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="created_quality_control_assessments",
    )
    reassessment_of = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT,
        related_name="reassessments",
    )
    execution_activities = models.ManyToManyField(
        "repairs.RepairExecutionActivity", blank=True,
        related_name="quality_control_assessments",
    )
    title = models.CharField(max_length=180)
    notes = models.TextField(blank=True)
    decision = models.CharField(
        max_length=16, choices=Decision.choices, default=Decision.PENDING, editable=False
    )
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [
            models.Index(fields=["organization", "branch", "created_at"], name="qc_org_branch_date_idx"),
            models.Index(fields=["task", "decision"], name="qc_task_decision_idx"),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.task_id and self.repair_order_id and self.task.repair_order_id != self.repair_order_id:
            errors["task"] = "The assessment and task must belong to the same repair order."
        if self.repair_order_id and self.organization_id:
            if self.repair_order.organization_id != self.organization_id:
                errors["repair_order"] = "The repair order must belong to the assessment's organization."
        if self.repair_order_id and self.branch_id:
            if self.repair_order.operational_branch_id != self.branch_id:
                errors["branch"] = "The assessment branch must match the repair order's operational branch."
        if self.task_id and self.organization_id and self.task.organization_id != self.organization_id:
            errors["task"] = "The task must belong to the assessment's organization."
        if self.task_id and self.branch_id and self.task.branch_id != self.branch_id:
            errors["task"] = "The task must belong to the assessment's branch."
        if self.organization_id and self.branch_id and self.branch.organization_id != self.organization_id:
            errors["branch"] = "The branch must belong to the assessment's organization."
        if self.reassessment_of_id:
            previous = self.reassessment_of
            if previous.task_id != self.task_id or previous.organization_id != self.organization_id:
                errors["reassessment_of"] = "A reassessment must reference an earlier assessment for the same task and organization."
            if previous.decision == self.Decision.PENDING:
                errors["reassessment_of"] = "Only a completed assessment can be reassessed."
        if self.decision == self.Decision.PENDING and self.completed_at:
            errors["completed_at"] = "A pending assessment cannot have a completion timestamp."
        if self.decision != self.Decision.PENDING and not self.completed_at:
            errors["completed_at"] = "A completed assessment must have a completion timestamp."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.pk:
            previous = type(self).objects.get(pk=self.pk)
            immutable_fields = (
                "public_id", "repair_order_id", "task_id", "organization_id", "branch_id",
                "reviewer_id", "created_by_id", "reassessment_of_id", "title", "created_at",
            )
            if any(getattr(previous, field) != getattr(self, field) for field in immutable_fields):
                raise ValidationError("Quality-control assessment details cannot be silently changed.")
            if previous.decision != self.Decision.PENDING:
                raise ValidationError("Completed quality-control assessments are immutable; create a reassessment instead.")
            if previous.decision != self.decision and not getattr(self, "_allow_decision_transition", False):
                raise ValidationError("Assessment decisions must be recorded through the quality-control service.")
        elif self.decision != self.Decision.PENDING or self.completed_at:
            raise ValidationError("New quality-control assessments must begin pending.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Quality-control assessments are historical records and cannot be deleted.")


class QualityControlCheck(models.Model):
    class Result(models.TextChoices):
        PENDING = "pending", "Pending"
        PASSED = "passed", "Passed"
        FAILED = "failed", "Failed"
        INCONCLUSIVE = "inconclusive", "Inconclusive"
        NOT_PERFORMED = "not_performed", "Not performed"
        NOT_APPLICABLE = "not_applicable", "Not applicable"

    assessment = models.ForeignKey(
        QualityControlAssessment, on_delete=models.PROTECT, related_name="checks"
    )
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    expected_result = models.TextField(blank=True)
    is_required = models.BooleanField(default=True)
    position = models.PositiveIntegerField(default=0)
    result = models.CharField(max_length=20, choices=Result.choices, default=Result.PENDING)
    actual_result = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="recorded_quality_control_checks",
    )
    recorded_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["assessment", "position"], name="qc_assessment_check_position_uniq"),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.assessment_id and self.assessment.decision != QualityControlAssessment.Decision.PENDING:
            errors["assessment"] = "Checks cannot be changed after an assessment is completed."
        if self.result == self.Result.PENDING:
            if self.recorded_by_id or self.recorded_at:
                errors["recorded_at"] = "Pending checks cannot have a recorded result timestamp or reviewer."
        else:
            if not self.recorded_by_id or not self.recorded_at:
                errors["recorded_at"] = "A recorded check result must identify who recorded it and when."
            if self.result in {self.Result.PASSED, self.Result.FAILED, self.Result.INCONCLUSIVE} and not self.actual_result.strip():
                errors["actual_result"] = "Record the observed result for this check."
            if self.result in {self.Result.NOT_APPLICABLE, self.Result.NOT_PERFORMED} and not self.notes.strip():
                errors["notes"] = "Explain why this check was not applicable or could not be performed."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.pk:
            previous = type(self).objects.select_related("assessment").get(pk=self.pk)
            if previous.assessment.decision != QualityControlAssessment.Decision.PENDING:
                raise ValidationError("Checks belonging to completed assessments are immutable.")
            immutable_fields = ("assessment_id", "title", "description", "expected_result", "is_required", "position", "created_at")
            if any(getattr(previous, field) != getattr(self, field) for field in immutable_fields):
                raise ValidationError("Assessment criteria are snapshots and cannot be silently changed.")
            result_fields = ("result", "actual_result", "notes", "recorded_by_id", "recorded_at")
            result_changed = any(
                getattr(previous, field) != getattr(self, field) for field in result_fields
            )
            if previous.result != self.Result.PENDING and result_changed:
                raise ValidationError("Recorded quality-control check results cannot be overwritten.")
            if result_changed and not getattr(self, "_allow_result_transition", False):
                raise ValidationError("Quality-control results must be recorded through the authorized service.")
        self.full_clean()
        if hasattr(self, "_allow_result_transition"):
            delattr(self, "_allow_result_transition")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Quality-control checks are historical records and cannot be deleted.")
