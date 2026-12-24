from django.test import TestCase

from apps.customers.models import Customer
from apps.organizations.models import Organization


class CustomerModelTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(
            name="Organization One",
            slug="organization-one",
        )

    def test_customer_belongs_to_organization(self):
        customer = Customer.objects.create(
            organization=self.organization,
            display_name="Customer One",
            phone_number="+201000000001",
        )

        self.assertEqual(customer.organization, self.organization)

    def test_phone_number_is_not_unique(self):
        first = Customer.objects.create(
            organization=self.organization,
            display_name="Customer One",
            phone_number="+201000000001",
        )
        second = Customer.objects.create(
            organization=self.organization,
            display_name="Customer Two",
            phone_number="+201000000001",
        )

        self.assertNotEqual(first.pk, second.pk)
