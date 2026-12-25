from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.audit.services import record_audit_event
from apps.organizations.services.authorization import require_organization_permission
from apps.repairs.models import Quotation, QuotationItem, QuotationRevision, RepairTask
from apps.repairs.models.quotation import money

QUOTATIONS_MANAGE_PERMISSION = "repairs.quotations.manage"


def _authorize(*, organization_context, branch_context):
    require_organization_permission(
        context=organization_context, permission_code=QUOTATIONS_MANAGE_PERMISSION
    )
    if branch_context.organization_context != organization_context:
        raise PermissionDenied


def _validate_items(*, quotation, items):
    task_ids = {item["task"].pk for item in items}
    tasks = {
        task.pk: task
        for task in RepairTask.objects.filter(
            pk__in=task_ids,
            repair_order=quotation.repair_order,
            organization=quotation.organization,
            branch=quotation.branch,
        )
    }
    if len(tasks) != len(task_ids):
        raise ValidationError(
            {"items": "Every item must reference a task from this repair order and branch."}
        )
    for item in items:
        if item["task"].pk not in tasks:
            raise ValidationError({"items": "Invalid repair task."})
        if tasks[item["task"].pk].status != RepairTask.Status.IDENTIFIED:
            raise ValidationError(
                {"items": "Only identified repair tasks can be added to a draft quotation."}
            )
        if item["quantity"] <= 0:
            raise ValidationError({"items": "Quantity must be greater than zero."})
        if item["unit_price"] < 0 or item["discount_amount"] < 0 or item["tax_amount"] < 0:
            raise ValidationError({"items": "Prices, discounts, and taxes cannot be negative."})
        if item["discount_amount"] > money(item["quantity"] * item["unit_price"]):
            raise ValidationError({"items": "An item discount cannot exceed its pre-tax amount."})


def create_quotation_draft(*, organization_context, branch_context, repair_order, items, terms=""):
    _authorize(organization_context=organization_context, branch_context=branch_context)
    if (
        repair_order.organization_id != organization_context.organization.pk
        or repair_order.operational_branch_id != branch_context.branch.pk
    ):
        raise PermissionDenied
    if not items:
        raise ValidationError({"items": "Add at least one quotation item."})

    with transaction.atomic():
        quotation = Quotation(
            repair_order=repair_order,
            organization=organization_context.organization,
            branch=branch_context.branch,
            created_by=organization_context.user,
        )
        quotation.save()
        revision = QuotationRevision(
            quotation=quotation,
            revision_number=1,
            currency="EGP",
            terms=terms,
            created_by=organization_context.user,
        )
        revision.save()
        _validate_items(quotation=quotation, items=items)
        for item in items:
            QuotationItem.objects.create(revision=revision, **item)
        revision.recalculate_totals()
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="quotation.draft_created",
            entity_type="quotation",
            entity_id=quotation.pk,
            details={
                "repair_order_id": repair_order.pk,
                "revision_id": revision.pk,
                "revision_number": revision.revision_number,
                "currency": revision.currency,
                "item_count": len(items),
                "grand_total": str(revision.grand_total),
            },
        )
    return revision


def update_quotation_draft(*, organization_context, branch_context, revision_id, items, terms=""):
    _authorize(organization_context=organization_context, branch_context=branch_context)
    with transaction.atomic():
        try:
            revision = (
                QuotationRevision.objects.select_for_update()
                .select_related("quotation")
                .get(
                    pk=revision_id,
                    quotation__organization=organization_context.organization,
                    quotation__branch=branch_context.branch,
                    quotation__repair_order__operational_branch=branch_context.branch,
                )
            )
        except QuotationRevision.DoesNotExist as error:
            raise PermissionDenied from error
        if revision.status != QuotationRevision.Status.DRAFT:
            raise ValidationError("Only draft quotation revisions can be edited.")
        if not items:
            raise ValidationError({"items": "A quotation must contain at least one item."})
        _validate_items(quotation=revision.quotation, items=items)
        existing = {item.pk: item for item in revision.items.select_for_update()}
        item_ids = [item["id"] for item in items if item.get("id")]
        retained_ids = set(item_ids)
        if len(item_ids) != len(retained_ids):
            raise ValidationError({"items": "A quotation item cannot be submitted more than once."})
        if not retained_ids.issubset(existing):
            raise ValidationError({"items": "An item does not belong to this quotation revision."})
        for item_id, existing_item in existing.items():
            if item_id not in retained_ids:
                existing_item.delete()
        for item in items:
            item_data = {key: value for key, value in item.items() if key != "id"}
            item_id = item.get("id")
            if item_id:
                row = existing[item_id]
                for key, value in item_data.items():
                    setattr(row, key, value)
                row.save()
            else:
                QuotationItem.objects.create(revision=revision, **item_data)
        revision.terms = terms
        revision.save(update_fields=["terms"])
        revision.recalculate_totals()
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="quotation.draft_updated",
            entity_type="quotation",
            entity_id=revision.quotation_id,
            details={
                "repair_order_id": revision.quotation.repair_order_id,
                "revision_id": revision.pk,
                "revision_number": revision.revision_number,
                "item_count": revision.items.count(),
                "grand_total": str(revision.grand_total),
            },
        )
    return revision
