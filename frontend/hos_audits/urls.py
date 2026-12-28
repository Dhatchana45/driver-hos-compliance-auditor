from django.urls import path
from . import views

urlpatterns = [
    path("", views.hos_audit_list_view, name="hos_audit_list"),
    path("create/", views.hos_audit_create_view, name="hos_audit_create"),
    path(
        "<int:driver_id>/<int:audit_id>/",
        views.hos_audit_detail_view,
        name="hos_audit_detail",
    ),
]