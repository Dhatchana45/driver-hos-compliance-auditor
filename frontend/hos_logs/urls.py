from django.urls import path
from . import views

urlpatterns = [
    path("", views.hos_logs_list_view, name="hos_logs_list"),
    path("ingest/", views.hos_logs_ingest_view, name="hos_logs_ingest"),
]