from .development import *  # noqa: F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": "/tmp/siyana-preview.sqlite3",
    }
}

ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
