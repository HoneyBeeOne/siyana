from .base import *  # noqa: F403

SECRET_KEY = "siyana-test-only-secret-key"

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Use the configured PostgreSQL connection with a dedicated test database.
# The test runner creates and destroys its own temporary database.
DATABASES["default"].update(  # noqa: F405
    {
        "NAME": "siyana_test",
        "CONN_MAX_AGE": 0,
        "TEST": {
            "NAME": "test_siyana_test",
        },
    }
)
