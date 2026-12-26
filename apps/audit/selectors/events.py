from django.db.models import Q

from apps.audit.models import AuditEvent
from apps.repairs.models import (
    InspectionActivity,
    Quotation,
    RepairExecutionActivity,
    RepairTask,
)


def get_repair_order_audit_events(*, organization, order, accessible_branches):
    """Return order and related inspection events visible in branch scope."""
    inspection_activity_ids = list(
        InspectionActivity.objects.filter(
            organization=organization,
            repair_order=order,
        ).values_list("pk", flat=True)
    )
    related_inspection_events = Q(
        entity_type="inspection_activity",
        entity_id__in=[str(activity_id) for activity_id in inspection_activity_ids],
    )
    if inspection_activity_ids:
        related_inspection_events |= Q(
            entity_type__in=[
                "inspection_observation",
                "diagnostic_test",
                "diagnostic_finding",
            ],
            details__activity_id__in=inspection_activity_ids,
        )

    task_ids = list(
        RepairTask.objects.filter(
            organization=organization, repair_order=order
        ).values_list("pk", flat=True)
    )
    quotation_ids = list(
        Quotation.objects.filter(organization=organization, repair_order=order).values_list(
            "pk", flat=True
        )
    )
    related_quotation_events = Q(
        entity_type="quotation", entity_id__in=[str(quotation_id) for quotation_id in quotation_ids]
    )
    related_task_events = Q(
        entity_type="repair_task",
        entity_id__in=[str(task_id) for task_id in task_ids],
    )
    execution_activity_ids = list(
        RepairExecutionActivity.objects.filter(
            organization=organization,
            repair_order=order,
        ).values_list("pk", flat=True)
    )
    related_execution_events = Q(
        entity_type="repair_execution_activity",
        entity_id__in=[str(activity_id) for activity_id in execution_activity_ids],
    )
    return (
        AuditEvent.objects.filter(organization=organization)
        .filter(
            Q(entity_type="repair_order", entity_id=str(order.pk))
            | related_inspection_events
            | related_task_events
            | related_quotation_events
            | related_execution_events
        )
        .filter(Q(branch__isnull=True) | Q(branch__in=accessible_branches))
        .select_related("actor", "branch")
        .order_by("-occurred_at", "-pk")
    )
