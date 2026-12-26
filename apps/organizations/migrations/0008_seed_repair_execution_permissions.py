from django.db import migrations


def seed_permissions(apps, schema_editor):
    Permission = apps.get_model("organizations", "OrganizationPermission")
    permissions = [
        (
            "repairs.execution.view",
            "View repair execution",
            "View execution activities and employee participation within accessible branches.",
        ),
        (
            "repairs.execution.activities.manage",
            "Manage planned repair activities",
            "Create planned execution activities and record participating employees.",
        ),
        (
            "repairs.execution.start",
            "Start repair execution",
            "Start planned execution activities after validating task-level customer authorization.",
        ),
        (
            "repairs.execution.record_result",
            "Record repair execution results",
            "Record completed, interrupted, or unable-to-complete execution outcomes.",
        ),
    ]
    for code, name, description in permissions:
        Permission.objects.get_or_create(
            code=code,
            defaults={"name": name, "description": description},
        )


class Migration(migrations.Migration):
    dependencies = [("organizations", "0007_seed_customer_authorization_permissions")]
    operations = [migrations.RunPython(seed_permissions, migrations.RunPython.noop)]
