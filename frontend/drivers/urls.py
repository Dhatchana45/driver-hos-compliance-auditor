
from django.urls import path
from . import views

urlpatterns = [
    path("", views.driver_list_view, name="driver_list"),
    path("add/", views.driver_create_view, name="driver_create"),
    path("<int:driver_id>/edit/", views.driver_edit_view, name="driver_edit"),
    path("<int:driver_id>/status/", views.driver_status_view, name="driver_status"),

    path("my-location/", views.my_location_view, name="my_location"),
    path("location-history/", views.driver_location_history_view, name="driver_location_history"),
]
