from django.urls import path
from . import views

urlpatterns = [
    path("", views.evidence_list_view, name="evidence_list"),
    path("add/", views.evidence_create_view, name="evidence_create"),
    path("<int:evidence_id>/edit/", views.evidence_edit_view, name="evidence_edit"),
    path("<int:evidence_id>/verify/", views.evidence_verify_view, name="evidence_verify"),
    path("<int:evidence_id>/delete/", views.evidence_delete_view, name="evidence_delete"),
]