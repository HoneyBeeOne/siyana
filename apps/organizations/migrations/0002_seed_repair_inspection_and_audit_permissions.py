from django.db import migrations


def seed_permissions(apps, schema_editor):
    Permission = apps.get_model("organizations", "OrganizationPermission")
    Permission.objects.get_or_create(
        code="repairs.inspect",
        defaults={
            "name": "Inspect repair orders",
            "description": "View repair orders and their intake information.",
        },
    )
    Permission.objects.get_or_create(
        code="audit.view",
        defaults={
            "name": "View audit history",
            "description": "View permitted audit events within accessible organization branches.",
        },
    )


class Migration(migrations.Migration):
    dependencies = [("organizations", "0001_initial")]

    operations = [migrations.RunPython(seed_permissions, migrations.RunPython.noop)]
