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


def create_quotation_draft(*, organization_context, branch_context, repair_order, items, terms="", valid_until=None):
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
            valid_until=valid_until,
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


def update_quotation_draft(*, organization_context, branch_context, revision_id, items, terms="", valid_until=None):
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
        revision.valid_until = valid_until
        revision.save(update_fields=["terms", "valid_until"])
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

QUOTATIONS_ISSUE_PERMISSION = "repairs.quotations.issue"
QUOTATIONS_LIFECYCLE_PERMISSION = "repairs.quotations.lifecycle"


def _authorize_specific(*, organization_context, branch_context, permission_code):
    require_organization_permission(
        context=organization_context, permission_code=permission_code
    )
    if branch_context.organization_context != organization_context:
        raise PermissionDenied


def _scoped_revision(*, organization_context, branch_context, revision_id, lock=False):
    queryset = QuotationRevision.objects.select_related("quotation", "quotation__repair_order")
    if lock:
        queryset = queryset.select_for_update()
    try:
        return queryset.get(
            pk=revision_id,
            quotation__organization=organization_context.organization,
            quotation__branch=branch_context.branch,
            quotation__repair_order__operational_branch=branch_context.branch,
        )
    except QuotationRevision.DoesNotExist as error:
        raise PermissionDenied from error


def issue_quotation_revision(*, organization_context, branch_context, revision_id):
    _authorize_specific(
        organization_context=organization_context,
        branch_context=branch_context,
        permission_code=QUOTATIONS_ISSUE_PERMISSION,
    )
    from django.utils import timezone

    with transaction.atomic():
        revision = _scoped_revision(
            organization_context=organization_context,
            branch_context=branch_context,
            revision_id=revision_id,
            lock=True,
        )
        if revision.status != QuotationRevision.Status.DRAFT:
            raise ValidationError("Only a draft quotation revision can be issued.")
        if not revision.items.exists():
            raise ValidationError("A quotation must contain at least one item before issue.")
        now = timezone.now()
        if revision.valid_until and revision.valid_until <= now:
            raise ValidationError("The quotation validity deadline must be in the future.")
        revision.status = QuotationRevision.Status.ISSUED
        revision.issued_at = now
        revision.issued_by = organization_context.user
        revision._allow_lifecycle_transition = True
        revision.save(update_fields=["status", "issued_at", "issued_by"])
        predecessor = None
        if revision.supersedes_revision_id:
            predecessor = QuotationRevision.objects.select_for_update().filter(
                pk=revision.supersedes_revision_id,
                quotation=revision.quotation,
                status=QuotationRevision.Status.ISSUED,
            ).first()
            if predecessor is None:
                raise ValidationError("The previous revision is no longer issued; this draft cannot replace it.")
        if predecessor:
            predecessor.status = QuotationRevision.Status.SUPERSEDED
            predecessor.superseded_at = now
            predecessor.superseded_by = organization_context.user
            predecessor.superseded_by_revision = revision
            predecessor._allow_lifecycle_transition = True
            predecessor.save(update_fields=["status", "superseded_at", "superseded_by", "superseded_by_revision"])
            record_audit_event(
                organization=organization_context.organization,
                branch=branch_context.branch,
                actor=organization_context.user,
                action="quotation.revision_superseded",
                entity_type="quotation",
                entity_id=revision.quotation_id,
                details={"revision_id": predecessor.pk, "revision_number": predecessor.revision_number,
                         "superseded_by_revision_id": revision.pk},
            )
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="quotation.revision_issued",
            entity_type="quotation",
            entity_id=revision.quotation_id,
            details={"revision_id": revision.pk, "revision_number": revision.revision_number,
                     "currency": revision.currency, "grand_total": str(revision.grand_total)},
        )
    return revision


