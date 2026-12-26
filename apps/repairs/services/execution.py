from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit_event
from apps.branches.services.access import get_accessible_branches_queryset
from apps.organizations.models import OrganizationMembership
from apps.organizations.services.authorization import require_organization_permission
from apps.organizations.services.context import resolve_organization_context
from apps.repairs.models import (
    CustomerDecision,
    QuotationItem,
    RepairExecutionActivity,
    RepairExecutionParticipant,
    RepairExecutionScopeItem,
    RepairTask,
)
from apps.repairs.services.authorizations import get_task_authorization

EXECUTION_VIEW_PERMISSION = "repairs.execution.view"
EXECUTION_MANAGE_PERMISSION = "repairs.execution.activities.manage"
EXECUTION_START_PERMISSION = "repairs.execution.start"
EXECUTION_RESULT_PERMISSION = "repairs.execution.record_result"


def _authorize(*, organization_context, branch_context, permission_code):
    require_organization_permission(context=organization_context, permission_code=permission_code)
    if branch_context.organization_context != organization_context:
        raise PermissionDenied


def _employee_has_branch_access(*, employee, organization, branch):
    try:
        context = resolve_organization_context(user=employee, organization_id=organization.pk)
        return get_accessible_branches_queryset(context=context).filter(pk=branch.pk).exists()
    except PermissionDenied:
        return False


def get_execution_eligible_employees(*, organization, branch):
    memberships = (
        OrganizationMembership.objects.filter(
            organization=organization,
            status=OrganizationMembership.Status.ACTIVE,
            user__is_active=True,
        )
        .select_related("user")
        .order_by("user__first_name", "user__last_name", "user__username")
    )
    return [
        membership.user
        for membership in memberships
        if _employee_has_branch_access(
            employee=membership.user, organization=organization, branch=branch
        )
    ]


def _get_activity(*, organization_context, branch_context, activity_id, lock=False):
    queryset = RepairExecutionActivity.objects.select_related(
        "task", "repair_order", "responsible_employee", "authorization_decision"
    )
    if lock:
        queryset = queryset.select_for_update()
    try:
        return queryset.get(
            pk=activity_id,
            organization=organization_context.organization,
            branch=branch_context.branch,
            repair_order__organization=organization_context.organization,
            repair_order__operational_branch=branch_context.branch,
            task__organization=organization_context.organization,
            task__branch=branch_context.branch,
        )
    except RepairExecutionActivity.DoesNotExist as error:
        raise PermissionDenied from error


def create_execution_activity(
    *,
    organization_context,
    branch_context,
    task_id,
    activity_type,
    title,
    description,
    responsible_employee,
):
    _authorize(
        organization_context=organization_context,
        branch_context=branch_context,
        permission_code=EXECUTION_MANAGE_PERMISSION,
    )
    title = (title or "").strip()
    description = (description or "").strip()
    if not title or not description:
        raise ValidationError("Enter an activity title and description.")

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
        if task.status in {
            RepairTask.Status.CANCELLED,
            RepairTask.Status.COMPLETED,
            RepairTask.Status.READY_FOR_HANDOVER,
            RepairTask.Status.UNABLE_TO_PROCEED,
        }:
            raise ValidationError("Execution activities cannot be planned for this task at its current stage.")
        if not _employee_has_branch_access(
            employee=responsible_employee,
            organization=organization_context.organization,
            branch=branch_context.branch,
        ):
            raise ValidationError("The responsible employee must be an active member with access to this branch.")

        activity = RepairExecutionActivity(
            repair_order=task.repair_order,
            task=task,
            organization=organization_context.organization,
            branch=branch_context.branch,
            activity_type=activity_type,
            title=title,
            description=description,
            responsible_employee=responsible_employee,
            created_by=organization_context.user,
        )
        activity.save()
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="repair_execution.activity_planned",
            entity_type="repair_execution_activity",
            entity_id=activity.pk,
            details={
                "repair_order_id": task.repair_order_id,
                "task_id": task.pk,
                "activity_type": activity.activity_type,
                "responsible_employee_id": responsible_employee.pk,
            },
        )
    return activity


def add_execution_participant(
    *, organization_context, branch_context, activity_id, employee
):
    _authorize(
        organization_context=organization_context,
        branch_context=branch_context,
        permission_code=EXECUTION_MANAGE_PERMISSION,
    )
    with transaction.atomic():
        activity = _get_activity(
            organization_context=organization_context,
            branch_context=branch_context,
            activity_id=activity_id,
            lock=True,
        )
        if activity.status not in {
            RepairExecutionActivity.Status.PLANNED,
            RepairExecutionActivity.Status.IN_PROGRESS,
        }:
            raise ValidationError("Participants can only be added to planned or active work.")
        if not _employee_has_branch_access(
            employee=employee,
            organization=organization_context.organization,
            branch=branch_context.branch,
        ):
            raise ValidationError("The participant must be an active member with access to this branch.")
        participant = RepairExecutionParticipant(
            activity=activity, employee=employee, added_by=organization_context.user
        )
        participant.save()
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="repair_execution.participant_added",
            entity_type="repair_execution_activity",
            entity_id=activity.pk,
            details={
                "repair_order_id": activity.repair_order_id,
                "task_id": activity.task_id,
                "employee_id": employee.pk,
            },
        )
    return participant


