import uuid

from django.core.exceptions import ValidationError
from django.db import models


class RepairOrder(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="repair_orders",
    )
    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.PROTECT,
        related_name="repair_orders",
    )
    device = models.ForeignKey(
        "devices.Device",
        on_delete=models.PROTECT,
        related_name="repair_orders",
    )
    registration_branch = models.ForeignKey(
        "branches.Branch",
        on_delete=models.PROTECT,
        related_name="registered_repair_orders",
    )
    operational_branch = models.ForeignKey(
        "branches.Branch",
        on_delete=models.PROTECT,
        related_name="operational_repair_orders",
    )
    customer_reported_issue = models.TextField()
    received_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-received_at", "-pk"]
        indexes = [
            models.Index(
                fields=["organization", "received_at"],
                name="repair_org_received_idx",
            ),
            models.Index(
                fields=["registration_branch", "received_at"],
                name="repair_reg_branch_date_idx",
            ),
            models.Index(
                fields=["operational_branch", "received_at"],
                name="repair_ops_branch_date_idx",
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}

        if self.organization_id and self.customer_id:
            if self.customer.organization_id != self.organization_id:
                errors["customer"] = "The customer must belong to the repair order's organization."

        if self.organization_id and self.device_id:
            if self.device.organization_id != self.organization_id:
                errors["device"] = "The device must belong to the repair order's organization."

        if self.customer_id and self.device_id:
            if self.device.customer_id != self.customer_id:
                errors["device"] = "The device must be registered to the repair order's customer."

        if self.organization_id and self.registration_branch_id:
            if self.registration_branch.organization_id != self.organization_id:
                errors["registration_branch"] = (
                    "The registration branch must belong to the repair order's organization."
                )

        if self.organization_id and self.operational_branch_id:
            if self.operational_branch.organization_id != self.organization_id:
                errors["operational_branch"] = (
                    "The operational branch must belong to the repair order's organization."
                )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"Repair order {self.public_id}"
