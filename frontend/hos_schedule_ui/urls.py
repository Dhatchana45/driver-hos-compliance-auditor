from django.urls import path
from . import views

urlpatterns = [
    path("", views.schedule_list_view, name="schedule_list"),
    path("create/", views.schedule_create_view, name="schedule_create"),
    path("<int:schedule_id>/", views.schedule_detail_view, name="schedule_detail"),
    path("<int:schedule_id>/edit/", views.schedule_update_view, name="schedule_update"),
    path(
        "<int:schedule_id>/status/",
        views.schedule_status_update_view,
        name="schedule_status_update",
    ),
    path(
        "<int:schedule_id>/executions/",
        views.schedule_execution_history_view,
        name="schedule_execution_history",
    ),
    path(
        "<int:schedule_id>/delete/",
        views.schedule_delete_view,
        name="schedule_delete",
    ),
]