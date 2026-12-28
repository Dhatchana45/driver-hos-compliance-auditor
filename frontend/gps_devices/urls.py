
from django.urls import path
from . import views

urlpatterns = [
    path("", views.gps_device_list_view, name="gps_device_list"),
    path("add/", views.gps_device_create_view, name="gps_device_create"),
    path("<int:device_id>/edit/", views.gps_device_edit_view, name="gps_device_edit"),
    path("<int:device_id>/status/", views.gps_device_status_view, name="gps_device_status"),
]
