from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit_event
from apps.branches.services.context import BranchContext, resolve_branch_context
from apps.customers.models import Customer
from apps.customers.services.phone_numbers import normalize_phone_number
from apps.devices.models import Device
from apps.organizations.services.authorization import require_organization_permission
from apps.repairs.models import RepairOrder

INTAKE_PERMISSION = "repairs.intake.create"


def create_repair_order_intake(
    *,
    branch_context: BranchContext,
    customer_name=None,
    customer_phone_number=None,
    customer_email="",
    customer_id=None,
    manufacturer="",
    device_model=None,
    imei="",
    serial_number="",
    color="",
    storage_capacity="",
    device_id=None,
    customer_reported_issue,
    received_at=None,
    correlation_id="",
) -> RepairOrder:
    """Create an intake and its required audit event in one transaction."""
    context = branch_context.organization_context
    validated_branch_context = resolve_branch_context(
        organization_context=context,
        branch_id=branch_context.branch.pk,
    )
    require_organization_permission(
        context=context,
        permission_code=INTAKE_PERMISSION,
    )

    if customer_id is not None and (customer_name or customer_email):
        raise ValidationError(
            "Choose an existing customer or provide details for a new customer, not both."
        )
    if customer_id is None and (not customer_name or not customer_phone_number):
        raise ValidationError("A customer name and phone number are required for a new customer.")

    if device_id is not None and any(
        [manufacturer, device_model, imei, serial_number, color, storage_capacity]
    ):
        raise ValidationError(
            "Choose an existing device or provide details for a new device, not both."
        )
    if device_id is None and not device_model:
        raise ValidationError("A model name is required for a new device.")

    if not isinstance(customer_reported_issue, str) or not customer_reported_issue.strip():
        raise ValidationError("A customer-reported issue is required.")

    organization = context.organization
    branch = validated_branch_context.branch
    received_at = received_at or timezone.now()

    with transaction.atomic():
        if customer_id is not None:
            try:
                customer = Customer.objects.get(pk=customer_id, organization=organization)
            except Customer.DoesNotExist as error:
                raise PermissionDenied from error
            if normalize_phone_number(customer.phone_number) != normalize_phone_number(
                customer_phone_number or ""
            ):
                raise ValidationError(
                    "The selected customer does not match the submitted mobile number."
                )
            customer_created = False
        else:
            customer = Customer(
                organization=organization,
                display_name=customer_name.strip(),
                phone_number=customer_phone_number.strip(),
                email=customer_email.strip(),
            )
            customer.full_clean()
            customer.save()
            customer_created = True

        if device_id is not None:
            try:
                device = Device.objects.get(
                    pk=device_id,
                    organization=organization,
                    customer=customer,
                )
            except Device.DoesNotExist as error:
                raise PermissionDenied from error
            device_created = False
        else:
            device = Device(
                organization=organization,
                customer=customer,
                manufacturer=manufacturer.strip(),
                model_name=device_model.strip(),
                imei=imei.strip(),
                serial_number=serial_number.strip(),
                color=color.strip(),
                storage_capacity=storage_capacity.strip(),
            )
            device.full_clean()
            device.save()
            device_created = True

        order = RepairOrder(
            organization=organization,
            customer=customer,
            device=device,
            registration_branch=branch,
            operational_branch=branch,
            customer_reported_issue=customer_reported_issue.strip(),
            received_at=received_at,
        )
        order.full_clean()
        order.save()

        record_audit_event(
            organization=organization,
            branch=branch,
            actor=context.user,
            action="repair_order.intake_created",
            entity_type="repair_order",
            entity_id=order.pk,
            correlation_id=correlation_id,
            details={
                "customer_id": customer.pk,
                "device_id": device.pk,
                "customer_created": customer_created,
                "device_created": device_created,
                "registration_branch_id": branch.pk,
            },
        )

    return order
