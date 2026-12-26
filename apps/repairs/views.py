from uuid import UUID

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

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
from apps.repairs.forms import (
    CustomerDecisionForm,
    DiagnosticFindingForm,
    DiagnosticTestForm,
    ExecutionActivityForm,
    ExecutionParticipantForm,
    ExecutionResultForm,
    ExecutionStartForm,
    InspectionActivityForm,
    ObservationForm,
    QualityControlAssessmentForm,
    QualityControlCheckResultForm,
    QuotationItemEditFormSet,
    QuotationItemFormSet,
    QuotationTermsForm,
    RepairOrderIntakeForm,
    RepairTaskForm,
)
from apps.repairs.models import (
    InspectionActivity,
    QuotationItem,
    QuotationRevision,
    RepairExecutionActivity,
    QualityControlAssessment,
    QualityControlCheck,
    RepairOrder,
    RepairTask,
)
from apps.repairs.selectors.orders import get_repair_order, get_repair_orders
from apps.repairs.services import (
    AUTHORIZATION_RECORD_PERMISSION,
    AUTHORIZATION_VIEW_PERMISSION,
    AUTHORIZATION_WITHDRAW_PERMISSION,
    EXECUTION_MANAGE_PERMISSION,
    EXECUTION_RESULT_PERMISSION,
    EXECUTION_START_PERMISSION,
    EXECUTION_VIEW_PERMISSION,
    QUOTATIONS_ISSUE_PERMISSION,
    QUOTATIONS_LIFECYCLE_PERMISSION,
    QUOTATIONS_MANAGE_PERMISSION,
    TASKS_MANAGE_PERMISSION,
    add_diagnostic_finding,
    add_diagnostic_test,
    add_execution_participant,
    add_observation,
    cancel_quotation_revision,
    cancel_repair_task,
    create_execution_activity,
    create_inspection_activity,
    create_quotation_draft,
    create_quotation_revision,
    create_repair_order_intake,
    create_repair_task,
    expire_quotation_revision,
    finish_execution_activity,
    get_task_authorization,
    issue_quotation_revision,
    record_customer_decision,
    start_execution_activity,
    transition_inspection_activity,
    update_quotation_draft,
    withdraw_customer_authorization,
    QUALITY_CONTROL_VIEW_PERMISSION,
    QUALITY_CONTROL_MANAGE_PERMISSION,
    QUALITY_CONTROL_RESULT_PERMISSION,
    QUALITY_CONTROL_DECIDE_PERMISSION,
    create_quality_control_assessment,
    is_quality_control_ready,
    record_quality_control_check_result,
    complete_quality_control_assessment,
)

REPAIR_INSPECT_PERMISSION = "repairs.inspect"
AUDIT_VIEW_PERMISSION = "audit.view"
DIAGNOSTICS_MANAGE_PERMISSION = "repairs.diagnostics.manage"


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
            "diagnostics_manage": has_organization_permission(
                context=organization_context, permission_code=DIAGNOSTICS_MANAGE_PERMISSION
            ),
            "tasks_manage": has_organization_permission(
                context=organization_context, permission_code=TASKS_MANAGE_PERMISSION
            ),
            "quotation_now": timezone.now(),
            "quotation_revisions": QuotationRevision.objects.filter(
                quotation__repair_order=order,
                quotation__organization=organization_context.organization,
                quotation__branch=branch_context.branch,
            )
            .select_related(
                "quotation",
                "created_by",
                "issued_by",
                "cancelled_by",
                "expired_by",
                "superseded_by",
                "superseded_by_revision",
            )
            .prefetch_related("items__task")
            .order_by("quotation__created_at", "quotation_id", "revision_number"),
            "quotations_issue": has_organization_permission(
                context=organization_context, permission_code=QUOTATIONS_ISSUE_PERMISSION
            ),
            "quotations_lifecycle": has_organization_permission(
                context=organization_context, permission_code=QUOTATIONS_LIFECYCLE_PERMISSION
            ),
            "quotations_manage": has_organization_permission(
                context=organization_context, permission_code=QUOTATIONS_MANAGE_PERMISSION
            ),
            "repair_tasks": order.tasks.filter(
                organization=organization_context.organization, branch=branch_context.branch
            )
            .select_related("created_by")
            .prefetch_related("findings"),
            "inspection_activities": order.inspection_activities.filter(
                organization=organization_context.organization, branch=branch_context.branch
            )
            .select_related("performed_by")
            .prefetch_related("observations", "tests", "findings"),
        },
    )


