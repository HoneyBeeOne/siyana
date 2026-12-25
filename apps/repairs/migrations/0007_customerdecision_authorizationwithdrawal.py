import django.conf
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("repairs", "0006_quotationrevision_cancellation_reason_and_more"),
        ("organizations", "0006_seed_quotation_lifecycle_permissions"),
    ]

    operations = [
        migrations.CreateModel(
            name="CustomerDecision",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "outcome",
                    models.CharField(
                        choices=[("approved", "Approved"), ("rejected", "Rejected")], max_length=12
                    ),
                ),
                ("decision_maker_name", models.CharField(max_length=180)),
                ("decision_maker_relationship", models.CharField(blank=True, max_length=120)),
                (
                    "method",
                    models.CharField(
                        choices=[("in_person", "In person")], default="in_person", max_length=20
                    ),
                ),
                ("recorded_at", models.DateTimeField(auto_now_add=True)),
                ("notes", models.TextField(blank=True)),
                (
                    "quotation",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="customer_decisions",
                        to="repairs.quotation",
                    ),
                ),
                (
                    "quotation_revision",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="customer_decisions",
                        to="repairs.quotationrevision",
                    ),
                ),
                (
                    "recorded_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="recorded_customer_decisions",
                        to=django.conf.settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "repair_order",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="customer_decisions",
                        to="repairs.repairorder",
                    ),
                ),
                (
                    "task",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="customer_decisions",
                        to="repairs.repairtask",
                    ),
                ),
            ],
            options={
                "ordering": ["recorded_at", "pk"],
                "indexes": [
                    models.Index(
                        fields=["task", "quotation_revision", "recorded_at"],
                        name="cust_decision_task_rev_idx",
                    ),
                    models.Index(
                        fields=["repair_order", "recorded_at"], name="cust_decision_order_date_idx"
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="AuthorizationWithdrawal",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("decision_maker_name", models.CharField(max_length=180)),
                ("decision_maker_relationship", models.CharField(blank=True, max_length=120)),
                ("withdrawn_at", models.DateTimeField(auto_now_add=True)),
                ("reason", models.TextField()),
                (
                    "decision",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="withdrawal",
                        to="repairs.customerdecision",
                    ),
                ),
                (
                    "recorded_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="recorded_authorization_withdrawals",
                        to=django.conf.settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"ordering": ["withdrawn_at", "pk"]},
        ),
    ]
