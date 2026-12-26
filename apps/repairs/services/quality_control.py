from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.audit.services.record import record_audit_event
from apps.branches.services.access import get_accessible_branches_queryset
from apps.organizations.models import OrganizationMembership
from apps.organizations.services.authorization import require_organization_permission
from apps.organizations.services.context import resolve_organization_context
from apps.repairs.models import (
    QualityControlAssessment,
    QualityControlCheck,
    RepairExecutionActivity,
    RepairTask,
)

QUALITY_CONTROL_VIEW_PERMISSION = "repairs.quality_control.view"
QUALITY_CONTROL_MANAGE_PERMISSION = "repairs.quality_control.manage"
QUALITY_CONTROL_RESULT_PERMISSION = "repairs.quality_control.record_result"
QUALITY_CONTROL_DECIDE_PERMISSION = "repairs.quality_control.decide"


def is_quality_control_ready(task):
    """Return whether all task execution activities are resolved for QC."""
    activities = task.execution_activities.all()
    return (
        activities.filter(status=RepairExecutionActivity.Status.COMPLETED).exists()
        and not activities.filter(
            status__in=[
                RepairExecutionActivity.Status.PLANNED,
                RepairExecutionActivity.Status.IN_PROGRESS,
            ]
        ).exists()
    )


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


def create_quality_control_assessment(
    *, organization_context, branch_context, task_id, reviewer, title, notes="",
    checks, reassessment_of_id=None,
):
    _authorize(
        organization_context=organization_context,
        branch_context=branch_context,
        permission_code=QUALITY_CONTROL_MANAGE_PERMISSION,
    )
    title = (title or "").strip()
    check_definitions = list(checks or [])
    if not title:
        raise ValidationError("Enter an assessment title.")
    if not check_definitions:
        raise ValidationError("Add at least one quality-control check.")
    if not _employee_has_branch_access(
        employee=reviewer, organization=organization_context.organization, branch=branch_context.branch
    ):
        raise ValidationError("The reviewer must be an active organization member with access to this branch.")

    with transaction.atomic():
        try:
            task = RepairTask.objects.select_for_update().select_related("repair_order").get(
                pk=task_id,
                organization=organization_context.organization,
                branch=branch_context.branch,
                repair_order__organization=organization_context.organization,
                repair_order__operational_branch=branch_context.branch,
            )
        except RepairTask.DoesNotExist as error:
            raise PermissionDenied from error
        completed_execution_activities = list(task.execution_activities.filter(
            status=RepairExecutionActivity.Status.COMPLETED
        ).order_by("pk"))
        if not completed_execution_activities:
            raise ValidationError("At least one completed repair execution activity is required before quality control.")
        if not is_quality_control_ready(task):
            raise ValidationError("All planned and active repair execution activities must be resolved before quality control starts.")
        if task.status not in {
            RepairTask.Status.IN_PROGRESS,
            RepairTask.Status.AWAITING_QUALITY_CONTROL,
            RepairTask.Status.QUALITY_CONTROL_FAILED,
        }:
            raise ValidationError("Quality control cannot be started for a task in its current state.")
        if QualityControlAssessment.objects.filter(
            task=task, decision=QualityControlAssessment.Decision.PENDING
        ).exists():
            raise ValidationError("Complete the existing pending quality-control assessment before creating another.")

        previous_assessment = None
        if reassessment_of_id is not None:
            previous_assessment = QualityControlAssessment.objects.filter(
                pk=reassessment_of_id,
                task=task,
                organization=organization_context.organization,
                branch=branch_context.branch,
            ).first()
            if previous_assessment is None:
                raise PermissionDenied
            if previous_assessment.decision not in {
                QualityControlAssessment.Decision.REJECTED,
                QualityControlAssessment.Decision.BLOCKED,
            }:
                raise ValidationError("Only a rejected or blocked assessment can be reassessed.")

        assessment = QualityControlAssessment.objects.create(
            repair_order=task.repair_order,
            task=task,
            organization=organization_context.organization,
            branch=branch_context.branch,
            reviewer=reviewer,
            created_by=organization_context.user,
            reassessment_of=previous_assessment,
            title=title,
            notes=(notes or "").strip(),
        )
        assessment.execution_activities.set(completed_execution_activities)
        if task.status != RepairTask.Status.AWAITING_QUALITY_CONTROL:
            task.status = RepairTask.Status.AWAITING_QUALITY_CONTROL
            task.save(update_fields=["status", "updated_at"])
            record_audit_event(
                organization=organization_context.organization,
                branch=branch_context.branch,
                actor=organization_context.user,
                action="repair_task.quality_control_started",
                entity_type="repair_task",
                entity_id=task.pk,
                details={"assessment_id": assessment.pk},
            )
        for position, definition in enumerate(check_definitions):
            check_title = (definition.get("title") or "").strip()
            if not check_title:
                raise ValidationError("Every quality-control check needs a title.")
            QualityControlCheck.objects.create(
                assessment=assessment,
                title=check_title,
                description=(definition.get("description") or "").strip(),
                expected_result=(definition.get("expected_result") or "").strip(),
                is_required=bool(definition.get("is_required", True)),
                position=position,
            )
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="quality_control.assessment_created",
            entity_type="quality_control_assessment",
            entity_id=assessment.pk,
            details={
                "repair_order_id": task.repair_order_id,
                "task_id": task.pk,
                "reviewer_id": reviewer.pk,
                "execution_activity_ids": [activity.pk for activity in completed_execution_activities],
                "check_count": len(check_definitions),
                "reassessment_of_id": previous_assessment.pk if previous_assessment else None,
            },
        )
    return assessment