@login_required
def quotation_draft(
    request, organization_id, branch_id, public_id, quotation_public_id=None, revision_number=None
):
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
    require_organization_permission(
        context=organization_context, permission_code=QUOTATIONS_MANAGE_PERMISSION
    )

    revision = None
    if quotation_public_id is not None:
        revision = (
            QuotationRevision.objects.filter(
                quotation__public_id=quotation_public_id,
                revision_number=revision_number,
                quotation__repair_order=order,
                quotation__organization=organization_context.organization,
                quotation__branch=branch_context.branch,
            )
            .select_related("quotation")
            .first()
        )
        if revision is None:
            raise Http404
        if revision.status != QuotationRevision.Status.DRAFT:
            raise Http404

    formset_class = QuotationItemEditFormSet if revision is not None else QuotationItemFormSet
    formset = formset_class(
        request.POST or None,
        instance=revision or QuotationRevision(),
        queryset=revision.items.all() if revision else QuotationItem.objects.none(),
        prefix="items",
    )
    allowed_tasks = RepairTask.objects.filter(
        repair_order=order,
        organization=organization_context.organization,
        branch=branch_context.branch,
        status=RepairTask.Status.IDENTIFIED,
    ).order_by("created_at", "pk")
    for item_form in formset.forms:
        item_form.fields["task"].queryset = allowed_tasks
    terms_form = QuotationTermsForm(
        request.POST or None,
        initial={
            "terms": revision.terms if revision else "",
            "valid_until": timezone.localtime(revision.valid_until).strftime("%Y-%m-%dT%H:%M")
            if revision and revision.valid_until
            else "",
        },
        prefix="quotation",
    )

    if request.method == "POST" and formset.is_valid() and terms_form.is_valid():
        items = []
        for item_form in formset.forms:
            data = getattr(item_form, "cleaned_data", {})
            if not data or data.get("DELETE") or not data.get("task"):
                continue
            item = {
                "task": data["task"],
                "description": data["description"],
                "quantity": data["quantity"],
                "unit_price": data["unit_price"],
                "discount_amount": data["discount_amount"],
                "tax_amount": data["tax_amount"],
            }
            if item_form.instance.pk:
                item["id"] = item_form.instance.pk
            items.append(item)
        try:
            if revision is None:
                saved_revision = create_quotation_draft(
                    organization_context=organization_context,
                    branch_context=branch_context,
                    repair_order=order,
                    items=items,
                    terms=terms_form.cleaned_data["terms"],
                    valid_until=terms_form.cleaned_data["valid_until"],
                )
            else:
                saved_revision = update_quotation_draft(
                    organization_context=organization_context,
                    branch_context=branch_context,
                    revision_id=revision.pk,
                    items=items,
                    terms=terms_form.cleaned_data["terms"],
                    valid_until=terms_form.cleaned_data["valid_until"],
                )
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            return render(
                request,
                "repairs/quotation_saved.html",
                {
                    "organization": organization_context.organization,
                    "branch": branch_context.branch,
                    "order": order,
                    "revision": saved_revision,
                    "items": saved_revision.items.select_related("task").all(),
                    "return_url": reverse(
                        "repairs:order_detail",
                        kwargs={
                            "organization_id": organization_id,
                            "branch_id": branch_id,
                            "public_id": order.public_id,
                        },
                    ),
                },
            )

    return render(
        request,
        "repairs/quotation_form.html",
        {
            "organization": organization_context.organization,
            "branch": branch_context.branch,
            "order": order,
            "revision": revision,
            "formset": formset,
            "terms_form": terms_form,
            "editing": revision is not None,
        },
    )


@login_required
def quotation_lifecycle(
    request, organization_id, branch_id, public_id, quotation_public_id, revision_number
):
    if request.method != "POST":
        raise Http404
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
    revision = QuotationRevision.objects.filter(
        quotation__public_id=quotation_public_id,
        quotation__repair_order=order,
        quotation__organization=organization_context.organization,
        quotation__branch=branch_context.branch,
        revision_number=revision_number,
    ).first()
    if revision is None:
        raise Http404
    action = request.POST.get("action", "")
    try:
        if action == "issue":
            issue_quotation_revision(
                organization_context=organization_context,
                branch_context=branch_context,
                revision_id=revision.pk,
            )
            messages.success(request, f"Quotation revision {revision.revision_number} issued.")
        elif action == "revise":
            new_revision = create_quotation_revision(
                organization_context=organization_context,
                branch_context=branch_context,
                source_revision_id=revision.pk,
                reason=request.POST.get("reason", ""),
            )
            messages.success(
                request,
                f"Draft revision {new_revision.revision_number} created from revision {revision.revision_number}.",
            )
            return redirect(
                reverse(
                    "repairs:quotation_edit",
                    kwargs={
                        "organization_id": organization_id,
                        "branch_id": branch_id,
                        "public_id": order.public_id,
                        "quotation_public_id": new_revision.quotation.public_id,
                        "revision_number": new_revision.revision_number,
                    },
                )
            )
        elif action == "cancel":
            cancel_quotation_revision(
                organization_context=organization_context,
                branch_context=branch_context,
                revision_id=revision.pk,
                reason=request.POST.get("reason", ""),
            )
            messages.success(request, f"Quotation revision {revision.revision_number} cancelled.")
        elif action == "expire":
            expire_quotation_revision(
                organization_context=organization_context,
                branch_context=branch_context,
                revision_id=revision.pk,
            )
            messages.success(
                request, f"Quotation revision {revision.revision_number} marked expired."
            )
        else:
            raise ValidationError("Unsupported quotation action.")
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    return redirect(
        reverse(
            "repairs:order_detail",
            kwargs={
                "organization_id": organization_id,
                "branch_id": branch_id,
                "public_id": order.public_id,
            },
        )
    )


