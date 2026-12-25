from django.urls import path

from apps.repairs import views

app_name = "repairs"

urlpatterns = [
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/",
        views.repair_order_list,
        name="order_list",
    ),
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/<uuid:public_id>/",
        views.repair_order_detail,
        name="order_detail",
    ),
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
