from django.urls import path
from . import views

urlpatterns = [
    path("", views.hos_timeline_view, name="hos_timeline"),
]
