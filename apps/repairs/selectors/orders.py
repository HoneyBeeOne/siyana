from django.db.models import CharField, Q
from django.db.models.functions import Cast

from apps.repairs.models import RepairOrder


def get_repair_orders(*, organization, branch, query=""):
    orders = (
        RepairOrder.objects.filter(organization=organization, operational_branch=branch)
        .select_related("customer", "device", "registration_branch", "operational_branch")
        .order_by("-received_at", "-pk")
    )
    query = (query or "").strip()
    if query:
        orders = orders.annotate(public_id_text=Cast("public_id", output_field=CharField()))
        orders = orders.filter(
            Q(public_id_text__icontains=query)
            | Q(customer__display_name__icontains=query)
            | Q(device__manufacturer__icontains=query)
            | Q(device__model_name__icontains=query)
        )
    return orders


def get_repair_order(*, organization, branch, public_id):
    return (
        RepairOrder.objects.filter(
            organization=organization, operational_branch=branch, public_id=public_id
        )
        .select_related("customer", "device", "registration_branch", "operational_branch")
        .first()
    )
