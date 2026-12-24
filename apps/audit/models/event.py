from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class AuditEvent(models.Model):
    class ActorType(models.TextChoices):
        HUMAN = "human", "Human"
        SYSTEM = "system", "System"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="audit_events",
    )
    branch = models.ForeignKey(
        "branches.Branch",
        on_delete=models.PROTECT,
        related_name="audit_events",
        null=True,
        blank=True,
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="audit_events",
        null=True,
        blank=True,
    )
    actor_type = models.CharField(max_length=20, choices=ActorType.choices)
    action = models.CharField(max_length=100)
    entity_type = models.CharField(max_length=100)
    entity_id = models.CharField(max_length=100)
    details = models.JSONField(default=dict, blank=True)
    correlation_id = models.CharField(max_length=100, blank=True)
    occurred_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-occurred_at", "-pk"]
        indexes = [
            models.Index(fields=["organization", "occurred_at"], name="audit_org_occurred_idx"),
            models.Index(
                fields=["organization", "action", "occurred_at"], name="audit_org_action_date_idx"
            ),
            models.Index(
                fields=["organization", "entity_type", "entity_id"], name="audit_org_entity_idx"
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.branch_id and self.organization_id:
            if self.branch.organization_id != self.organization_id:
                errors["branch"] = "The branch must belong to the audit event's organization."
        if self.actor_type == self.ActorType.HUMAN and self.actor_id is None:
            errors["actor"] = "Human audit events must identify an actor."
        if self.actor_type == self.ActorType.SYSTEM and self.actor_id is not None:
            errors["actor"] = "System audit events must not identify a human actor."
        if not isinstance(self.details, dict):
            errors["details"] = "Audit event details must be a JSON object."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.pk is not None and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Audit events are append-only and cannot be updated.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Audit events are append-only and cannot be deleted.")

    def __str__(self):
        return f"{self.action}: {self.entity_type} {self.entity_id}"
