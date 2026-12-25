from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone


class InspectionActivity(models.Model):
    class ActivityType(models.TextChoices):
        INITIAL_INSPECTION = "initial_inspection", "Initial inspection"
        VISUAL_INSPECTION = "visual_inspection", "Visual inspection"
        FUNCTIONAL_TEST = "functional_test", "Functional test"
        DIAGNOSTIC = "diagnostic", "Diagnostic investigation"
        OTHER = "other", "Other examination"

    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"
        INTERRUPTED = "interrupted", "Interrupted"
        UNABLE_TO_COMPLETE = "unable_to_complete", "Unable to complete"

    repair_order = models.ForeignKey(
        "repairs.RepairOrder", on_delete=models.PROTECT, related_name="inspection_activities"
    )
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="inspection_activities"
    )
    branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="inspection_activities"
    )
    activity_type = models.CharField(max_length=32, choices=ActivityType.choices)
    title = models.CharField(max_length=160)
    scope = models.TextField()
    method = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.IN_PROGRESS)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="inspection_activities"
    )
    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-started_at", "-pk"]
        indexes = [
            models.Index(
                fields=["organization", "branch", "started_at"], name="inspect_org_branch_date_idx"
            ),
            models.Index(fields=["repair_order", "started_at"], name="inspect_order_date_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(status="completed", completed_at__isnull=False)
                    | (~Q(status="completed") & Q(completed_at__isnull=True))
                ),
                name="inspect_completed_timestamp_consistent",
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.repair_order_id and self.organization_id:
            if self.repair_order.organization_id != self.organization_id:
                errors["repair_order"] = (
                    "The activity and repair order must belong to the same organization."
                )
        if self.repair_order_id and self.branch_id:
            if self.repair_order.operational_branch_id != self.branch_id:
                errors["branch"] = (
                    "The activity branch must match the repair order's operational branch."
                )
        if self.organization_id and self.branch_id:
            if self.branch.organization_id != self.organization_id:
                errors["branch"] = "The branch must belong to the activity's organization."
        if self.status == self.Status.COMPLETED and self.completed_at is None:
            errors["completed_at"] = "Completed activities require a completion timestamp."
        if self.status != self.Status.COMPLETED and self.completed_at is not None:
            errors["completed_at"] = "Only completed activities may have a completion timestamp."
        if self.completed_at and self.started_at and self.completed_at < self.started_at:
            errors["completed_at"] = "Completion cannot be earlier than the start time."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.title


class AppendOnlyInspectionRecord(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.pk is not None and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Inspection records are append-only and cannot be updated.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Inspection records are append-only and cannot be deleted.")


class InspectionObservation(AppendOnlyInspectionRecord):
    activity = models.ForeignKey(
        InspectionActivity, on_delete=models.PROTECT, related_name="observations"
    )
    description = models.TextField()
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="inspection_observations"
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["recorded_at", "pk"]

    def __str__(self):
        return self.description[:80]


class DiagnosticTest(AppendOnlyInspectionRecord):
    class Outcome(models.TextChoices):
        PASS = "pass", "Passed"
        FAIL = "fail", "Failed"
        INCONCLUSIVE = "inconclusive", "Inconclusive"
        NOT_APPLICABLE = "not_applicable", "Not applicable"

    activity = models.ForeignKey(InspectionActivity, on_delete=models.PROTECT, related_name="tests")
    name = models.CharField(max_length=160)
    method = models.TextField()
    expected_result = models.TextField(blank=True)
    actual_result = models.TextField()
    outcome = models.CharField(max_length=20, choices=Outcome.choices)
    measured_value = models.CharField(max_length=80, blank=True)
    unit = models.CharField(max_length=40, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="diagnostic_tests"
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["recorded_at", "pk"]

    def clean(self):
        super().clean()
        if bool(self.measured_value) != bool(self.unit):
            raise ValidationError(
                {"unit": "Provide both a measured value and its unit, or neither."}
            )


class DiagnosticFinding(AppendOnlyInspectionRecord):
    class Classification(models.TextChoices):
        SUSPECTED = "suspected", "Suspected"
        CONFIRMED = "confirmed", "Confirmed"
        INCONCLUSIVE = "inconclusive", "Inconclusive"
        RULED_OUT = "ruled_out", "Ruled out"
        UNDETERMINED = "undetermined", "Undetermined"

    activity = models.ForeignKey(
        InspectionActivity, on_delete=models.PROTECT, related_name="findings"
    )
    description = models.TextField()
    classification = models.CharField(max_length=20, choices=Classification.choices)
    basis = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="diagnostic_findings"
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["recorded_at", "pk"]

    def __str__(self):
        return f"{self.get_classification_display()}: {self.description[:60]}"
