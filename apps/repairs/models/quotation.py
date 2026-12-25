import uuid
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

MONEY_QUANTUM = Decimal("0.01")


def money(value):
    return Decimal(value).quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


class Quotation(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    repair_order = models.ForeignKey(
        "repairs.RepairOrder", on_delete=models.PROTECT, related_name="quotations"
    )
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="quotations"
    )
    branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="quotations"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_quotations"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def clean(self):
        super().clean()
        errors = {}
        if self.repair_order_id and self.organization_id:
            if self.repair_order.organization_id != self.organization_id:
                errors["repair_order"] = (
                    "The quotation and repair order must belong to the same organization."
                )
        if self.repair_order_id and self.branch_id:
            if self.repair_order.operational_branch_id != self.branch_id:
                errors["branch"] = (
                    "The quotation branch must match the repair order's operational branch."
                )
        if self.organization_id and self.branch_id:
            if self.branch.organization_id != self.organization_id:
                errors["branch"] = "The branch must belong to the quotation's organization."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Quotations are historical records and cannot be deleted.")

    def __str__(self):
        return f"Quotation {self.public_id}"


class QuotationRevision(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ISSUED = "issued", "Issued"
        EXPIRED = "expired", "Expired"
        CANCELLED = "cancelled", "Cancelled"
        SUPERSEDED = "superseded", "Superseded"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    quotation = models.ForeignKey(Quotation, on_delete=models.PROTECT, related_name="revisions")
    revision_number = models.PositiveIntegerField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    currency = models.CharField(max_length=3, default="EGP")
    terms = models.TextField(blank=True)
    valid_until = models.DateTimeField(null=True, blank=True)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    discount_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    tax_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    grand_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_quotation_revisions",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    issued_at = models.DateTimeField(null=True, blank=True)
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="issued_quotation_revisions",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="cancelled_quotation_revisions",
    )
    cancellation_reason = models.TextField(blank=True)
    expired_at = models.DateTimeField(null=True, blank=True)
    expired_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="expired_quotation_revisions",
    )
    superseded_at = models.DateTimeField(null=True, blank=True)
    superseded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="superseded_quotation_revisions",
    )
    superseded_by_revision = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT,
        related_name="superseded_revisions",
    )
    supersedes_revision = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT,
        related_name="successor_revisions",
    )
    revision_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["revision_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["quotation", "revision_number"], name="quotation_revision_number_uniq"
            ),
            models.CheckConstraint(
                condition=Q(revision_number__gte=1), name="quotation_revision_number_positive"
            ),
            models.CheckConstraint(
                condition=Q(currency="EGP"), name="quotation_revision_currency_egp"
            ),
        ]

    def clean(self):
        super().clean()
        if self.currency != "EGP":
            raise ValidationError({"currency": "Only EGP is supported in the initial release."})
        if self.revision_number < 1:
            raise ValidationError({"revision_number": "Revision number must be positive."})
        if self.supersedes_revision_id and self.quotation_id and self.supersedes_revision.quotation_id != self.quotation_id:
            raise ValidationError({"supersedes_revision": "A successor revision must belong to the same quotation."})

    def recalculate_totals(self):
        rows = list(self.items.all())
        self.subtotal = money(
            sum((money(row.quantity * row.unit_price) for row in rows), Decimal("0.00"))
        )
        self.discount_total = money(sum((row.discount_amount for row in rows), Decimal("0.00")))
        self.tax_total = money(sum((row.tax_amount for row in rows), Decimal("0.00")))
        self.grand_total = money(sum((row.line_total for row in rows), Decimal("0.00")))
        self.save(update_fields=["subtotal", "discount_total", "tax_total", "grand_total"])

    def save(self, *args, **kwargs):
        allow_transition = getattr(self, "_allow_lifecycle_transition", False)
        try:
            if self.pk:
                previous = type(self).objects.get(pk=self.pk)
                protected_fields = (
                    "quotation_id", "revision_number", "currency", "terms", "valid_until",
                    "subtotal", "discount_total", "tax_total", "grand_total", "created_by_id",
                    "created_at", "revision_reason", "supersedes_revision_id",
                )
                if previous.status != self.status and not allow_transition:
                    raise ValidationError("Quotation lifecycle changes must use an authorized service.")
                if previous.status != self.Status.DRAFT and any(
                    getattr(previous, field) != getattr(self, field) for field in protected_fields
                ):
                    raise ValidationError("A non-draft quotation revision is immutable.")
                lifecycle_fields = (
                    "issued_at", "issued_by_id", "cancelled_at", "cancelled_by_id",
                    "cancellation_reason", "expired_at", "expired_by_id", "superseded_at",
                    "superseded_by_id", "superseded_by_revision_id",
                )
                if any(
                    getattr(previous, field) != getattr(self, field) for field in lifecycle_fields
                ) and not allow_transition:
                    raise ValidationError("Quotation lifecycle metadata can only be changed by an authorized service.")
            self.full_clean()
            return super().save(*args, **kwargs)
        finally:
            if hasattr(self, "_allow_lifecycle_transition"):
                delattr(self, "_allow_lifecycle_transition")

    def delete(self, *args, **kwargs):
        raise ValidationError("Quotation revisions are historical records and cannot be deleted.")

    def __str__(self):
        return f"{self.quotation} · revision {self.revision_number}"


class QuotationItem(models.Model):
    revision = models.ForeignKey(QuotationRevision, on_delete=models.PROTECT, related_name="items")
    task = models.ForeignKey(
        "repairs.RepairTask", on_delete=models.PROTECT, related_name="quotation_items"
    )
    description = models.CharField(max_length=240)
    quantity = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("1.00"))
    unit_price = models.DecimalField(max_digits=14, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    line_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0), name="quotation_item_quantity_positive"
            ),
            models.CheckConstraint(
                condition=Q(unit_price__gte=0), name="quotation_item_unit_price_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(discount_amount__gte=0), name="quotation_item_discount_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(tax_amount__gte=0), name="quotation_item_tax_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(line_total__gte=0), name="quotation_item_total_nonnegative"
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.revision_id and self.task_id:
            quotation = self.revision.quotation
            if (
                self.task.repair_order_id != quotation.repair_order_id
                or self.task.organization_id != quotation.organization_id
                or self.task.branch_id != quotation.branch_id
            ):
                errors["task"] = (
                    "Every quotation item must reference a task from the quotation's repair order and branch."
                )
        if self.quantity is not None and self.quantity <= 0:
            errors["quantity"] = "Quantity must be greater than zero."
        if self.unit_price is not None and self.unit_price < 0:
            errors["unit_price"] = "Unit price cannot be negative."
        if self.discount_amount is not None and self.discount_amount < 0:
            errors["discount_amount"] = "Discount cannot be negative."
        if self.tax_amount is not None and self.tax_amount < 0:
            errors["tax_amount"] = "Tax or charge cannot be negative."
        if (
            self.quantity is not None
            and self.unit_price is not None
            and self.discount_amount is not None
        ):
            gross = money(self.quantity * self.unit_price)
            if self.discount_amount > gross:
                errors["discount_amount"] = "Discount cannot exceed the item amount before tax."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.revision_id and self.revision.status != QuotationRevision.Status.DRAFT:
            raise ValidationError("Only draft quotation items can be changed.")
        self.line_total = money(
            money(self.quantity * self.unit_price) - self.discount_amount + self.tax_amount
        )
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.revision.status != QuotationRevision.Status.DRAFT:
            raise ValidationError("Items in a non-draft quotation revision cannot be deleted.")
        return super().delete(*args, **kwargs)