@login_required
def repair_task_create(request, organization_id, branch_id, public_id):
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
    require_organization_permission(
        context=organization_context, permission_code=TASKS_MANAGE_PERMISSION
    )
    form = RepairTaskForm(
        request.POST or None,
        organization=organization_context.organization,
        branch=branch_context.branch,
        repair_order=order,
    )
    if request.method == "POST" and form.is_valid():
        cleaned = dict(form.cleaned_data)
        findings = cleaned.pop("findings")
        task = create_repair_task(
            organization_context=organization_context,
            branch_context=branch_context,
            repair_order=order,
            data=cleaned,
            findings=findings,
        )
        messages.success(request, "Repair task created. It has not been authorized or started.")
        return redirect(
            reverse(
                "repairs:task_detail",
                kwargs={
                    "organization_id": organization_id,
                    "branch_id": branch_id,
                    "public_id": order.public_id,
                    "task_public_id": task.public_id,
                },
            )
        )
    return render(
        request,
        "repairs/task_form.html",
        {
            "organization": organization_context.organization,
            "branch": branch_context.branch,
            "order": order,
            "form": form,
        },
    )


@login_required
def repair_task_detail(request, organization_id, branch_id, public_id, task_public_id):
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
    task = (
        RepairTask.objects.filter(
            public_id=task_public_id,
            repair_order=order,
            organization=organization_context.organization,
            branch=branch_context.branch,
        )
        .select_related("created_by", "originating_activity")
        .prefetch_related("findings__activity")
        .first()
    )
    if task is None:
        raise Http404
    can_manage = has_organization_permission(
        context=organization_context, permission_code=TASKS_MANAGE_PERMISSION
    )
    if request.method == "POST":
        if not can_manage:
            raise PermissionDenied
        try:
            cancel_repair_task(
                organization_context=organization_context,
                branch_context=branch_context,
                task_id=task.pk,
            )
        except ValidationError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, "Repair task cancelled and recorded in history.")
        return redirect(
            reverse(
                "repairs:task_detail",
                kwargs={
                    "organization_id": organization_id,
                    "branch_id": branch_id,
                    "public_id": order.public_id,
                    "task_public_id": task.public_id,
                },
            )
        )
    task_is_pre_execution = task.status in {
        RepairTask.Status.IDENTIFIED,
        RepairTask.Status.AWAITING_QUOTATION,
        RepairTask.Status.AWAITING_CUSTOMER_DECISION,
        RepairTask.Status.READY_TO_START,
        RepairTask.Status.AWAITING_PARTS,
    }
    can_record_decision = task_is_pre_execution and has_organization_permission(
        context=organization_context, permission_code=AUTHORIZATION_RECORD_PERMISSION
    )
    can_view_authorizations = has_organization_permission(
        context=organization_context, permission_code=AUTHORIZATION_VIEW_PERMISSION
    )
    can_withdraw_authorization = task_is_pre_execution and has_organization_permission(
        context=organization_context, permission_code=AUTHORIZATION_WITHDRAW_PERMISSION
    )
    decisions = []
    task_authorization_state = "unknown"
    effective_task_authorization = None
    if can_view_authorizations:
        decisions = list(
            task.customer_decisions.select_related(
                "quotation",
                "quotation_revision",
                "recorded_by",
                "withdrawal",
                "withdrawal__recorded_by",
            ).order_by("-recorded_at", "-pk")
        )
        latest_by_revision = {}
        for decision in decisions:
            latest_by_revision.setdefault(decision.quotation_revision_id, decision.pk)
        for decision in decisions:
            decision.is_latest_for_revision = (
                latest_by_revision[decision.quotation_revision_id] == decision.pk
            )
            effective = get_task_authorization(
                task=task, quotation_revision=decision.quotation_revision
            )
            decision.is_effective = effective is not None and effective.pk == decision.pk
            if decision.is_effective:
                effective_task_authorization = decision

        active_revisions = list(
            QuotationRevision.objects.filter(
                quotation__repair_order=order,
                quotation__organization=organization_context.organization,
                quotation__branch=branch_context.branch,
                status=QuotationRevision.Status.ISSUED,
                items__task=task,
            )
            .filter(Q(valid_until__isnull=True) | Q(valid_until__gt=timezone.now()))
            .distinct()
        )
        if effective_task_authorization:
            task_authorization_state = "authorized"
        elif active_revisions:
            active_revision_ids = {revision.pk for revision in active_revisions}
            latest_active_decision = next(
                (
                    decision
                    for decision in decisions
                    if decision.quotation_revision_id in active_revision_ids
                    and decision.is_latest_for_revision
                ),
                None,
            )
            task_authorization_state = (
                "declined"
                if latest_active_decision and latest_active_decision.outcome == "rejected"
                else "awaiting_decision"
            )
        else:
            task_authorization_state = "no_active_quotation"
    can_view_execution = has_organization_permission(
        context=organization_context, permission_code=EXECUTION_VIEW_PERMISSION
    )
    can_manage_execution = has_organization_permission(
        context=organization_context, permission_code=EXECUTION_MANAGE_PERMISSION
    )
    can_start_execution = has_organization_permission(
        context=organization_context, permission_code=EXECUTION_START_PERMISSION
    )
    can_record_execution_result = has_organization_permission(
        context=organization_context, permission_code=EXECUTION_RESULT_PERMISSION
    )
    task_can_receive_execution = task.status not in {
        RepairTask.Status.CANCELLED,
        RepairTask.Status.COMPLETED,
        RepairTask.Status.READY_FOR_HANDOVER,
        RepairTask.Status.UNABLE_TO_PROCEED,
    }
    execution_activities = []
    if can_view_execution:
        execution_activities = list(
            RepairExecutionActivity.objects.filter(
                task=task,
                repair_order=order,
                organization=organization_context.organization,
                branch=branch_context.branch,
            )
            .select_related("responsible_employee", "created_by", "authorization_decision")
            .prefetch_related("participant_records__employee", "scope_items__quotation_item")
            .order_by("-created_at", "-pk")
        )
        for activity in execution_activities:
            start_form_data = request.session.pop(
                f"execution_start_form_{activity.public_id}", None
            )
            activity.start_form = (
                ExecutionStartForm(data=start_form_data["data"], task=task)
                if start_form_data
                else ExecutionStartForm(task=task)
                if can_start_execution
                and task_can_receive_execution
                and activity.status == RepairExecutionActivity.Status.PLANNED
                else None
            )
            if activity.start_form and start_form_data:
                activity.start_form.is_valid()
            result_form_data = request.session.pop(
                f"execution_result_form_{activity.public_id}", None
            )
            activity.result_form = (
                ExecutionResultForm(data=result_form_data)
                if result_form_data
                and can_record_execution_result
                and activity.status == RepairExecutionActivity.Status.IN_PROGRESS
                else ExecutionResultForm()
                if can_record_execution_result
                and activity.status == RepairExecutionActivity.Status.IN_PROGRESS
                else None
            )
            if activity.result_form and result_form_data:
                activity.result_form.is_valid()
            activity.participant_form = (
                ExecutionParticipantForm(
                    organization=organization_context.organization,
                    branch=branch_context.branch,
                    responsible_employee=activity.responsible_employee,
                )
                if can_manage_execution
                and task_can_receive_execution
                and activity.status
                in {
                    RepairExecutionActivity.Status.PLANNED,
                    RepairExecutionActivity.Status.IN_PROGRESS,
                }
                else None
            )
    execution_activity_form = (
        ExecutionActivityForm(
            organization=organization_context.organization,
            branch=branch_context.branch,
        )
        if can_manage_execution and task_can_receive_execution
        else None
    )
    can_view_quality_control = has_organization_permission(
        context=organization_context, permission_code=QUALITY_CONTROL_VIEW_PERMISSION
    )
    can_manage_quality_control = has_organization_permission(
        context=organization_context, permission_code=QUALITY_CONTROL_MANAGE_PERMISSION
    )
    can_record_quality_control_results = has_organization_permission(
        context=organization_context, permission_code=QUALITY_CONTROL_RESULT_PERMISSION
    )
    can_decide_quality_control = has_organization_permission(
        context=organization_context, permission_code=QUALITY_CONTROL_DECIDE_PERMISSION
    )
    quality_control_ready = is_quality_control_ready(task)
    quality_control_assessments = []
    quality_control_assessment_form = None
    if can_view_quality_control:
        quality_control_assessments = list(
            QualityControlAssessment.objects.filter(
                task=task, organization=organization_context.organization,
                branch=branch_context.branch,
            ).select_related("reviewer", "created_by", "reassessment_of")
            .prefetch_related("checks__recorded_by", "execution_activities")
            .order_by("-created_at", "-pk")
        )
        if can_manage_quality_control and task.status in {
            RepairTask.Status.IN_PROGRESS,
            RepairTask.Status.AWAITING_QUALITY_CONTROL,
            RepairTask.Status.QUALITY_CONTROL_FAILED,
        } and not any(
            item.decision == QualityControlAssessment.Decision.PENDING
            for item in quality_control_assessments
        ):
            initial = {}
            reassessment_id = request.GET.get("reassess")
            if reassessment_id:
                previous = next((item for item in quality_control_assessments if str(item.pk) == reassessment_id), None)
                if previous and previous.decision in {
                    QualityControlAssessment.Decision.REJECTED,
                    QualityControlAssessment.Decision.BLOCKED,
                }:
                    initial = {
                        "title": f"Reassessment: {previous.title}",
                        "notes": f"Follow-up assessment of QC assessment #{previous.pk}.",
                        "reassessment_of_id": previous.pk,
                        "check_definitions": "\n".join(
                            f"{check.title} | {check.expected_result}" for check in previous.checks.all()
                        ),
                    }
            quality_control_assessment_form = QualityControlAssessmentForm(initial=initial)
        for assessment in quality_control_assessments:
            for check in assessment.checks.all():
                check.result_form = (
                    QualityControlCheckResultForm()
                    if can_record_quality_control_results
                    and assessment.decision == QualityControlAssessment.Decision.PENDING
                    and check.result == QualityControlCheck.Result.PENDING
                    else None
                )
    active_tab = request.GET.get("tab", "planning")
    if active_tab not in {"planning", "execution", "quality-control"}:
        active_tab = "planning"
    if active_tab == "quality-control" and not quality_control_ready:
        active_tab = "execution" if can_view_execution else "planning"

    context = {
            "active_tab": active_tab,
            "organization": organization_context.organization,
            "branch": branch_context.branch,
            "order": order,
            "task": task,
            "can_manage": can_manage,
            "can_record_decision": can_record_decision,
            "can_view_authorizations": can_view_authorizations,
            "can_withdraw_authorization": can_withdraw_authorization,
            "authorization_decisions": decisions,
            "task_authorization_state": task_authorization_state,
            "effective_task_authorization": effective_task_authorization,
            "decision_form": CustomerDecisionForm(task=task) if can_record_decision else None,
            "has_actionable_quotation": (
                CustomerDecisionForm(task=task).fields["quotation_revision"].queryset.exists()
                if can_record_decision
                else False
            ),
            "can_view_execution": can_view_execution,
            "can_manage_execution": can_manage_execution,
            "can_start_execution": can_start_execution,
            "can_record_execution_result": can_record_execution_result,
            "execution_activities": execution_activities,
            "execution_activity_form": execution_activity_form,
            "can_view_quality_control": can_view_quality_control,
            "quality_control_ready": quality_control_ready,
            "can_manage_quality_control": can_manage_quality_control,
            "can_record_quality_control_results": can_record_quality_control_results,
            "can_decide_quality_control": can_decide_quality_control,
            "quality_control_assessments": quality_control_assessments,
            "quality_control_assessment_form": quality_control_assessment_form,
    }
    template_name = (
        "repairs/partials/task_tab_panel.html"
        if request.headers.get("X-Requested-With") == "XMLHttpRequest"
        else "repairs/task_detail.html"
    )
    return render(request, template_name, context)


