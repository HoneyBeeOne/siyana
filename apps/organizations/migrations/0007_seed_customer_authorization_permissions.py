from django.db import migrations


def seed_permissions(apps, schema_editor):
    Permission = apps.get_model("organizations", "OrganizationPermission")
    permissions = [
        (
            "repairs.authorizations.record_decision",
            "Record customer decisions",
            "Record customer approval or rejection for quoted repair tasks within accessible branches.",
        ),
        (
            "repairs.authorizations.withdraw",
            "Withdraw customer authorization",
            "Record a customer's withdrawal of an approval before repair execution starts.",
        ),
        (
            "repairs.authorizations.view",
            "View customer authorization history",
            "View customer decisions and authorization withdrawal history within accessible branches.",
        ),
    ]
    for code, name, description in permissions:
        Permission.objects.get_or_create(
            code=code,
            defaults={"name": name, "description": description},
        )


class Migration(migrations.Migration):
    dependencies = [("organizations", "0006_seed_quotation_lifecycle_permissions")]
    operations = [migrations.RunPython(seed_permissions, migrations.RunPython.noop)]
