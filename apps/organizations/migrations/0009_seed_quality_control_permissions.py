from django.db import migrations


def seed_permissions(apps, schema_editor):
    Permission = apps.get_model("organizations", "OrganizationPermission")
    permissions = [
        ("repairs.quality_control.view", "View quality-control records", "View quality-control assessments and check history within accessible branches."),
        ("repairs.quality_control.manage", "Manage quality-control assessments", "Create assessments and define their acceptance checks."),
        ("repairs.quality_control.record_result", "Record quality-control results", "Record individual check results for pending assessments."),
        ("repairs.quality_control.decide", "Complete quality-control assessments", "Record the final accepted, rejected, or blocked assessment decision."),
    ]
    for code, name, description in permissions:
        Permission.objects.get_or_create(code=code, defaults={"name": name, "description": description})


class Migration(migrations.Migration):
    dependencies = [("organizations", "0008_seed_repair_execution_permissions")]
    operations = [migrations.RunPython(seed_permissions, migrations.RunPython.noop)]
