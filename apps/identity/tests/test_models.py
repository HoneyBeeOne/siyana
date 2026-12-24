from django.contrib.auth import get_user_model
from django.test import TestCase


class UserModelTests(TestCase):
    def test_user_can_be_created_without_email(self):
        user = get_user_model().objects.create_user(
            username="repair_employee",
            password="test-password-123",
        )

        self.assertEqual(user.username, "repair_employee")
        self.assertEqual(user.email, "")
        self.assertTrue(user.check_password("test-password-123"))

    def test_user_can_be_created_with_email(self):
        user = get_user_model().objects.create_user(
            username="manager",
            email="manager@example.com",
            password="test-password-123",
        )

        self.assertEqual(user.email, "manager@example.com")

    def test_username_is_the_login_identity(self):
        user_model = get_user_model()

        self.assertEqual(user_model.USERNAME_FIELD, "username")
