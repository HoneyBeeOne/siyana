from django.core.exceptions import ValidationError
from django.db import models


class Device(models.Model):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="devices",
    )
    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.PROTECT,
        related_name="devices",
    )
    manufacturer = models.CharField(max_length=120, blank=True)
    model_name = models.CharField(max_length=150)
    imei = models.CharField(max_length=32, blank=True)
    serial_number = models.CharField(max_length=100, blank=True)
    color = models.CharField(max_length=80, blank=True)
    storage_capacity = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["manufacturer", "model_name", "pk"]
        indexes = [
            models.Index(
                fields=["organization", "imei"],
                name="device_org_imei_idx",
            ),
            models.Index(
                fields=["organization", "serial_number"],
                name="device_org_serial_idx",
            ),
        ]

    def clean(self):
        super().clean()
        if (
            self.organization_id
            and self.customer_id
            and self.customer.organization_id != self.organization_id
        ):
            raise ValidationError(
                {"customer": "The customer must belong to the device's organization."}
            )

    def __str__(self):
        label = " ".join(part for part in [self.manufacturer, self.model_name] if part)
        return label or f"Device {self.pk}"
