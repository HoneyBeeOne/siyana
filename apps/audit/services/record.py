from django.core.exceptions import ValidationError

from apps.audit.models import AuditEvent

SENSITIVE_DETAIL_KEYS = {
    "password",
    "password_hash",
    "token",
    "access_token",
    "refresh_token",
    "secret",
    "secret_key",
    "api_key",
    "authorization",
    "credential",
    "credentials",
    "payment_card",
    "card_number",
    "cvv",
}


def _validate_detail_keys(value, path="details"):
    if isinstance(value, dict):
        for key, nested_value in value.items():
            if str(key).strip().lower() in SENSITIVE_DETAIL_KEYS:
                raise ValidationError(
                    f"Sensitive field '{path}.{key}' must not be stored in audit details."
                )
            _validate_detail_keys(nested_value, f"{path}.{key}")
    elif isinstance(value, list):
        for index, nested_value in enumerate(value):
            _validate_detail_keys(nested_value, f"{path}[{index}]")


def record_audit_event(
    *,
    organization,
    action: str,
    entity_type: str,
    entity_id,
    actor=None,
    actor_type=AuditEvent.ActorType.HUMAN,
    branch=None,
    details=None,
    correlation_id="",
) -> AuditEvent:
    """Persist an append-only event; critical callers must include this in their transaction."""
    if actor_type == AuditEvent.ActorType.HUMAN:
        if actor is None or not getattr(actor, "is_authenticated", False):
            raise ValidationError("Human audit events require an authenticated actor.")
        if not getattr(actor, "is_active", False):
            raise ValidationError("Inactive users cannot create human audit events.")
    elif actor_type == AuditEvent.ActorType.SYSTEM:
        if actor is not None:
            raise ValidationError("System audit events cannot have a human actor.")
    else:
        raise ValidationError("Unsupported audit actor type.")

    event_details = {} if details is None else details
    if not isinstance(event_details, dict):
        raise ValidationError("Audit event details must be a JSON object.")
    _validate_detail_keys(event_details)

    event = AuditEvent(
        organization=organization,
        branch=branch,
        actor=actor,
        actor_type=actor_type,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=event_details,
        correlation_id=correlation_id,
    )
    event.save()
    return event
