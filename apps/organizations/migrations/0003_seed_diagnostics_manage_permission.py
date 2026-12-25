from django.db import migrations


def seed_permission(apps, schema_editor):
    Permission = apps.get_model("organizations", "OrganizationPermission")
    Permission.objects.get_or_create(
        code="repairs.diagnostics.manage",
        defaults={
            "name": "Manage inspection and diagnostics",
            "description": "Create and record inspection activities, observations, tests, and findings.",
        },
    )


class Migration(migrations.Migration):
    dependencies = [("organizations", "0002_seed_repair_inspection_and_audit_permissions")]
    operations = [migrations.RunPython(seed_permission, migrations.RunPython.noop)]
