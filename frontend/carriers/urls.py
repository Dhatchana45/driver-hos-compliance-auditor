from django.urls import path
from . import views

urlpatterns = [
    path("", views.carrier_list_view, name="carrier_list"),
    path("add/", views.carrier_create_view, name="carrier_create"),
    path("<int:carrier_id>/edit/", views.carrier_edit_view, name="carrier_edit"),
    path("<int:carrier_id>/status/", views.carrier_status_view, name="carrier_status"),
]