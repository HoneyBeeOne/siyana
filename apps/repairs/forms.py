from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.forms import inlineformset_factory

from apps.customers.models import Customer
from apps.customers.services.phone_numbers import normalize_phone_number
from apps.devices.models import Device
from apps.repairs.models import (
    DiagnosticFinding,
    DiagnosticTest,
    InspectionActivity,
    QuotationItem,
    QuotationRevision,
    QualityControlCheck,
    RepairExecutionActivity,
    RepairTask,
)


class RepairOrderIntakeForm(forms.Form):
    customer_id = forms.ModelChoiceField(
        queryset=Customer.objects.none(),
        required=False,
        label="Matched customer",
        widget=forms.HiddenInput,
    )
    customer_name = forms.CharField(max_length=200, required=False, label="Customer name")
    customer_phone_number = forms.CharField(max_length=40, required=False, label="Mobile number")
    customer_email = forms.EmailField(required=False, label="Email address")

    device_id = forms.ModelChoiceField(
        queryset=Device.objects.none(),
        required=False,
        label="Existing device",
        widget=forms.HiddenInput,
    )
    manufacturer = forms.CharField(max_length=120, required=False)
    device_model = forms.CharField(max_length=150, required=False, label="Device model")
    imei = forms.CharField(max_length=32, required=False)
    serial_number = forms.CharField(max_length=100, required=False)
    color = forms.CharField(max_length=80, required=False)
    storage_capacity = forms.CharField(max_length=40, required=False, label="Storage capacity")
    customer_reported_issue = forms.CharField(
        label="Customer-reported issue",
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    def clean_customer_phone_number(self):
        phone_number = self.cleaned_data.get("customer_phone_number", "").strip()
        if phone_number and len(normalize_phone_number(phone_number)) < 6:
            raise forms.ValidationError("Enter a valid mobile number with at least 6 digits.")
        return phone_number

    def __init__(self, *args, organization, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["customer_id"].queryset = Customer.objects.filter(
            organization=organization
        ).order_by("display_name", "pk")
        self.fields["device_id"].queryset = (
            Device.objects.filter(organization=organization)
            .select_related("customer")
            .order_by("manufacturer", "model_name", "pk")
        )

    def clean(self):
        cleaned_data = super().clean()
        customer = cleaned_data.get("customer_id")
        device = cleaned_data.get("device_id")

        customer_details = [cleaned_data.get("customer_name"), cleaned_data.get("customer_email")]
        phone_number = cleaned_data.get("customer_phone_number", "").strip()
        if customer is not None:
            if any(customer_details):
                self.add_error(
                    "customer_id",
                    "Choose an existing customer or enter details for a new customer, not both.",
                )
            elif normalize_phone_number(customer.phone_number) != normalize_phone_number(
                phone_number
            ):
                self.add_error(
                    "customer_id",
                    "The selected customer does not match the entered mobile number. Please look up the number again.",
                )
            cleaned_data["customer_id"] = customer.pk
        elif not cleaned_data.get("customer_name") or not phone_number:
            self.add_error(
                "customer_name",
                "Enter a customer name and phone number, or select an existing customer.",
            )

        device_details = [
            cleaned_data.get("manufacturer"),
            cleaned_data.get("device_model"),
            cleaned_data.get("imei"),
            cleaned_data.get("serial_number"),
            cleaned_data.get("color"),
            cleaned_data.get("storage_capacity"),
        ]
        if device is not None:
            if any(device_details):
                self.add_error(
                    "device_id",
                    "Choose an existing device or enter details for a new device, not both.",
                )
            if customer is None:
                self.add_error("customer_id", "Select the customer who owns this device.")
            elif device.customer_id != customer.pk:
                self.add_error(
                    "device_id", "This device is not registered to the selected customer."
                )
            cleaned_data["device_id"] = device.pk
        elif not cleaned_data.get("device_model"):
            self.add_error(
                "device_model",
                "Enter a device model or select an existing device.",
            )

        return cleaned_data


class InspectionActivityForm(forms.Form):
    activity_type = forms.ChoiceField(
        choices=InspectionActivity.ActivityType.choices, label="Activity type"
    )
    title = forms.CharField(max_length=160, label="What are you examining?")
    scope = forms.CharField(label="Scope", widget=forms.Textarea(attrs={"rows": 3}))
    method = forms.CharField(
        required=False, label="Method or procedure", widget=forms.Textarea(attrs={"rows": 2})
    )
    notes = forms.CharField(
        required=False, label="Additional notes", widget=forms.Textarea(attrs={"rows": 2})
    )


class ObservationForm(forms.Form):
    description = forms.CharField(label="Observation", widget=forms.Textarea(attrs={"rows": 3}))


class DiagnosticTestForm(forms.Form):
    name = forms.CharField(max_length=160, label="Test name")
    method = forms.CharField(label="Method", widget=forms.Textarea(attrs={"rows": 2}))
    expected_result = forms.CharField(
        required=False, label="Expected result", widget=forms.Textarea(attrs={"rows": 2})
    )
    actual_result = forms.CharField(label="Actual result", widget=forms.Textarea(attrs={"rows": 2}))
    outcome = forms.ChoiceField(choices=DiagnosticTest.Outcome.choices)
    measured_value = forms.CharField(required=False, max_length=80, label="Measured value")
    unit = forms.CharField(required=False, max_length=40, label="Unit")

    def clean(self):
        cleaned = super().clean()
        if bool(cleaned.get("measured_value")) != bool(cleaned.get("unit")):
            self.add_error("unit", "Enter both a measured value and its unit, or leave both blank.")
        return cleaned


class DiagnosticFindingForm(forms.Form):
    description = forms.CharField(
        label="Technical finding", widget=forms.Textarea(attrs={"rows": 3})
    )
    classification = forms.ChoiceField(choices=DiagnosticFinding.Classification.choices)
    basis = forms.CharField(
        required=False, label="Supporting basis", widget=forms.Textarea(attrs={"rows": 2})
    )


class RepairTaskForm(forms.Form):
    task_type = forms.ChoiceField(choices=RepairTask.TaskType.choices, label="Task category")
    title = forms.CharField(max_length=180, label="Proposed work")
    description = forms.CharField(
        label="Description and intended scope",
        widget=forms.Textarea(attrs={"rows": 4}),
    )
    originating_activity = forms.ModelChoiceField(
        queryset=InspectionActivity.objects.none(),
        required=False,
        label="Related inspection activity",
    )
    findings = forms.ModelMultipleChoiceField(
        queryset=DiagnosticFinding.objects.none(),
        required=False,
        label="Supporting technical findings",
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, organization, branch, repair_order, **kwargs):
        super().__init__(*args, **kwargs)
        activities = InspectionActivity.objects.filter(
            organization=organization, branch=branch, repair_order=repair_order
        ).order_by("-started_at")
        self.fields["originating_activity"].queryset = activities
        self.fields["findings"].queryset = (
            DiagnosticFinding.objects.filter(
                activity__organization=organization,
                activity__branch=branch,
                activity__repair_order=repair_order,
            )
            .select_related("activity")
            .order_by("-recorded_at")
        )
        self.fields["findings"].label_from_instance = lambda finding: (
            f"{finding.get_classification_display()}: {finding.description[:120]}"
        )
        self.fields["originating_activity"].empty_label = "No specific inspection activity"


class QuotationItemForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            for field_name in ("quantity", "discount_amount", "tax_amount"):
                self.initial[field_name] = None

    class Meta:
        model = QuotationItem
        fields = (
            "task",
            "description",
            "quantity",
            "unit_price",
            "discount_amount",
            "tax_amount",
        )
        widgets = {
            "description": forms.TextInput(attrs={"maxlength": 240}),
            "quantity": forms.NumberInput(attrs={"min": "0.01", "step": "0.01"}),
            "unit_price": forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
            "discount_amount": forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
            "tax_amount": forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
        }


QuotationItemFormSet = inlineformset_factory(
    QuotationRevision,
    QuotationItem,
    form=QuotationItemForm,
    extra=1,
    can_delete=True,
    max_num=50,
    validate_max=True,
)

QuotationItemEditFormSet = inlineformset_factory(
    QuotationRevision,
    QuotationItem,
    form=QuotationItemForm,
    extra=0,
    can_delete=True,
    max_num=50,
    validate_max=True,
)


class QuotationTermsForm(forms.Form):
    valid_until = forms.DateTimeField(
        required=False,
        label="Valid until (optional)",
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
    )
    terms = forms.CharField(
        required=False,
        label="Terms and conditions",
        widget=forms.Textarea(attrs={"rows": 3}),
    )


class CustomerDecisionForm(forms.Form):
    quotation_revision = forms.ModelChoiceField(
        queryset=QuotationRevision.objects.none(),
        label="Issued quotation revision",
        help_text="The customer's decision applies to this exact revision and its quoted scope for this task.",
    )
    outcome = forms.ChoiceField(
        choices=(("approved", "Customer approved"), ("rejected", "Customer rejected")),
        label="Customer decision",
    )
    decision_maker_name = forms.CharField(max_length=180, label="Customer or representative name")
    decision_maker_relationship = forms.CharField(
        max_length=120,
        required=False,
        label="Relationship to customer",
        help_text="Complete this when the decision was communicated by a representative.",
    )
    notes = forms.CharField(
        required=False,
        label="Notes",
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    def __init__(self, *args, task, **kwargs):
        super().__init__(*args, **kwargs)
        from django.utils import timezone

        self.fields["quotation_revision"].queryset = (
            QuotationRevision.objects.filter(
                quotation__repair_order=task.repair_order,
                quotation__organization=task.organization,
                quotation__branch=task.branch,
                status=QuotationRevision.Status.ISSUED,
                items__task=task,
            )
            .filter(Q(valid_until__isnull=True) | Q(valid_until__gt=timezone.now()))
            .distinct()
            .order_by("-revision_number", "-pk")
        )



class QualityControlAssessmentForm(forms.Form):
    title = forms.CharField(max_length=180, label="Assessment title")
    notes = forms.CharField(
        required=False, label="Assessment notes", widget=forms.Textarea(attrs={"rows": 2})
    )
    check_definitions = forms.CharField(
        label="Quality-control checks",
        help_text="Enter one check per line. Use: Check title | Expected result. All checks are required by default.",
        widget=forms.Textarea(attrs={"rows": 5, "placeholder": "Display image | Clear image without lines or flicker\nTouch response | Touch responds across the entire display"}),
    )
    reassessment_of_id = forms.IntegerField(required=False, widget=forms.HiddenInput)

    def clean_check_definitions(self):
        raw = self.cleaned_data["check_definitions"]
        definitions = []
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            title, separator, expected = line.partition("|")
            title = title.strip()
            expected = expected.strip()
            if not title:
                raise forms.ValidationError("Each check needs a title.")
            definitions.append({"title": title, "expected_result": expected, "is_required": True})
        if not definitions:
            raise forms.ValidationError("Add at least one quality-control check.")
        if len(definitions) > 30:
            raise forms.ValidationError("An assessment can contain no more than 30 checks.")
        return definitions


class QualityControlCheckResultForm(forms.Form):
    result = forms.ChoiceField(
        choices=[choice for choice in QualityControlCheck.Result.choices if choice[0] != QualityControlCheck.Result.PENDING],
        label="Check result",
    )
    actual_result = forms.CharField(
        required=False, label="Observed result", widget=forms.Textarea(attrs={"rows": 2})
    )
    notes = forms.CharField(
        required=False, label="Notes / explanation", widget=forms.Textarea(attrs={"rows": 2})
    )

    def clean(self):
        cleaned = super().clean()
        result = cleaned.get("result")
        if result in {QualityControlCheck.Result.PASSED, QualityControlCheck.Result.FAILED, QualityControlCheck.Result.INCONCLUSIVE} and not (cleaned.get("actual_result") or "").strip():
            self.add_error("actual_result", "Record what you observed.")
        if result in {QualityControlCheck.Result.NOT_APPLICABLE, QualityControlCheck.Result.NOT_PERFORMED} and not (cleaned.get("notes") or "").strip():
            self.add_error("notes", "An explanation is required for this result.")
        return cleaned


class ExecutionActivityForm(forms.Form):
    activity_type = forms.ChoiceField(
        choices=RepairExecutionActivity.ActivityType.choices, label="Activity type"
    )
    title = forms.CharField(max_length=180, label="Activity title")
    description = forms.CharField(
        label="Planned work",
        widget=forms.Textarea(attrs={"rows": 3}),
    )
    responsible_employee = forms.ModelChoiceField(
        queryset=get_user_model().objects.none(),
        label="Responsible employee",
    )

    def __init__(self, *args, organization, branch, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.repairs.services.execution import get_execution_eligible_employees

        employees = get_execution_eligible_employees(organization=organization, branch=branch)
        self.fields["responsible_employee"].queryset = get_user_model().objects.filter(
            pk__in=[employee.pk for employee in employees]
        ).order_by("first_name", "last_name", "username")
        self.fields["responsible_employee"].label_from_instance = lambda employee: (
            employee.get_full_name() or employee.username
        )


class ExecutionParticipantForm(forms.Form):
    employee = forms.ModelChoiceField(
        queryset=get_user_model().objects.none(),
        label="Additional participant",
    )

    def __init__(self, *args, organization, branch, responsible_employee, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.repairs.services.execution import get_execution_eligible_employees

        employees = get_execution_eligible_employees(organization=organization, branch=branch)
        self.fields["employee"].queryset = get_user_model().objects.filter(
            pk__in=[
                employee.pk for employee in employees
                if employee.pk != responsible_employee.pk
            ]
        ).order_by("first_name", "last_name", "username")
        self.fields["employee"].label_from_instance = lambda employee: (
            employee.get_full_name() or employee.username
        )


class ExecutionStartForm(forms.Form):
    quotation_revision = forms.ModelChoiceField(
        queryset=QuotationRevision.objects.none(),
        label="Customer-approved quotation revision",
    )
    quotation_items = forms.ModelMultipleChoiceField(
        queryset=QuotationItem.objects.none(),
        label="Quotation items this activity will cover",
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, task, **kwargs):
        super().__init__(*args, **kwargs)
        from django.utils import timezone

        from apps.repairs.services.authorizations import get_task_authorization

        revisions = (
            QuotationRevision.objects.filter(
                quotation__repair_order=task.repair_order,
                quotation__organization=task.organization,
                quotation__branch=task.branch,
                status=QuotationRevision.Status.ISSUED,
                items__task=task,
            )
            .filter(Q(valid_until__isnull=True) | Q(valid_until__gt=timezone.now()))
            .distinct()
            .order_by("-revision_number", "-pk")
        )
        approved_revisions = [
            revision.pk
            for revision in revisions
            if get_task_authorization(task=task, quotation_revision=revision) is not None
        ]
        self.fields["quotation_revision"].queryset = revisions.filter(pk__in=approved_revisions)
        self.fields["quotation_revision"].label_from_instance = lambda revision: (
            f"Revision {revision.revision_number} · {revision.quotation.public_id}"
        )
        self.fields["quotation_items"].queryset = (
            QuotationItem.objects.filter(
                task=task,
                revision_id__in=approved_revisions,
                revision__quotation__repair_order=task.repair_order,
            )
            .select_related("revision")
            .order_by("-revision__revision_number", "pk")
        )
        self.fields["quotation_items"].label_from_instance = lambda item: (
            f"Revision {item.revision.revision_number}: {item.description}"
        )

    def clean(self):
        cleaned_data = super().clean()
        revision = cleaned_data.get("quotation_revision")
        items = cleaned_data.get("quotation_items")
        if revision and items and any(item.revision_id != revision.pk for item in items):
            self.add_error(
                "quotation_items",
                "Select only quoted items from the approved quotation revision chosen above.",
            )
        return cleaned_data


class ExecutionResultForm(forms.Form):
    status = forms.ChoiceField(
        choices=(
            (RepairExecutionActivity.Status.COMPLETED, "Completed"),
            (RepairExecutionActivity.Status.INTERRUPTED, "Interrupted"),
            (RepairExecutionActivity.Status.UNABLE_TO_COMPLETE, "Unable to complete"),
        ),
        label="Activity outcome",
    )
    work_performed = forms.CharField(
        label="Work performed",
        widget=forms.Textarea(attrs={"rows": 3}),
    )
    outcome = forms.CharField(
        label="Result or explanation",
        widget=forms.Textarea(attrs={"rows": 3}),
    )