@login_required
def quality_control_action(request, organization_id, branch_id, public_id, task_public_id):
    if request.method != "POST":
        raise Http404
    organization_context = resolve_organization_context(user=request.user, organization_id=organization_id)
    branch_context = resolve_branch_context(organization_context=organization_context, branch_id=branch_id)
    require_organization_permission(context=organization_context, permission_code=REPAIR_INSPECT_PERMISSION)
    order = get_repair_order(organization=organization_context.organization, branch=branch_context.branch, public_id=public_id)
    if order is None:
        raise Http404
    task = RepairTask.objects.filter(
        public_id=task_public_id, repair_order=order,
        organization=organization_context.organization, branch=branch_context.branch,
    ).first()
    if task is None:
        raise Http404
    action = request.POST.get("action")
    try:
        if action == "create_assessment":
            form = QualityControlAssessmentForm(request.POST)
            if not form.is_valid():
                raise ValidationError("Please correct the assessment details and check list.")
            data = form.cleaned_data
            create_quality_control_assessment(
                organization_context=organization_context, branch_context=branch_context,
                task_id=task.pk, reviewer=request.user, title=data["title"], notes=data["notes"],
                checks=data["check_definitions"], reassessment_of_id=data.get("reassessment_of_id"),
            )
            messages.success(request, "Quality-control assessment created.")
        elif action == "record_check":
            check = QualityControlCheck.objects.filter(
                pk=request.POST.get("check_id"), assessment__task=task,
                assessment__organization=organization_context.organization,
                assessment__branch=branch_context.branch,
            ).first()
            if check is None:
                raise PermissionDenied
            form = QualityControlCheckResultForm(request.POST)
            if not form.is_valid():
                raise ValidationError("Please provide a valid check result and any required explanation.")
            record_quality_control_check_result(
                organization_context=organization_context, branch_context=branch_context,
                check_id=check.pk, **form.cleaned_data,
            )
            messages.success(request, "Quality-control check result recorded.")
        elif action == "complete_assessment":
            complete_quality_control_assessment(
                organization_context=organization_context, branch_context=branch_context,
                assessment_id=request.POST.get("assessment_id"),
            )
            messages.success(request, "Quality-control assessment completed and task status updated.")
        else:
            raise Http404
    except ValidationError as error:
        messages.error(request, "; ".join(error.messages))
    return redirect(
        reverse("repairs:task_detail", kwargs={
            "organization_id": organization_id, "branch_id": branch_id,
            "public_id": order.public_id, "task_public_id": task.public_id,
        }) + "?tab=quality-control"
    )


