from django import forms

from apps.customers.models import Customer
from apps.devices.models import Device


class RepairOrderIntakeForm(forms.Form):
    customer_id = forms.ModelChoiceField(
        queryset=Customer.objects.none(),
        required=False,
        label="Existing customer",
        empty_label="Create a new customer",
    )
    customer_name = forms.CharField(max_length=200, required=False, label="Customer name")
    customer_phone_number = forms.CharField(max_length=40, required=False, label="Phone number")
    customer_email = forms.EmailField(required=False, label="Email address")

    device_id = forms.ModelChoiceField(
        queryset=Device.objects.none(),
        required=False,
        label="Existing device",
        empty_label="Register a new device",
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

        customer_details = [
            cleaned_data.get("customer_name"),
            cleaned_data.get("customer_phone_number"),
            cleaned_data.get("customer_email"),
        ]
        if customer is not None:
            if any(customer_details):
                self.add_error(
                    "customer_id",
                    "Choose an existing customer or enter details for a new customer, not both.",
                )
            cleaned_data["customer_id"] = customer.pk
        elif not cleaned_data.get("customer_name") or not cleaned_data.get("customer_phone_number"):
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
