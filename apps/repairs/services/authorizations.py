from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.audit.services import record_audit_event
from apps.organizations.services.authorization import require_organization_permission
from apps.repairs.models import (
    AuthorizationWithdrawal,
    CustomerDecision,
    QuotationRevision,
    RepairTask,
)

AUTHORIZATION_RECORD_PERMISSION = "repairs.authorizations.record_decision"
AUTHORIZATION_VIEW_PERMISSION = "repairs.authorizations.view"

AUTHORIZATION_ELIGIBLE_TASK_STATES = {
    RepairTask.Status.IDENTIFIED,
    RepairTask.Status.AWAITING_QUOTATION,
    RepairTask.Status.AWAITING_CUSTOMER_DECISION,
    RepairTask.Status.READY_TO_START,
    RepairTask.Status.AWAITING_PARTS,
    RepairTask.Status.IN_PROGRESS,
    RepairTask.Status.ON_HOLD,
}
DECISION_RECORDABLE_TASK_STATES = AUTHORIZATION_ELIGIBLE_TASK_STATES - {
    RepairTask.Status.IN_PROGRESS,
    RepairTask.Status.ON_HOLD,
}


def _authorize(*, organization_context, branch_context, permission_code):
    require_organization_permission(context=organization_context, permission_code=permission_code)
    if branch_context.organization_context != organization_context:
        raise PermissionDenied


def models_q_validity(now):
    return Q(valid_until__isnull=True) | Q(valid_until__gt=now)


def get_task_authorization(*, task, quotation_revision, now=None):
    """Return the effective decision for this exact task/revision, or None."""
    now = now or timezone.now()
    revision_is_actionable = (
        QuotationRevision.objects.filter(
            pk=quotation_revision.pk,
            quotation__repair_order_id=task.repair_order_id,
            quotation__organization_id=task.organization_id,
            quotation__branch_id=task.branch_id,
            status=QuotationRevision.Status.ISSUED,
            items__task_id=task.pk,
        )
        .filter(models_q_validity(now))
        .exists()
    )
    task_is_eligible = (
        RepairTask.objects.filter(
            pk=task.pk,
            organization_id=task.organization_id,
            branch_id=task.branch_id,
        )
        .filter(status__in=AUTHORIZATION_ELIGIBLE_TASK_STATES)
        .exists()
    )
    if not revision_is_actionable or not task_is_eligible:
        return None
    decision = (
        CustomerDecision.objects.filter(task=task, quotation_revision=quotation_revision)
        .select_related("recorded_by")
        .order_by("-recorded_at", "-pk")
        .first()
    )
    if (
        decision is None
        or decision.outcome != CustomerDecision.Outcome.APPROVED
        or hasattr(decision, "withdrawal")
    ):
        return None
    return decision


def is_task_authorized(*, task, quotation_revision, now=None):
    return (
        get_task_authorization(task=task, quotation_revision=quotation_revision, now=now)
        is not None
    )


def record_customer_decision(
    *,
    organization_context,
    branch_context,
    task_id,
    quotation_revision_id,
    outcome,
    decision_maker_name,
    decision_maker_relationship="",
    notes="",
):
    _authorize(
        organization_context=organization_context,
        branch_context=branch_context,
        permission_code=AUTHORIZATION_RECORD_PERMISSION,
    )
    decision_maker_name = (decision_maker_name or "").strip()
    decision_maker_relationship = (decision_maker_relationship or "").strip()
    notes = (notes or "").strip()
    if outcome not in CustomerDecision.Outcome.values:
        raise ValidationError({"outcome": "Select an approval or rejection."})
    if not decision_maker_name:
        raise ValidationError(
            {"decision_maker_name": "Enter the customer's or representative's name."}
        )

    with transaction.atomic():
        try:
            task = (
                RepairTask.objects.select_for_update()
                .select_related("repair_order")
                .get(
                    pk=task_id,
                    organization=organization_context.organization,
                    branch=branch_context.branch,
                    repair_order__operational_branch=branch_context.branch,
                )
            )
            revision = (
                QuotationRevision.objects.select_for_update()
                .select_related("quotation", "quotation__repair_order")
                .get(
                    pk=quotation_revision_id,
                    quotation__organization=organization_context.organization,
                    quotation__branch=branch_context.branch,
                    quotation__repair_order=task.repair_order,
                    quotation__repair_order__operational_branch=branch_context.branch,
                )
            )
        except (RepairTask.DoesNotExist, QuotationRevision.DoesNotExist) as error:
            raise PermissionDenied from error

        if task.status not in DECISION_RECORDABLE_TASK_STATES:
            raise ValidationError(
                "Customer decisions can only be recorded before repair execution starts."
            )
        if revision.status != QuotationRevision.Status.ISSUED:
            raise ValidationError(
                "Customer decisions can only be recorded against an issued quotation revision."
            )
        now = timezone.now()
        if revision.valid_until and revision.valid_until <= now:
            raise ValidationError(
                "The quotation revision has expired and cannot receive a customer decision."
            )
        if not revision.items.filter(task=task).exists():
            raise ValidationError("This quotation revision does not contain the selected task.")

        latest_decision = (
            CustomerDecision.objects.select_for_update()
            .filter(task=task, quotation_revision=revision)
            .order_by("-recorded_at", "-pk")
            .first()
        )
        if (
            latest_decision is not None
            and latest_decision.outcome == outcome
            and not AuthorizationWithdrawal.objects.filter(decision=latest_decision).exists()
        ):
            outcome_label = (
                "approval" if outcome == CustomerDecision.Outcome.APPROVED else "rejection"
            )
            raise ValidationError(
                f"This quotation revision already has an effective {outcome_label} recorded. "
                "Record a new decision only if the customer's decision has changed or the "
                "previous approval has been withdrawn."
            )

        decision = CustomerDecision.objects.create(
            repair_order=task.repair_order,
            task=task,
            quotation=revision.quotation,
            quotation_revision=revision,
            outcome=outcome,
            decision_maker_name=decision_maker_name,
            decision_maker_relationship=decision_maker_relationship,
            method=CustomerDecision.Method.IN_PERSON,
            recorded_by=organization_context.user,
            notes=notes,
        )
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action=f"customer_decision.{outcome}",
            entity_type="repair_task",
            entity_id=task.pk,
            details={
                "repair_order_id": task.repair_order_id,
                "quotation_id": revision.quotation_id,
                "quotation_revision_id": revision.pk,
                "decision_id": decision.pk,
                "outcome": outcome,
                "method": decision.method,
            },
        )
    return decision