def start_execution_activity(
    *, organization_context, branch_context, activity_id, quotation_revision_id,
    quotation_item_ids,
):
    _authorize(
        organization_context=organization_context,
        branch_context=branch_context,
        permission_code=EXECUTION_START_PERMISSION,
    )
    with transaction.atomic():
        activity = _get_activity(
            organization_context=organization_context,
            branch_context=branch_context,
            activity_id=activity_id,
            lock=True,
        )
        task = RepairTask.objects.select_for_update().get(pk=activity.task_id)
        if activity.status != RepairExecutionActivity.Status.PLANNED:
            raise ValidationError("Only a planned execution activity can be started.")
        if not _employee_has_branch_access(
            employee=activity.responsible_employee,
            organization=organization_context.organization,
            branch=branch_context.branch,
        ):
            raise ValidationError("The responsible employee no longer has access to this branch.")

        from apps.repairs.models import QuotationRevision

        revision = (
            QuotationRevision.objects.select_for_update()
            .select_related("quotation")
            .filter(
                pk=quotation_revision_id,
                quotation__repair_order=task.repair_order,
                quotation__organization=organization_context.organization,
                quotation__branch=branch_context.branch,
            )
            .first()
        )
        if revision is None:
            raise PermissionDenied
        decision = get_task_authorization(task=task, quotation_revision=revision)
        if decision is None or decision.outcome != CustomerDecision.Outcome.APPROVED:
            raise ValidationError(
                "This task has no current customer approval for the selected quotation revision. Do not start repair work."
            )
        try:
            selected_item_ids = {int(item_id) for item_id in (quotation_item_ids or ())}
        except (TypeError, ValueError) as error:
            raise ValidationError("Select valid quoted items for this execution activity.") from error
        if not selected_item_ids:
            raise ValidationError("Select at least one quoted item covered by this execution activity.")
        authorized_items = list(
            QuotationItem.objects.filter(
                pk__in=selected_item_ids,
                revision=revision,
                task=task,
            ).order_by("pk")
        )
        if len(authorized_items) != len(selected_item_ids):
            raise ValidationError(
                "Every selected execution item must belong to this task in the approved quotation revision."
            )

        previous_task_status = task.status
        activity.status = RepairExecutionActivity.Status.IN_PROGRESS
        activity.authorization_decision = decision
        activity.started_at = timezone.now()
        activity._allow_execution_transition = True
        activity.save(update_fields=["status", "authorization_decision", "started_at"])
        for quotation_item in authorized_items:
            RepairExecutionScopeItem.objects.create(
                activity=activity,
                quotation_item=quotation_item,
                recorded_by=organization_context.user,
            )
        if task.status != RepairTask.Status.IN_PROGRESS:
            task.status = RepairTask.Status.IN_PROGRESS
            task.save(update_fields=["status", "updated_at"])
            record_audit_event(
                organization=organization_context.organization,
                branch=branch_context.branch,
                actor=organization_context.user,
                action="repair_task.execution_started",
                entity_type="repair_task",
                entity_id=task.pk,
                details={"from": previous_task_status, "to": task.status},
            )
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="repair_execution.activity_started",
            entity_type="repair_execution_activity",
            entity_id=activity.pk,
            details={
                "repair_order_id": task.repair_order_id,
                "task_id": task.pk,
                "authorization_decision_id": decision.pk,
                "quotation_revision_id": revision.pk,
                "responsible_employee_id": activity.responsible_employee_id,
                "quotation_item_ids": sorted(selected_item_ids),
            },
        )
    return activity


def finish_execution_activity(
    *,
    organization_context,
    branch_context,
    activity_id,
    status,
    work_performed,
    outcome,
):
    _authorize(
        organization_context=organization_context,
        branch_context=branch_context,
        permission_code=EXECUTION_RESULT_PERMISSION,
    )
    allowed_statuses = {
        RepairExecutionActivity.Status.COMPLETED,
        RepairExecutionActivity.Status.INTERRUPTED,
        RepairExecutionActivity.Status.UNABLE_TO_COMPLETE,
    }
    if status not in allowed_statuses:
        raise ValidationError("Select a valid execution outcome.")
    work_performed = (work_performed or "").strip()
    outcome = (outcome or "").strip()
    if not work_performed or not outcome:
        raise ValidationError("Record both the work performed and its outcome.")

    with transaction.atomic():
        activity = _get_activity(
            organization_context=organization_context,
            branch_context=branch_context,
            activity_id=activity_id,
            lock=True,
        )
        if activity.status != RepairExecutionActivity.Status.IN_PROGRESS:
            raise ValidationError("Only an in-progress execution activity can be closed.")
        previous_status = activity.status
        activity.status = status
        activity.work_performed = work_performed
        activity.outcome = outcome
        activity.finished_at = timezone.now()
        activity._allow_execution_transition = True
        activity.save(
            update_fields=["status", "work_performed", "outcome", "finished_at"]
        )
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="repair_execution.activity_finished",
            entity_type="repair_execution_activity",
            entity_id=activity.pk,
            details={
                "repair_order_id": activity.repair_order_id,
                "task_id": activity.task_id,
                "from": previous_status,
                "to": status,
                "authorization_decision_id": activity.authorization_decision_id,
            },
        )
        if status == RepairExecutionActivity.Status.INTERRUPTED:
            task = RepairTask.objects.select_for_update().get(pk=activity.task_id)
            another_activity_is_active = task.execution_activities.filter(
                status=RepairExecutionActivity.Status.IN_PROGRESS
            ).exclude(pk=activity.pk).exists()
            if not another_activity_is_active and task.status != RepairTask.Status.ON_HOLD:
                previous_task_status = task.status
                task.status = RepairTask.Status.ON_HOLD
                task.save(update_fields=["status", "updated_at"])
                record_audit_event(
                    organization=organization_context.organization,
                    branch=branch_context.branch,
                    actor=organization_context.user,
                    action="repair_task.execution_interrupted",
                    entity_type="repair_task",
                    entity_id=task.pk,
                    details={"from": previous_task_status, "to": task.status},
                )
    return activity
