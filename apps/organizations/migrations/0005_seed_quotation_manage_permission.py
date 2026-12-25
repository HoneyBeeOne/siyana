from django.db import migrations


def seed_permission(apps, schema_editor):
    Permission = apps.get_model("organizations", "OrganizationPermission")
    Permission.objects.get_or_create(
        code="repairs.quotations.manage",
        defaults={
            "name": "Manage draft quotations",
            "description": "Create and edit draft quotations within accessible branches.",
        },
    )


class Migration(migrations.Migration):
    dependencies = [("organizations", "0004_seed_repair_tasks_manage_permission")]
    operations = [migrations.RunPython(seed_permission, migrations.RunPython.noop)]
