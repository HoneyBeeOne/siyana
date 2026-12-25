from uuid import UUID

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse

from apps.audit.selectors import get_repair_order_audit_events
from apps.branches.services.access import get_accessible_branches_queryset
from apps.branches.services.context import resolve_branch_context
from apps.customers.models import Customer
from apps.customers.services.phone_numbers import normalize_phone_number
from apps.devices.models import Device
from apps.organizations.services.authorization import (
    has_organization_permission,
    require_organization_permission,
)
from apps.organizations.services.context import resolve_organization_context
from apps.repairs.forms import RepairOrderIntakeForm
from apps.repairs.models import RepairOrder
from apps.repairs.selectors.orders import get_repair_order, get_repair_orders
from apps.repairs.services import create_repair_order_intake

REPAIR_INSPECT_PERMISSION = "repairs.inspect"
AUDIT_VIEW_PERMISSION = "audit.view"


@login_required
def repair_order_list(request, organization_id, branch_id):
    organization_context = resolve_organization_context(
        user=request.user, organization_id=organization_id
    )
    branch_context = resolve_branch_context(
        organization_context=organization_context, branch_id=branch_id
    )
    require_organization_permission(
        context=organization_context, permission_code=REPAIR_INSPECT_PERMISSION
    )
    query = request.GET.get("q", "").strip()
    orders = get_repair_orders(
        organization=organization_context.organization,
        branch=branch_context.branch,
        query=query,
    )
    page_obj = Paginator(orders, 20).get_page(request.GET.get("page"))
    return render(
        request,
        "repairs/order_list.html",
        {
            "organization": organization_context.organization,
            "branch": branch_context.branch,
            "page_obj": page_obj,
            "search_query": query,
            "total_orders": orders.count(),
        },
    )


@login_required
def repair_order_detail(request, organization_id, branch_id, public_id):
    organization_context = resolve_organization_context(
        user=request.user, organization_id=organization_id
    )
    branch_context = resolve_branch_context(
        organization_context=organization_context, branch_id=branch_id
    )
    require_organization_permission(
        context=organization_context, permission_code=REPAIR_INSPECT_PERMISSION
    )
    order = get_repair_order(
        organization=organization_context.organization,
        branch=branch_context.branch,
        public_id=public_id,
    )
    if order is None:
        raise Http404

    audit_visible = has_organization_permission(
        context=organization_context, permission_code=AUDIT_VIEW_PERMISSION
    )
    audit_events = []
    if audit_visible:
        accessible_branches = get_accessible_branches_queryset(context=organization_context)
        audit_events = get_repair_order_audit_events(
            organization=organization_context.organization,
            order=order,
            accessible_branches=accessible_branches,
        )
        for event in audit_events:
            event.display_action = event.action.replace(".", " ").replace("_", " ").title()
    return render(
        request,
        "repairs/order_detail.html",
        {
            "organization": organization_context.organization,
            "branch": branch_context.branch,
            "order": order,
            "audit_visible": audit_visible,
            "audit_events": audit_events,
        },
    )


@login_required
def repair_order_intake(request, organization_id, branch_id):
    organization_context = resolve_organization_context(
        user=request.user,
        organization_id=organization_id,
    )
    branch_context = resolve_branch_context(
        organization_context=organization_context,
        branch_id=branch_id,
    )
    require_organization_permission(
        context=organization_context,
        permission_code="repairs.intake.create",
    )

    form_data = request.POST if request.method == "POST" else None
    form = RepairOrderIntakeForm(
        form_data,
        organization=organization_context.organization,
    )
    if request.method == "POST" and form.is_valid():
        order = create_repair_order_intake(
            branch_context=branch_context,
            **form.cleaned_data,
        )
        messages.success(request, f"Repair order {order.public_id} was created.")
        return redirect(
            reverse(
                "repairs:intake",
                kwargs={"organization_id": organization_id, "branch_id": branch_id},
            )
            + f"?created={order.public_id}"
        )

    created_order = None
    created_public_id = request.GET.get("created")
    if created_public_id:
        try:
            parsed_public_id = UUID(created_public_id)
        except (ValueError, TypeError, AttributeError):
            parsed_public_id = None
        if parsed_public_id is not None:
            created_order = (
                RepairOrder.objects.filter(
                    public_id=parsed_public_id,
                    organization=organization_context.organization,
                    registration_branch=branch_context.branch,
                )
                .select_related("customer", "device")
                .first()
            )

    return render(
        request,
        "repairs/intake.html",
        {
            "form": form,
            "organization": organization_context.organization,
            "branch": branch_context.branch,
            "created_order": created_order,
            "intake_diagnostics_enabled": settings.SIYANA_INTAKE_DIAGNOSTICS,
        },
    )


@login_required
def customer_devices(request, organization_id, branch_id):
    """List devices belonging to a selected customer within the organization."""
    organization_context = resolve_organization_context(
        user=request.user, organization_id=organization_id
    )
    resolve_branch_context(organization_context=organization_context, branch_id=branch_id)
    require_organization_permission(
        context=organization_context, permission_code="repairs.intake.create"
    )
    customer_id = request.GET.get("customer_id", "")
    try:
        customer_id = int(customer_id)
    except (TypeError, ValueError):
        customer_id = None
    customer = Customer.objects.filter(
        pk=customer_id, organization=organization_context.organization
    ).first()
    if customer is None:
        return JsonResponse({"devices": []}, status=404)
    devices = Device.objects.filter(
        organization=organization_context.organization, customer=customer
    ).order_by("manufacturer", "model_name", "pk")
    return JsonResponse(
        {
            "devices": [
                {
                    "id": device.pk,
                    "manufacturer": device.manufacturer,
                    "model_name": device.model_name,
                    "label": str(device),
                    "color": device.color,
                    "storage_capacity": device.storage_capacity,
                    "imei_suffix": device.imei[-4:] if device.imei else "",
                }
                for device in devices
            ]
        }
    )


@login_required
def customer_lookup(request, organization_id, branch_id):
    """Find customers by mobile number within the authorized organization."""
    organization_context = resolve_organization_context(
        user=request.user, organization_id=organization_id
    )
    resolve_branch_context(organization_context=organization_context, branch_id=branch_id)
    require_organization_permission(
        context=organization_context, permission_code="repairs.intake.create"
    )
    normalized = normalize_phone_number(request.GET.get("phone", "").strip())
    if len(normalized) < 6:
        return JsonResponse({"matches": []})
    matches = []
    customers = (
        Customer.objects.filter(organization=organization_context.organization)
        .only("id", "display_name", "phone_number", "email")
        .order_by("display_name", "pk")
    )
    for customer in customers.iterator():
        if normalize_phone_number(customer.phone_number) == normalized:
            matches.append(
                {
                    "id": customer.pk,
                    "name": customer.display_name,
                    "phone_number": customer.phone_number,
                    "email": customer.email,
                }
            )
    return JsonResponse({"matches": matches})
