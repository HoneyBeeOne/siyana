from django.urls import path

from apps.repairs import views

app_name = "repairs"

urlpatterns = [
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/customer-lookup/",
        views.customer_lookup,
        name="customer_lookup",
    ),
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/customer-devices/",
        views.customer_devices,
        name="customer_devices",
    ),
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/intake/",
        views.repair_order_intake,
        name="intake",
    ),
]
