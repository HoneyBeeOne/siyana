from django.db import migrations


def seed_permissions(apps, schema_editor):
    Permission = apps.get_model("organizations", "OrganizationPermission")
    Permission.objects.get_or_create(
        code="repairs.quotations.issue",
        defaults={
            "name": "Issue and revise quotations",
            "description": "Issue draft quotations and prepare successor revisions within accessible branches.",
        },
    )
    Permission.objects.get_or_create(
        code="repairs.quotations.lifecycle",
        defaults={
            "name": "Manage quotation lifecycle",
            "description": "Cancel issued quotations and record expiry after their validity deadline.",
        },
    )


class Migration(migrations.Migration):
    dependencies = [("organizations", "0005_seed_quotation_manage_permission")]
    operations = [migrations.RunPython(seed_permissions, migrations.RunPython.noop)]
