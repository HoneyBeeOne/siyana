from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.customers.models import Customer
from apps.devices.models import Device
from apps.organizations.models import Organization


class DeviceModelTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(
            name="Organization One",
            slug="organization-one",
        )
        self.other_organization = Organization.objects.create(
            name="Organization Two",
            slug="organization-two",
        )
        self.customer = Customer.objects.create(
            organization=self.organization,
            display_name="Customer One",
            phone_number="+201000000001",
        )
        self.other_customer = Customer.objects.create(
            organization=self.other_organization,
            display_name="Customer Two",
            phone_number="+201000000002",
        )

    def test_device_can_be_created_without_imei_or_serial_number(self):
        device = Device.objects.create(
            organization=self.organization,
            customer=self.customer,
            manufacturer="Samsung",
            model_name="Galaxy A55",
        )

        self.assertEqual(device.imei, "")
        self.assertEqual(device.serial_number, "")

    def test_device_rejects_customer_from_another_organization(self):
        device = Device(
            organization=self.organization,
            customer=self.other_customer,
            model_name="Galaxy A55",
        )

        with self.assertRaises(ValidationError):
            device.full_clean()
