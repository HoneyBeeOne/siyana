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
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/<uuid:public_id>/quotations/new/",
        views.quotation_draft,
        name="quotation_create",
    ),
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/<uuid:public_id>/quotations/<uuid:quotation_public_id>/revisions/<int:revision_number>/edit/",
        views.quotation_draft,
        name="quotation_edit",
    ),
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/<uuid:public_id>/quotations/<uuid:quotation_public_id>/revisions/<int:revision_number>/lifecycle/",
        views.quotation_lifecycle,
        name="quotation_lifecycle",
    ),
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/<uuid:public_id>/tasks/new/",
        views.repair_task_create,
        name="task_create",
    ),
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/<uuid:public_id>/tasks/<uuid:task_public_id>/",
        views.repair_task_detail,
        name="task_detail",
    ),
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/<uuid:public_id>/tasks/<uuid:task_public_id>/customer-decision/",
        views.customer_decision_create,
        name="customer_decision_create",
    ),
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/<uuid:public_id>/tasks/<uuid:task_public_id>/authorizations/<int:decision_id>/withdraw/",
        views.customer_authorization_withdraw,
        name="customer_authorization_withdraw",
    ),
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/<uuid:public_id>/inspection/new/",
        views.inspection_activity_create,
        name="inspection_activity_create",
    ),
    path(
        "organizations/<int:organization_id>/branches/<int:branch_id>/repairs/<uuid:public_id>/inspection/<int:activity_id>/",
        views.inspection_activity_detail,
        name="inspection_activity_detail",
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