def create_quotation_revision(*, organization_context, branch_context, source_revision_id, reason):
    _authorize(organization_context=organization_context, branch_context=branch_context)
    _authorize_specific(
        organization_context=organization_context,
        branch_context=branch_context,
        permission_code=QUOTATIONS_ISSUE_PERMISSION,
    )
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError({"reason": "Explain why a new quotation revision is needed."})
    with transaction.atomic():
        source = _scoped_revision(
            organization_context=organization_context,
            branch_context=branch_context,
            revision_id=source_revision_id,
            lock=True,
        )
        if source.status != QuotationRevision.Status.ISSUED:
            raise ValidationError("A new revision can only be prepared from an issued revision.")
        latest_number = source.quotation.revisions.select_for_update().order_by("-revision_number").values_list("revision_number", flat=True).first()
        revision = QuotationRevision.objects.create(
            quotation=source.quotation,
            revision_number=latest_number + 1,
            currency=source.currency,
            terms=source.terms,
            created_by=organization_context.user,
            supersedes_revision=source,
            revision_reason=reason,
        )
        for item in source.items.all():
            QuotationItem.objects.create(
                revision=revision, task=item.task, description=item.description,
                quantity=item.quantity, unit_price=item.unit_price,
                discount_amount=item.discount_amount, tax_amount=item.tax_amount,
            )
        revision.recalculate_totals()
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="quotation.revision_draft_created",
            entity_type="quotation",
            entity_id=source.quotation_id,
            details={"revision_id": revision.pk, "revision_number": revision.revision_number,
                     "based_on_revision_id": source.pk, "reason": reason},
        )
    return revision


def cancel_quotation_revision(*, organization_context, branch_context, revision_id, reason):
    _authorize_specific(
        organization_context=organization_context,
        branch_context=branch_context,
        permission_code=QUOTATIONS_LIFECYCLE_PERMISSION,
    )
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError({"reason": "A cancellation reason is required."})
    from django.utils import timezone

    with transaction.atomic():
        revision = _scoped_revision(organization_context=organization_context, branch_context=branch_context, revision_id=revision_id, lock=True)
        if revision.status != QuotationRevision.Status.ISSUED:
            raise ValidationError("Only an issued quotation revision can be cancelled.")
        revision.status = QuotationRevision.Status.CANCELLED
        revision.cancelled_at = timezone.now()
        revision.cancelled_by = organization_context.user
        revision.cancellation_reason = reason
        revision._allow_lifecycle_transition = True
        revision.save(update_fields=["status", "cancelled_at", "cancelled_by", "cancellation_reason"])
        record_audit_event(organization=organization_context.organization, branch=branch_context.branch,
            actor=organization_context.user, action="quotation.revision_cancelled", entity_type="quotation",
            entity_id=revision.quotation_id, details={"revision_id": revision.pk,
            "revision_number": revision.revision_number, "reason": reason})
    return revision


def expire_quotation_revision(*, organization_context, branch_context, revision_id):
    _authorize_specific(
        organization_context=organization_context,
        branch_context=branch_context,
        permission_code=QUOTATIONS_LIFECYCLE_PERMISSION,
    )
    from django.utils import timezone

    with transaction.atomic():
        revision = _scoped_revision(organization_context=organization_context, branch_context=branch_context, revision_id=revision_id, lock=True)
        now = timezone.now()
        if revision.status != QuotationRevision.Status.ISSUED or not revision.valid_until or revision.valid_until > now:
            raise ValidationError("Only an issued quotation whose validity deadline has passed can be expired.")
        revision.status = QuotationRevision.Status.EXPIRED
        revision.expired_at = now
        revision.expired_by = organization_context.user
        revision._allow_lifecycle_transition = True
        revision.save(update_fields=["status", "expired_at", "expired_by"])
        record_audit_event(organization=organization_context.organization, branch=branch_context.branch,
            actor=organization_context.user, action="quotation.revision_expired", entity_type="quotation",
            entity_id=revision.quotation_id, details={"revision_id": revision.pk,
            "revision_number": revision.revision_number, "valid_until": revision.valid_until.isoformat()})
    return revision