AUTHORIZATION_WITHDRAW_PERMISSION = "repairs.authorizations.withdraw"


def withdraw_customer_authorization(
    *,
    organization_context,
    branch_context,
    decision_id,
    decision_maker_name,
    decision_maker_relationship="",
    reason,
):
    _authorize(
        organization_context=organization_context,
        branch_context=branch_context,
        permission_code=AUTHORIZATION_WITHDRAW_PERMISSION,
    )
    decision_maker_name = (decision_maker_name or "").strip()
    decision_maker_relationship = (decision_maker_relationship or "").strip()
    reason = (reason or "").strip()
    if not decision_maker_name:
        raise ValidationError(
            {"decision_maker_name": "Enter the customer's or representative's name."}
        )
    if not reason:
        raise ValidationError({"reason": "A withdrawal reason is required."})

    with transaction.atomic():
        try:
            decision = CustomerDecision.objects.select_related(
                "task", "quotation_revision", "quotation"
            ).get(
                pk=decision_id,
                repair_order__organization=organization_context.organization,
                repair_order__operational_branch=branch_context.branch,
                task__organization=organization_context.organization,
                task__branch=branch_context.branch,
            )
            task = RepairTask.objects.select_for_update().get(
                pk=decision.task_id,
                organization=organization_context.organization,
                branch=branch_context.branch,
                repair_order__operational_branch=branch_context.branch,
            )
            revision = QuotationRevision.objects.select_for_update().get(
                pk=decision.quotation_revision_id,
                quotation__organization=organization_context.organization,
                quotation__branch=branch_context.branch,
                quotation__repair_order=task.repair_order,
            )
            decision = CustomerDecision.objects.select_for_update().get(pk=decision_id)
        except (
            CustomerDecision.DoesNotExist,
            RepairTask.DoesNotExist,
            QuotationRevision.DoesNotExist,
        ) as error:
            raise PermissionDenied from error

        if decision.outcome != CustomerDecision.Outcome.APPROVED:
            raise ValidationError("Only an approved customer decision can be withdrawn.")
        if hasattr(decision, "withdrawal"):
            raise ValidationError("This approval has already been withdrawn.")
        effective = get_task_authorization(task=task, quotation_revision=revision)
        if effective is None or effective.pk != decision.pk:
            raise ValidationError("Only the current effective approval can be withdrawn.")

        if task.status not in DECISION_RECORDABLE_TASK_STATES:
            raise ValidationError(
                "Authorization cannot be withdrawn after repair execution may have started."
            )
        execution_manager = getattr(task, "execution_activities", None)
        if execution_manager is not None and execution_manager.exists():
            raise ValidationError(
                "Authorization cannot be withdrawn after repair execution has started."
            )

        from apps.repairs.models import AuthorizationWithdrawal

        withdrawal = AuthorizationWithdrawal.objects.create(
            decision=decision,
            decision_maker_name=decision_maker_name,
            decision_maker_relationship=decision_maker_relationship,
            recorded_by=organization_context.user,
            reason=reason,
        )
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="customer_authorization.withdrawn",
            entity_type="repair_task",
            entity_id=task.pk,
            details={
                "repair_order_id": task.repair_order_id,
                "quotation_revision_id": decision.quotation_revision_id,
                "decision_id": decision.pk,
                "withdrawal_id": withdrawal.pk,
            },
        )
    return withdrawal
