from django.urls import path

from apps.repairs import views

app_name = "repairs"

urlpatterns = [
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/intake/",
        views.repair_order_intake,
        name="intake",
    ),
]