@login_required
def customer_decision_create(request, organization_id, branch_id, public_id, task_public_id):
    if request.method != "POST":
        return redirect(
            reverse(
                "repairs:order_list",
                kwargs={"organization_id": organization_id, "branch_id": branch_id},
            )
        )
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
    task = RepairTask.objects.filter(
        public_id=task_public_id,
        repair_order=order,
        organization=organization_context.organization,
        branch=branch_context.branch,
    ).first()
    if task is None:
        raise Http404
    form = CustomerDecisionForm(request.POST, task=task)
    if form.is_valid():
        try:
            decision = record_customer_decision(
                organization_context=organization_context,
                branch_context=branch_context,
                task_id=task.pk,
                quotation_revision_id=form.cleaned_data["quotation_revision"].pk,
                outcome=form.cleaned_data["outcome"],
                decision_maker_name=form.cleaned_data["decision_maker_name"],
                decision_maker_relationship=form.cleaned_data["decision_maker_relationship"],
                notes=form.cleaned_data["notes"],
            )
        except (PermissionDenied, ValidationError) as error:
            if isinstance(error, PermissionDenied):
                raise
            messages.error(request, " ".join(error.messages))
        else:
            messages.success(
                request, f"Customer decision recorded: {decision.get_outcome_display().lower()}."
            )
    else:
        messages.error(request, "Please check the customer decision details and try again.")
    return redirect(
        reverse(
            "repairs:task_detail",
            kwargs={
                "organization_id": organization_id,
                "branch_id": branch_id,
                "public_id": order.public_id,
                "task_public_id": task.public_id,
            },
        )
    )


