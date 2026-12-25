from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit_event
from apps.organizations.services.authorization import require_organization_permission
from apps.repairs.models import (
    DiagnosticFinding,
    DiagnosticTest,
    InspectionActivity,
    InspectionObservation,
)

DIAGNOSTICS_MANAGE_PERMISSION = "repairs.diagnostics.manage"


def _authorize(*, organization_context, branch_context):
    require_organization_permission(
        context=organization_context, permission_code=DIAGNOSTICS_MANAGE_PERMISSION
    )
    if branch_context.organization_context != organization_context:
        raise PermissionDenied


def create_inspection_activity(*, organization_context, branch_context, repair_order, data):
    _authorize(organization_context=organization_context, branch_context=branch_context)
    if repair_order.organization_id != organization_context.organization.pk:
        raise PermissionDenied
    if repair_order.operational_branch_id != branch_context.branch.pk:
        raise PermissionDenied
    with transaction.atomic():
        activity = InspectionActivity(
            repair_order=repair_order,
            organization=organization_context.organization,
            branch=branch_context.branch,
            performed_by=organization_context.user,
            **data,
        )
        activity.full_clean()
        activity.save()
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="inspection.activity_created",
            entity_type="inspection_activity",
            entity_id=activity.pk,
            details={"repair_order_id": repair_order.pk, "activity_type": activity.activity_type},
        )
    return activity


def _get_authorized_activity(*, organization_context, branch_context, activity_id):
    try:
        return InspectionActivity.objects.select_related("repair_order").get(
            pk=activity_id,
            organization=organization_context.organization,
            branch=branch_context.branch,
            repair_order__organization=organization_context.organization,
            repair_order__operational_branch=branch_context.branch,
        )
    except InspectionActivity.DoesNotExist as error:
        raise PermissionDenied from error


def add_observation(*, organization_context, branch_context, activity_id, description):
    _authorize(organization_context=organization_context, branch_context=branch_context)
    with transaction.atomic():
        activity = _get_authorized_activity(
            organization_context=organization_context,
            branch_context=branch_context,
            activity_id=activity_id,
        )
        if activity.status != InspectionActivity.Status.IN_PROGRESS:
            raise ValidationError(
                "Observations can only be added while the activity is in progress."
            )
        observation = InspectionObservation.objects.create(
            activity=activity, description=description, recorded_by=organization_context.user
        )
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="inspection.observation_recorded",
            entity_type="inspection_observation",
            entity_id=observation.pk,
            details={"activity_id": activity.pk},
        )
    return observation


def add_diagnostic_test(*, organization_context, branch_context, activity_id, data):
    _authorize(organization_context=organization_context, branch_context=branch_context)
    with transaction.atomic():
        activity = _get_authorized_activity(
            organization_context=organization_context,
            branch_context=branch_context,
            activity_id=activity_id,
        )
        if activity.status != InspectionActivity.Status.IN_PROGRESS:
            raise ValidationError("Tests can only be recorded while the activity is in progress.")
        test = DiagnosticTest.objects.create(
            activity=activity, recorded_by=organization_context.user, **data
        )
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="inspection.test_recorded",
            entity_type="diagnostic_test",
            entity_id=test.pk,
            details={"activity_id": activity.pk, "outcome": test.outcome},
        )
    return test


def add_diagnostic_finding(*, organization_context, branch_context, activity_id, data):
    _authorize(organization_context=organization_context, branch_context=branch_context)
    with transaction.atomic():
        activity = _get_authorized_activity(
            organization_context=organization_context,
            branch_context=branch_context,
            activity_id=activity_id,
        )
        if activity.status != InspectionActivity.Status.IN_PROGRESS:
            raise ValidationError(
                "Findings can only be recorded while the activity is in progress."
            )
        finding = DiagnosticFinding.objects.create(
            activity=activity, recorded_by=organization_context.user, **data
        )
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="inspection.finding_recorded",
            entity_type="diagnostic_finding",
            entity_id=finding.pk,
            details={"activity_id": activity.pk, "classification": finding.classification},
        )
    return finding


def transition_inspection_activity(*, organization_context, branch_context, activity_id, status):
    _authorize(organization_context=organization_context, branch_context=branch_context)
    allowed = {
        InspectionActivity.Status.IN_PROGRESS: {
            InspectionActivity.Status.COMPLETED,
            InspectionActivity.Status.INTERRUPTED,
            InspectionActivity.Status.UNABLE_TO_COMPLETE,
        }
    }
    with transaction.atomic():
        activity = _get_authorized_activity(
            organization_context=organization_context,
            branch_context=branch_context,
            activity_id=activity_id,
        )
        if status not in allowed.get(activity.status, set()):
            raise ValidationError("This activity cannot make that status transition.")
        previous_status = activity.status
        activity.status = status
        activity.completed_at = (
            timezone.now() if status == InspectionActivity.Status.COMPLETED else None
        )
        activity.full_clean()
        activity.save(update_fields=["status", "completed_at"])
        record_audit_event(
            organization=organization_context.organization,
            branch=branch_context.branch,
            actor=organization_context.user,
            action="inspection.activity_status_changed",
            entity_type="inspection_activity",
            entity_id=activity.pk,
            details={"from": previous_status, "to": status},
        )
    return activity
