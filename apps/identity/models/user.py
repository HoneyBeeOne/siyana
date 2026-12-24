from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Siyana user account.

    Authentication identity is independent of organization membership
    and business permissions.
    """

    class Meta:
        verbose_name = "user"
        verbose_name_plural = "users"
