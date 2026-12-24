from uuid import UUID

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse

from apps.branches.services.context import resolve_branch_context
from apps.organizations.services.authorization import require_organization_permission
from apps.organizations.services.context import resolve_organization_context
from apps.repairs.forms import RepairOrderIntakeForm
from apps.repairs.models import RepairOrder
from apps.repairs.services import create_repair_order_intake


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
        },
    )
