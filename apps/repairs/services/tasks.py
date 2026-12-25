from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.audit.services import record_audit_event
from apps.organizations.services.authorization import require_organization_permission
from apps.repairs.models import DiagnosticFinding, RepairTask

TASKS_MANAGE_PERMISSION = "repairs.tasks.manage"


def _authorize(*, organization_context, branch_context):
    require_organization_permission(
        context=organization_context, permission_code=TASKS_MANAGE_PERMISSION
    )
    if branch_context.organization_context != organization_context:
        raise PermissionDenied


def create_repair_task(
    *, organization_context, branch_context, repair_order, data, findings=()
):
    _authorize(organization_context=organization_context, branch_context=branch_context)
    if (
        repair_order.organization_id != organization_context.organization.pk
        or repair_order.operational_branch_id != branch_context.branch.pk
    ):
        raise PermissionDenied

    with transaction.atomic():
        task = RepairTask(
            repair_order=repair_order,
            organization=organization_context.organization,
            branch=branch_context.branch,
            created_by=organization_context.user,
            **data,
        )
        task.full_clean()
        task.save()
        finding_ids = {finding.pk for finding in findings}
        valid_findings = list(
            DiagnosticFinding.objects.filter(
                pk__in=finding_ids,
                activity__organization=organization_context.organization,
                activity__branch=branch_context.branch,
                activity__repair_order=repair_order,
            )
        )
        if len(valid_findings) != len(finding_ids):
            raise ValidationError(
                {"findings": "Every supporting finding must belong to an inspection activity for this repair order."}
            )
        task.findings.set(valid_findings)
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="repair_task.created",
            entity_type="repair_task",
            entity_id=task.pk,
            details={
                "repair_order_id": repair_order.pk,
                "task_type": task.task_type,
                "status": task.status,
                "originating_activity_id": task.originating_activity_id,
                "finding_ids": sorted(finding_ids),
            },
        )
    return task


def cancel_repair_task(*, organization_context, branch_context, task_id):
    _authorize(organization_context=organization_context, branch_context=branch_context)
    with transaction.atomic():
        try:
            task = RepairTask.objects.select_for_update().get(
                pk=task_id,
                organization=organization_context.organization,
                branch=branch_context.branch,
                repair_order__organization=organization_context.organization,
                repair_order__operational_branch=branch_context.branch,
            )
        except RepairTask.DoesNotExist as error:
            raise PermissionDenied from error
        if task.status != RepairTask.Status.IDENTIFIED:
            raise ValidationError(
                "Only an identified task can be cancelled at this stage. Later lifecycle transitions require their corresponding workflows."
            )
        task.status = RepairTask.Status.CANCELLED
        task.save(update_fields=["status", "updated_at"])
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="repair_task.cancelled",
            entity_type="repair_task",
            entity_id=task.pk,
            details={"repair_order_id": task.repair_order_id, "from": "identified", "to": "cancelled"},
        )
    return task