@login_required
def customer_authorization_withdraw(
    request, organization_id, branch_id, public_id, task_public_id, decision_id
):
    if request.method != "POST":
        raise Http404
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
    task = RepairTask.objects.filter(
        public_id=task_public_id,
        repair_order=order,
        organization=organization_context.organization,
        branch=branch_context.branch,
    ).first()
    if task is None:
        raise Http404
    try:
        withdraw_customer_authorization(
            organization_context=organization_context,
            branch_context=branch_context,
            decision_id=decision_id,
            decision_maker_name=request.POST.get("decision_maker_name", ""),
            decision_maker_relationship=request.POST.get("decision_maker_relationship", ""),
            reason=request.POST.get("reason", ""),
        )
    except (PermissionDenied, ValidationError) as error:
        if isinstance(error, PermissionDenied):
            raise
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, "Customer authorization withdrawal recorded.")
    return redirect(
        reverse(
            "repairs:task_detail",
            kwargs={
                "organization_id": organization_id,
                "branch_id": branch_id,
                "public_id": order.public_id,
                "task_public_id": task.public_id,
            },
        )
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


@login_required
def inspection_activity_create(request, organization_id, branch_id, public_id):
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
    require_organization_permission(
        context=organization_context, permission_code=DIAGNOSTICS_MANAGE_PERMISSION
    )
    form = InspectionActivityForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        activity = create_inspection_activity(
            organization_context=organization_context,
            branch_context=branch_context,
            repair_order=order,
            data=form.cleaned_data,
        )
        messages.success(request, "Inspection activity started.")
        return redirect(
            reverse(
                "repairs:inspection_activity_detail",
                kwargs={
                    "organization_id": organization_id,
                    "branch_id": branch_id,
                    "public_id": public_id,
                    "activity_id": activity.pk,
                },
            )
        )
    return render(
        request,
        "repairs/inspection_activity_form.html",
        {
            "organization": organization_context.organization,
            "branch": branch_context.branch,
            "order": order,
            "form": form,
        },
    )


@login_required
def inspection_activity_detail(request, organization_id, branch_id, public_id, activity_id):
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
    activity = (
        InspectionActivity.objects.filter(
            pk=activity_id,
            repair_order=order,
            organization=organization_context.organization,
            branch=branch_context.branch,
        )
        .select_related("performed_by")
        .prefetch_related("observations", "tests", "findings")
        .first()
    )
    if activity is None:
        raise Http404
    can_manage = has_organization_permission(
        context=organization_context, permission_code=DIAGNOSTICS_MANAGE_PERMISSION
    )
    observation_form = ObservationForm()
    test_form = DiagnosticTestForm()
    finding_form = DiagnosticFindingForm()
    if request.method == "POST":
        if not can_manage:
            raise PermissionDenied
        record_type = request.POST.get("record_type")
        should_redirect = False
        try:
            if record_type == "observation":
                form = ObservationForm(request.POST)
                if form.is_valid():
                    add_observation(
                        organization_context=organization_context,
                        branch_context=branch_context,
                        activity_id=activity.pk,
                        **form.cleaned_data,
                    )
                    should_redirect = True
                else:
                    observation_form = form
            elif record_type == "test":
                form = DiagnosticTestForm(request.POST)
                if form.is_valid():
                    add_diagnostic_test(
                        organization_context=organization_context,
                        branch_context=branch_context,
                        activity_id=activity.pk,
                        data=form.cleaned_data,
                    )
                    should_redirect = True
                else:
                    test_form = form
            elif record_type == "finding":
                form = DiagnosticFindingForm(request.POST)
                if form.is_valid():
                    add_diagnostic_finding(
                        organization_context=organization_context,
                        branch_context=branch_context,
                        activity_id=activity.pk,
                        data=form.cleaned_data,
                    )
                    should_redirect = True
                else:
                    finding_form = form
            elif record_type == "transition":
                transition_inspection_activity(
                    organization_context=organization_context,
                    branch_context=branch_context,
                    activity_id=activity.pk,
                    status=request.POST.get("status"),
                )
                should_redirect = True
            else:
                raise ValidationError("Unknown inspection action.")
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        if should_redirect:
            messages.success(request, "Inspection record saved.")
            return redirect(request.path)
    return render(
        request,
        "repairs/inspection_activity_detail.html",
        {
            "organization": organization_context.organization,
            "branch": branch_context.branch,
            "order": order,
            "activity": activity,
            "can_manage": can_manage,
            "observation_form": observation_form,
            "test_form": test_form,
            "finding_form": finding_form,
        },
    )


@login_required
def execution_activity_create(request, organization_id, branch_id, public_id, task_public_id):
    if request.method != "POST":
        raise Http404
    organization_context = resolve_organization_context(
        user=request.user, organization_id=organization_id
    )
    branch_context = resolve_branch_context(
        organization_context=organization_context, branch_id=branch_id
    )
    require_organization_permission(
        context=organization_context, permission_code=REPAIR_INSPECT_PERMISSION
    )
    require_organization_permission(
        context=organization_context, permission_code=EXECUTION_VIEW_PERMISSION
    )
    order = get_repair_order(
        organization=organization_context.organization,
        branch=branch_context.branch,
        public_id=public_id,
    )
    if order is None:
        raise Http404
    task = RepairTask.objects.filter(
        public_id=task_public_id,
        repair_order=order,
        organization=organization_context.organization,
        branch=branch_context.branch,
    ).first()
    if task is None:
        raise Http404

    form = ExecutionActivityForm(
        request.POST,
        organization=organization_context.organization,
        branch=branch_context.branch,
    )
    if form.is_valid():
        try:
            activity = create_execution_activity(
                organization_context=organization_context,
                branch_context=branch_context,
                task_id=task.pk,
                **form.cleaned_data,
            )
        except (PermissionDenied, ValidationError) as error:
            if isinstance(error, PermissionDenied):
                raise
            messages.error(request, " ".join(error.messages), extra_tags="execution")
        else:
            messages.success(request, f"Planned execution activity: {activity.title}.", extra_tags="execution")
    else:
        messages.error(request, "Please check the execution activity details and try again.", extra_tags="execution")
    return redirect(
        reverse(
            "repairs:task_detail",
            kwargs={
                "organization_id": organization_id,
                "branch_id": branch_id,
                "public_id": order.public_id,
                "task_public_id": task.public_id,
            },
        ) + "?tab=planning"
    )


@login_required
def execution_activity_action(
    request, organization_id, branch_id, public_id, task_public_id, activity_public_id
):
    if request.method != "POST":
        raise Http404
    organization_context = resolve_organization_context(
        user=request.user, organization_id=organization_id
    )
    branch_context = resolve_branch_context(
        organization_context=organization_context, branch_id=branch_id
    )
    require_organization_permission(
        context=organization_context, permission_code=REPAIR_INSPECT_PERMISSION
    )
    require_organization_permission(
        context=organization_context, permission_code=EXECUTION_VIEW_PERMISSION
    )
    order = get_repair_order(
        organization=organization_context.organization,
        branch=branch_context.branch,
        public_id=public_id,
    )
    if order is None:
        raise Http404
    task = RepairTask.objects.filter(
        public_id=task_public_id,
        repair_order=order,
        organization=organization_context.organization,
        branch=branch_context.branch,
    ).first()
    if task is None:
        raise Http404
    activity = RepairExecutionActivity.objects.filter(
        public_id=activity_public_id,
        task=task,
        repair_order=order,
        organization=organization_context.organization,
        branch=branch_context.branch,
    ).first()
    if activity is None:
        raise Http404

    action = request.POST.get("action")
    try:
        if action == "start":
            form = ExecutionStartForm(request.POST, task=task)
            if not form.is_valid():
                raise ValidationError(
                    " ".join(
                        str(error)
                        for errors in form.errors.values()
                        for error in errors
                    )
                )
            start_execution_activity(
                organization_context=organization_context,
                branch_context=branch_context,
                activity_id=activity.pk,
                quotation_revision_id=form.cleaned_data["quotation_revision"].pk,
                quotation_item_ids=[
                    item.pk for item in form.cleaned_data["quotation_items"]
                ],
            )
            messages.success(request, "Repair execution activity started.", extra_tags="execution")
        elif action == "finish":
            form = ExecutionResultForm(request.POST)
            if not form.is_valid():
                raise ValidationError("Record the work performed and its outcome.")
            finish_execution_activity(
                organization_context=organization_context,
                branch_context=branch_context,
                activity_id=activity.pk,
                **form.cleaned_data,
            )
            messages.success(request, "Execution outcome recorded.", extra_tags="execution")
        elif action == "participant":
            form = ExecutionParticipantForm(
                request.POST,
                organization=organization_context.organization,
                branch=branch_context.branch,
                responsible_employee=activity.responsible_employee,
            )
            if not form.is_valid():
                raise ValidationError("Select an eligible employee to add as a participant.")
            add_execution_participant(
                organization_context=organization_context,
                branch_context=branch_context,
                activity_id=activity.pk,
                employee=form.cleaned_data["employee"],
            )
            messages.success(request, "Execution participant added.", extra_tags="execution")
        else:
            raise Http404
    except (PermissionDenied, ValidationError) as error:
        if isinstance(error, PermissionDenied):
            raise
        error_text = " ".join(error.messages)
        if action == "start":
            request.session[f"execution_start_form_{activity.public_id}"] = {
                "data": {
                    "quotation_revision": request.POST.get("quotation_revision", ""),
                    "quotation_items": request.POST.getlist("quotation_items"),
                },
            }
        elif action == "finish":
            request.session[f"execution_result_form_{activity.public_id}"] = {
                "status": request.POST.get("status", ""),
                "work_performed": request.POST.get("work_performed", ""),
                "outcome": request.POST.get("outcome", ""),
            }
        messages.error(request, error_text, extra_tags="execution")

    return redirect(
        reverse(
            "repairs:task_detail",
            kwargs={
                "organization_id": organization_id,
                "branch_id": branch_id,
                "public_id": order.public_id,
                "task_public_id": task.public_id,
            },
        ) + "?tab=execution#repair-execution-section"
    )