def record_quality_control_check_result(
    *, organization_context, branch_context, check_id, result, actual_result="", notes="",
):
    _authorize(
        organization_context=organization_context,
        branch_context=branch_context,
        permission_code=QUALITY_CONTROL_RESULT_PERMISSION,
    )
    allowed_results = set(QualityControlCheck.Result.values) - {QualityControlCheck.Result.PENDING}
    if result not in allowed_results:
        raise ValidationError("Select a valid quality-control result.")
    with transaction.atomic():
        try:
            check = QualityControlCheck.objects.select_for_update().select_related(
                "assessment", "assessment__task"
            ).get(
                pk=check_id,
                assessment__organization=organization_context.organization,
                assessment__branch=branch_context.branch,
                assessment__task__organization=organization_context.organization,
                assessment__task__branch=branch_context.branch,
            )
        except QualityControlCheck.DoesNotExist as error:
            raise PermissionDenied from error
        assessment = QualityControlAssessment.objects.select_for_update().get(pk=check.assessment_id)
        if assessment.decision != QualityControlAssessment.Decision.PENDING:
            raise ValidationError("This assessment has already been completed.")
        if check.result != QualityControlCheck.Result.PENDING:
            raise ValidationError("A recorded check result cannot be overwritten. Create a reassessment to test again.")
        actual_result = (actual_result or "").strip()
        notes = (notes or "").strip()
        if result in {QualityControlCheck.Result.PASSED, QualityControlCheck.Result.FAILED, QualityControlCheck.Result.INCONCLUSIVE} and not actual_result:
            raise ValidationError("Record the observed result for this check.")
        if result in {QualityControlCheck.Result.NOT_APPLICABLE, QualityControlCheck.Result.NOT_PERFORMED} and not notes:
            raise ValidationError("Explain why this check was not applicable or could not be performed.")
        check.result = result
        check.actual_result = actual_result
        check.notes = notes
        check.recorded_by = organization_context.user
        check.recorded_at = timezone.now()
        check._allow_result_transition = True
        check.save(update_fields=["result", "actual_result", "notes", "recorded_by", "recorded_at"])
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="quality_control.check_result_recorded",
            entity_type="quality_control_assessment",
            entity_id=assessment.pk,
            details={"task_id": assessment.task_id, "check_id": check.pk, "result": result},
        )
    return check


def complete_quality_control_assessment(*, organization_context, branch_context, assessment_id):
    _authorize(
        organization_context=organization_context,
        branch_context=branch_context,
        permission_code=QUALITY_CONTROL_DECIDE_PERMISSION,
    )
    with transaction.atomic():
        try:
            assessment = QualityControlAssessment.objects.select_for_update().get(
                pk=assessment_id,
                organization=organization_context.organization,
                branch=branch_context.branch,
                task__organization=organization_context.organization,
                task__branch=branch_context.branch,
            )
        except QualityControlAssessment.DoesNotExist as error:
            raise PermissionDenied from error
        if assessment.decision != QualityControlAssessment.Decision.PENDING:
            raise ValidationError("This assessment has already been completed.")
        checks = list(assessment.checks.select_for_update().order_by("position", "pk"))
        if not checks:
            raise ValidationError("An assessment must contain at least one check.")
        required = [check for check in checks if check.is_required]
        failed = [check for check in required if check.result == QualityControlCheck.Result.FAILED]
        unresolved = [
            check for check in required
            if check.result in {
                QualityControlCheck.Result.PENDING,
                QualityControlCheck.Result.INCONCLUSIVE,
                QualityControlCheck.Result.NOT_PERFORMED,
            }
        ]
        if failed:
            decision = QualityControlAssessment.Decision.REJECTED
        elif unresolved:
            decision = QualityControlAssessment.Decision.BLOCKED
        else:
            decision = QualityControlAssessment.Decision.ACCEPTED
        assessment.decision = decision
        assessment.completed_at = timezone.now()
        task = RepairTask.objects.select_for_update().get(pk=assessment.task_id)
        if decision == QualityControlAssessment.Decision.ACCEPTED:
            task.status = RepairTask.Status.READY_FOR_HANDOVER
        elif decision == QualityControlAssessment.Decision.REJECTED:
            task.status = RepairTask.Status.QUALITY_CONTROL_FAILED
        else:
            task.status = RepairTask.Status.AWAITING_QUALITY_CONTROL
        task.save(update_fields=["status", "updated_at"])
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="repair_task.quality_control_decision_applied",
            entity_type="repair_task",
            entity_id=task.pk,
            details={"assessment_id": assessment.pk, "assessment_decision": decision, "task_status": task.status},
        )
        assessment._allow_decision_transition = True
        assessment.save(update_fields=["decision", "completed_at"])
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="quality_control.assessment_completed",
            entity_type="quality_control_assessment",
            entity_id=assessment.pk,
            details={
                "task_id": assessment.task_id,
                "decision": decision,
                "failed_required_check_ids": [check.pk for check in failed],
                "unresolved_required_check_ids": [check.pk for check in unresolved],
            },
        )
    return assessment
