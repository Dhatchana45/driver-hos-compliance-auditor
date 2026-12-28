from django.urls import path
from . import views

urlpatterns = [
    path(
        "signup/",
        views.driver_signup_view,
        name="driver_signup",
    ),
    path(
        "",
        views.registration_list_view,
        name="registration_list",
    ),
    path(
        "<int:registration_id>/",
        views.registration_detail_view,
        name="registration_detail",
    ),
    path(
        "<int:registration_id>/review/",
        views.registration_review_view,
        name="registration_review",
    ),
]