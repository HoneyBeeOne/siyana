from django.db.models import Q

from apps.audit.models import AuditEvent


def get_repair_order_audit_events(*, organization, order, accessible_branches):
    """Return order events visible in the viewer's accessible branch scope."""
    return (
        AuditEvent.objects.filter(
            organization=organization, entity_type="repair_order", entity_id=str(order.pk)
        )
        .filter(Q(branch__isnull=True) | Q(branch__in=accessible_branches))
        .select_related("actor", "branch")
        .order_by("-occurred_at", "-pk")
    )
