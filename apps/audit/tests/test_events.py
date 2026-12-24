from django.core.exceptions import ValidationError
from django.db import transaction
from django.test import TestCase, TransactionTestCase

from apps.audit.models import AuditEvent
from apps.audit.services import record_audit_event
from apps.branches.models import Branch
from apps.identity.models import User
from apps.organizations.models import Organization


class AuditEventTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(
            name="Organization One", slug="organization-one"
        )
        self.other_organization = Organization.objects.create(
            name="Organization Two", slug="organization-two"
        )
        self.branch = Branch.objects.create(
            organization=self.organization, name="Maadi", code="maadi"
        )
        self.other_branch = Branch.objects.create(
            organization=self.other_organization, name="Nasr City", code="nasr-city"
        )
        self.user = User.objects.create_user(username="technician", password="test-password")

    def record(self, **kwargs):
        values = {
            "organization": self.organization,
            "actor": self.user,
            "action": "customer.created",
            "entity_type": "customer",
            "entity_id": "1",
        }
        values.update(kwargs)
        return record_audit_event(**values)

    def test_record_human_event(self):
        event = self.record(
            branch=self.branch,
            entity_id=42,
            details={"display_name": "Customer One"},
            correlation_id="request-123",
        )
        self.assertEqual(event.actor_type, AuditEvent.ActorType.HUMAN)
        self.assertEqual(event.actor, self.user)
        self.assertEqual(event.entity_id, "42")
        self.assertEqual(event.correlation_id, "request-123")

    def test_record_system_event(self):
        event = self.record(actor=None, actor_type=AuditEvent.ActorType.SYSTEM)
        self.assertIsNone(event.actor)
        self.assertEqual(event.actor_type, AuditEvent.ActorType.SYSTEM)

    def test_reject_human_event_without_actor(self):
        with self.assertRaises(ValidationError):
            self.record(actor=None)

    def test_reject_inactive_actor(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        with self.assertRaises(ValidationError):
            self.record()

    def test_reject_foreign_branch(self):
        with self.assertRaises(ValidationError):
            self.record(branch=self.other_branch)

    def test_reject_nested_sensitive_detail_keys(self):
        with self.assertRaises(ValidationError):
            self.record(details={"metadata": {"access_token": "do-not-store"}})

    def test_reject_non_object_details(self):
        with self.assertRaises(ValidationError):
            self.record(details=["not", "an", "object"])

    def test_event_cannot_be_updated(self):
        event = self.record()
        event.action = "customer.deleted"
        with self.assertRaises(ValidationError):
            event.save()

    def test_event_cannot_be_deleted(self):
        event = self.record()
        with self.assertRaises(ValidationError):
            event.delete()
        self.assertTrue(AuditEvent.objects.filter(pk=event.pk).exists())

    def test_correction_is_a_separate_event(self):
        first = self.record()
        second = self.record(action="customer.corrected")
        self.assertNotEqual(first.pk, second.pk)
        self.assertEqual(AuditEvent.objects.count(), 2)


class AuditEventTransactionTests(TransactionTestCase):
    def test_event_rolls_back_with_enclosing_business_transaction(self):
        organization = Organization.objects.create(
            name="Transactional Organization", slug="transactional-organization"
        )
        user = User.objects.create_user(username="transactional-user", password="test-password")

        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                record_audit_event(
                    organization=organization,
                    actor=user,
                    action="customer.created",
                    entity_type="customer",
                    entity_id="transactional-1",
                )
                raise RuntimeError("Simulate a failed business operation")

        self.assertFalse(AuditEvent.objects.filter(entity_id="transactional-1").exists())
